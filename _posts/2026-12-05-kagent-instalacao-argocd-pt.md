---
title: "Instalando o kagent 1.0 com ArgoCD: seis charts, um modelo local e os 16 agents que rodam hoje"
lang: pt-BR
permalink: /pt/2026/12/05/kagent-instalacao-argocd/
image: /assets/img/kagent-instalacao-argocd/cover-pt.png
description: "Passo a passo da instalação do kagent 1.0 por GitOps (ApplicationSet com seis charts em sync waves), a ligação com um modelo local, o que cada um dos 16 agents faz e o que aconteceu nas 269 execuções agendadas mais recentes."
resumo: "Como montar o kagent 1.0 com ArgoCD: seis charts em ordem, modelo local fora do cluster, primeiro agent e schedule. Mais o que os 16 agents fazem e a taxa de sucesso medida, com a indisponibilidade que a distorce."
---

*[Read in English]({{ "/en/2026/12/05/kagent-instalacao-argocd/" | relative_url }})*

<p class="status"><span class="pill">Série AGENTS · post 8 (instalação)</span> <span>kagent 1.0.0 · medições de 5 de dezembro de 2026 · versão 1</span></p>

<p class="lead">O <a href="{{ '/pt/2026/12/05/kagent-kubernetes-self-hosted/' | relative_url }}">post 1</a> mostrou o que é a plataforma e quanto ela custa. Este mostra <strong>como instalá-la por GitOps</strong>, como ligá-la a um modelo local, o que cada um dos 16 agents faz e o que as execuções agendadas mostraram até agora, incluindo uma taxa de sucesso que não é boa.</p>

Isto é laboratório, não produção: um cluster de nó único, uma GPU doméstica e nenhuma garantia de disponibilidade. Os números valem para este ambiente.

<div class="tiles">
<div class="tile"><div class="tile-value">6</div><div class="tile-label">charts em 5 sync waves: o kagent depende do Substrate, que depende das CRDs</div></div>
<div class="tile"><div class="tile-value">16</div><div class="tile-label">agents, em 10 funções, com 13 schedules (10 ativos)</div></div>
<div class="tile foco"><div class="tile-value">~66%</div><div class="tile-label">de sucesso nas execuções agendadas fora de uma indisponibilidade (54 de 82; ~85% em outra janela: 44 de 52)</div></div>
<div class="tile"><div class="tile-value">~96%</div><div class="tile-label">das requisições de 4 e 5/12 resolvidas pelo modelo local (viés: dominado pelo tráfego dos próprios agents)</div></div>
</div>

<div class="key" markdown="1">
**Em resumo**

- **A instalação é um `ApplicationSet` com seis charts**, todos na versão `1.0.0`, vindos do registro OCI do projeto, em sync waves: CRDs (0), podcert (1), Substrate (2), atelet (3) e kagent (4). Os values do chart do kagent apontam para o Substrate, então ele precisa estar pronto antes.
- **Modelo fora do cluster exige nome DNS.** Um `Service` sem selector com `EndpointSlice` resolve; IP literal na URL deixa o agent `Ready=False`.
- **Fora de uma parada do servidor de modelos, o sucesso das execuções agendadas ficou em ~66% (10h a 16h UTC) e ~85% (21h a 22h UTC).** A causa das falhas da primeira janela não foi investigada. Não é uma plataforma que "simplesmente funciona": é uma que precisa de revisão humana e de travas.
- **A janela é curta.** A API devolve as últimas 50 execuções de cada schedule (8 a 12 horas nos frequentes). Não há série longa.
- **Agents erram de formas previsíveis** (inventam a causa de uma falha, citam caminhos que não existem, geram comandos inválidos). Por isso o que muda estado passa por PR com aprovação humana ou por um playbook fixo.
</div>

## Ambiente

Hardware e custo de recursos estão no [post 1]({{ "/pt/2026/12/05/kagent-kubernetes-self-hosted/" | relative_url }}). O que importa aqui:

| Item | Valor |
|---|---|
| Cluster de agents | k0s v1.37.2, nó único (VM), 6 vCPU, ~11,4 GiB, Debian 12, kernel 6.12 |
| GitOps | ArgoCD 3.6.4 em outro cluster; um repositório administra os dois |
| kagent | 1.0.0 (controller, UI, `kagent-tools` 0.3.0), chart OCI |
| Substrate | 1.0.0; worker `ateworker-gvisor` v1.0.0 (sandbox gVisor, padrão do chart) |
| Segredos | Sealed Secrets; nenhum segredo em texto no repositório |
| Modelo principal | Qwen3.6-35B-A3B Q4_K_M, llama.cpp (Vulkan), GPU de 24 GB, contexto de 128k (2 slots de 64k) |
| Fallback | mesmo modelo em duas GPUs de 16 GB, 128k, ~53 tok/s |
| Planejador | Qwen3.8-Flash-Next em outra GPU de 16 GB |
| Roteamento | roteador semântico, mais um shim que normaliza erros e faz failover |
| Gerenciador de tarefas | self-hosted (pedidos e resultados dos agents ficam nele) |
| Estado na medição | 2026-12-05; o servidor de modelos esteve desligado de ~14h a ~17h47 (BRT) |

## Arquitetura

<pre class="mermaid">
flowchart LR
  GIT[("Repositório Git")] --> A["ArgoCD (cluster hub)"]
  A --> CRD["kagent-crds e substrate-crds"]
  CRD --> SUB["substrate (podcert, substrate, atelet)"]
  SUB --> K["kagent (controller, UI, tools)"]
  K --> AG["16 Agents e 13 schedules"]
  AG -->|"tools por MCP"| M["10 RemoteMCPServer"]
  AG -->|"API OpenAI"| SH["shim (erro normalizado e failover)"]
  SH --> G1["GPU 24 GB"]
  SH -.->|"fallback"| G2["2 GPUs 16 GB"]
</pre>
<ol class="anim-passos">
<li data-nos="GIT A">O ArgoCD lê o repositório Git.</li>
<li data-nos="CRD">Primeiro entram as CRDs.</li>
<li data-nos="SUB">Depois, o Substrate.</li>
<li data-nos="K AG">Só então o kagent, com os agents e os schedules.</li>
<li data-nos="M">Os agents acessam ferramentas por MCP.</li>
<li data-nos="SH G1 G2">O modelo é chamado por um shim, com failover para as GPUs de 16 GB.</li>
</ol>

*Figura 1. As ondas do ApplicationSet seguem a dependência: CRDs, depois Substrate, depois kagent. Os agents são aplicados por outros Apps do ArgoCD, um por diretório.*

## Como instalar

Pré-requisitos: um cluster Kubernetes (testado em k0s 1.37), ArgoCD, um servidor de modelo com API compatível com a da OpenAI (llama.cpp, vLLM ou parecido) e Sealed Secrets (ou outro mecanismo de segredos). Tempo estimado: cerca de uma hora se o modelo já existir. **Não repeti a instalação do zero para este post**: os passos vêm do ambiente que roda hoje, e a validação em cluster limpo fica para a v2.

**1. Os seis charts, em ordem.** Um `ApplicationSet` com lista de elementos e `argocd.argoproj.io/sync-wave`:

```yaml
# trecho: cada elemento vira um App `agents-<name>`
- {name: kagent-crds,       ns: kagent,                           repo: ghcr.io/kagent-dev/kagent/helm,    wave: "0"}
- {name: substrate-crds,    ns: ate-system,                       repo: ghcr.io/kagent-dev/substrate/helm, wave: "0"}
- {name: substrate-podcert, ns: podcertificate-controller-system, repo: ghcr.io/kagent-dev/substrate/helm, wave: "1"}
- {name: substrate,         ns: ate-system,                       repo: ghcr.io/kagent-dev/substrate/helm, wave: "2"}
- {name: substrate-atelet,  ns: ate-system,                       repo: ghcr.io/kagent-dev/substrate/helm, wave: "3"}
- {name: kagent,            ns: kagent,                           repo: ghcr.io/kagent-dev/kagent/helm,    wave: "4"}
```

Cada chart usa `targetRevision: "1.0.0"` e um arquivo de values por nome no Git (`$values/.../<name>.values.yaml`). *Critério de sucesso:* os seis Apps `Synced/Healthy`; pods de `kagent` e de `ate-system` em `Running`.

**2. O modelo local no `ModelConfig`.** Nos values do chart `kagent`:

```yaml
providers:
  default: openAI
  openAI:
    provider: OpenAI
    model: <MODELO_LOCAL>
    apiKeySecretRef: kagent-openai
    apiKeySecretKey: OPENAI_API_KEY
    config:
      baseUrl: http://<SERVICO_DO_MODELO>.kagent.svc.cluster.local:8081/v1
      timeout: 900
substrateWorkerPool:
  create: true
  workerImage: ghcr.io/kagent-dev/substrate/ateworker-gvisor:v1.0.0
```

O `timeout` de 900 s existe porque modelo local com contexto longo estoura o padrão. O sandbox gVisor é o padrão do chart; microVM exige KVM e assets que o kagent não instala, e eu não usei. *Critério:* `kubectl -n kagent get modelconfig` lista `default-model-config`.

**3. Modelo fora do cluster: nome DNS, não IP.** Se o servidor de modelos roda em outra máquina, crie um `Service` sem selector e um `EndpointSlice` para o IP, e use o nome do Service no `baseUrl`:

```yaml
apiVersion: v1
kind: Service
metadata: {name: llm-local, namespace: kagent}
spec: {ports: [{port: 8081, targetPort: 8081}]}
---
apiVersion: discovery.k8s.io/v1
kind: EndpointSlice
metadata:
  name: llm-local-1
  namespace: kagent
  labels: {kubernetes.io/service-name: llm-local}
addressType: IPv4
endpoints: [{addresses: ["<IP_DO_SERVIDOR_DE_MODELO>"], conditions: {}}]
ports: [{name: "", port: 8081, protocol: TCP}]
```

O `conditions: {}` e o `name: ""` na porta evitam que o ArgoCD marque o App como `OutOfSync` por diferença entre o que está no Git e o que o servidor completa.

**4. Primeiro agent.** Um `Agent` somente leitura com quatro tools do `kagent-tool-server` (já vem no chart):

```yaml
apiVersion: api.kagent.dev/v1alpha3
kind: Agent
metadata: {name: analista, namespace: kagent}
spec:
  harnessRef: {name: kagent-default}
  template:
    inline:
      modelConfig: {name: default-model-config}
      systemPrompt: |
        Voce e um analista SOMENTE LEITURA do cluster. Nunca altere nada.
        Cite o dado (valor, pod, namespace) que sustenta cada afirmacao.
      tools:
      - mcp:
          server: {kind: RemoteMCPServer, name: kagent-tool-server}
          tools: [k8s_get_resources, k8s_describe_resource, k8s_get_events, k8s_get_pod_logs]
```

*Critério:* `kubectl -n kagent get agent analista` com `Ready=True`.

**5. Teste de fumaça.**

```bash
kubectl -n kagent port-forward svc/kagent-controller 8083:8083 &
kagent agent session create --agent analista        # sem prefixo de namespace
kagent agent invoke --session <id> --task "Liste os pods que nao estao Running"
```

Deve responder em dezenas de segundos, com dados reais do cluster.

**6. Schedule.** Os schedules ficam no banco do kagent, não são recurso do Kubernetes. Mantenho um JSON por schedule no Git e aplico por gRPC (`grpcurl` com os `.proto` do kagent):

```json
{"agent": {"namespace": "kagent", "name": "analista"},
 "request_id": "analista-semanal-1",
 "config": {"name": "analista-semanal", "schedule": "0 8 * * 1", "time_zone": "America/Sao_Paulo",
            "paused": false, "execution_timeout": "1800s",
            "prompt": "Run your weekly review following your instructions."}}
```

**7. MCPs com token.** Um `RemoteMCPServer` por servidor, com o token em Secret por `headersFrom`. Em cada Agent, liste só as tools que ele pode chamar.

**Fluxo de mudança.** Edito o YAML do agent, abro PR, o ArgoCD aplica. O novo prompt vale na próxima sessão. Mudar o `ModelConfig` deixa os agents `Ready=False` por ~20 s enquanto o kagent refaz o snapshot do worker, e `kubectl patch` nesse objeto some no próximo `helm upgrade`: a mudança vai nos values.

## Os 16 agents

| Agent | Quando roda | Para que serve |
|---|---|---|
| triagem-pedidos | a cada 10 min | lê o pedido no tracker e comenta uma especificação |
| executor-pedidos | a cada 10 min | executa pedido aprovado (só abre PR, nunca na `main`) e verifica depois do merge |
| planejador-updates, auditor-updates, executor-updates | diário; de hora em hora; a cada 5 min | planeja, audita e executa updates de LXC (snapshot, upgrade, rollback) |
| alertas-homelab | a cada 15 min | triagem de alertas do Prometheus |
| saude-diaria, capacidade-semanal | 07:30 diário; segunda 07:45 | resumo de saúde e tendência de capacidade |
| seguranca-homelab | segunda 08:00 | lê relatórios do Trivy Operator e abre até 2 pedidos por rodada |
| triagem-falhas | a cada 30 min | diagnostica itens que falharam; para o modelo público só envia texto anonimizado |
| triagem-plane | 09h, 13h e 17h em dias úteis | triagem de itens recentes do tracker |
| runbook-homelab | sob demanda | responde "como eu fiz X?" com busca nas notas do homelab |
| analista, logs, postmortem, triage | sob demanda | leitura do cluster, logs e rascunho de post-mortem |

O fluxo de um pedido: `Pedido` → triagem comenta → **humano move para `Aprovado`** → executor abre o PR → **humano faz o merge** → ArgoCD aplica → executor verifica no cluster e comenta a evidência. Nenhum agent move um pedido para `Aprovado`.

## Resultados

### Execuções agendadas

| Schedule | Execuções | Sucesso | Falha | Timeout |
|---|---|---|---|---|
| executor-pedidos (*/10) | 50 | 25 | 21 | 4 |
| triagem-pedidos (*/10) | 50 | 23 | 22 | 5 |
| executor-updates (*/5) | 50 | 20 | 29 | 0 |
| alertas (*/15) | 50 | 9 | 36 | 5 |
| triagem-falhas (*/30) | 38 | 25 | 7 | 6 |
| auditor-updates (hora em hora) | 24 | 15 | 8 | 1 |
| outros (diários e semanais) | 7 | 6 | 1 | 0 |
| **Total** | **269** | **123** | **124** | **22** |

*Leitura:* o total (46% de sucesso) **não é a taxa do sistema**. Entre 17h e ~20h47 UTC o servidor de modelos esteve desligado: o shim registrou 348 requisições sem destino, e os agents falharam em cerca de 30 s com `A2A task TASK_STATE_FAILED`. Fora dessa janela, de 10h a 16h UTC foram 54 sucessos em 82 execuções (~66%), e de 21h a 22h UTC, 44 em 52 (~85%). **A causa das falhas das 10h às 16h não foi investigada** (às 13h foram 4 falhas em 7). A janela é de uma única tarde e de uma noite; para um número estável é preciso repetir depois de uma semana sem desligamentos.

### Tokens servidos pelo modelo local

Do log do shim (respostas 200, de 24/11 a 06/12):

| Caminho | Requisições | Entrada nova | Entrada em cache | Saída |
|---|---|---|---|---|
| GPU principal (35B) | 3.403 | 7,29 M | 102,9 M | 1,00 M |
| Fallback | 642 | 1,10 M | 37,2 M | 0,14 M |
| Planejador | 145 | 0,23 M | 2,9 M | 0,08 M |
| **Total** | **4.190** | **8,6 M** | **143 M** | **1,22 M** |

Na GPU principal foram ~2,7 M de tokens por dia (entrada nova mais saída) em 4 e 5/12. O cache de KV local não tem custo de uso.

## O que deu errado

Os problemas de egress, `Ready=False` e schedules fora do Git estão no [post 1]({{ "/pt/2026/12/05/kagent-kubernetes-self-hosted/" | relative_url }}). Os demais:

| Condição | Sintoma | Causa e correção |
|---|---|---|
| Editar o script de um MCP próprio | o agent usa a versão antiga | o MCP lê o ConfigMap só ao iniciar: `rollout restart` depois de regenerar |
| Prompt acima do contexto do slot | o roteador devolve `invalid error response` | o llama.cpp devolve erro com campos extras e o decodificador estrito rejeita; um shim normaliza o erro para o formato padrão |
| Modelo local com prompt longo | timeout da execução | `timeout` do `ModelConfig` (900 s) e `execution_timeout` do schedule |
| Agent relata a causa de uma falha | a causa descrita não era a real | conferir PR, arquivos e estado do cluster; não confiar no comentário |
| Agent gera comando de shell | comandos que não existem (`apt-get list`) ou truncados | o modelo define escopo e risco; a execução é um playbook fixo (snapshot, upgrade, check, rollback) |
| Agent cita nota do vault | cita caminho que não existe | o prompt só permite citar caminhos devolvidos pelas tools, e o MCP recusa caminho fora do escopo |

## Economia (parcial)

- **Não converto em reais.** Energia das GPUs e depreciação dos equipamentos não estão computadas; é custo marginal.
- **O que se pode dizer com dado:** em 12 dias, 4.190 requisições (8,6 M de tokens de entrada nova, 143 M reaproveitados do cache e 1,22 M de saída) foram servidas localmente, e ~96% das requisições de 4 e 5/12 ficaram na rede local.
- **O que isso representa:** planos de assinatura de modelos públicos limitam o uso por janela. A página oficial do plano Pro descreve um limite por sessão de cinco horas e um limite semanal, e diz que a quantidade de mensagens depende do tamanho da mensagem, dos anexos, da conversa e do modelo; **não encontrei um número de tokens publicado**. Por isso não dá para converter esses tokens em porcentagem da cota nem em mensagens. O que o post afirma é só que esse tráfego automático não competiu com a cota de um plano limitado.
- **O que falta:** separar o tráfego dos agents do uso interativo. O log do shim não registrava o cliente; passou a registrar em 5/12, e a medição de sete dias entra na próxima versão.

## Limites

- **Nó único, sem alta disponibilidade.** Se o cluster ou o servidor de modelos cai, os agents param; a parada de 5/12 é o exemplo.
- **Janela curta de execuções** (últimas 50 por schedule) e **causa das falhas das 10h às 16h UTC não investigada**.
- **Instalação não repetida do zero** para este post: o passo a passo vem do ambiente em uso.
- **Qualidade e latência de modelo local não são equivalentes às de um modelo público.** O post não compara as duas.
- **O percentual de requisições locais é dominado pelo tráfego dos agents.** Ainda não há separação confiável do uso interativo.
- Versão única, kagent 1.0.0; nenhuma validação em outra versão nem em cluster de vários nós.

## Material para reproduzir

Em [`labs/kagent-gitops/`](https://github.com/mariomenezes/mariomenezes.github.io/blob/main/labs/kagent-gitops/): `applicationset.yaml`, `kagent.values.yaml`, `modelo-externo.yaml`, `remotemcpserver.yaml`, `agent-minimo.yaml`, `schedule-exemplo.json` e `sched.sh`, todos com placeholders (`<MODELO_LOCAL>`, `<IP_DO_SERVIDOR_DE_MODELO>`). Nenhuma chave nem endereço real.

## Referências

1. kagent: documentação do projeto e README do chart (sandbox `gvisor` como padrão e `microvm` opcional). <https://kagent.dev/> e <https://github.com/kagent-dev/kagent>.
2. ArgoCD: sync waves em `ApplicationSet`. <https://argo-cd.readthedocs.io/>.
3. Kubernetes: `Service` sem selector e `EndpointSlice`. <https://kubernetes.io/docs/concepts/services-networking/service/#services-without-selectors>.
4. Claude Help Center: "What is the Pro plan?" (limites por sessão de cinco horas e semanal), consultado em 2026-12-05. <https://support.claude.com/en/articles/8325606-what-is-the-pro-plan>.
5. Post 1 da série: [16 agents declarativos por 0,7 GiB: kagent 1.0 em Kubernetes self-hosted]({{ "/pt/2026/12/05/kagent-kubernetes-self-hosted/" | relative_url }}).

---

**Mario Menezes** — infraestrutura, Kubernetes e service mesh. Comentários, dúvidas ou correções: [LinkedIn](https://www.linkedin.com/in/mario-a-menezes-costa/).
