---
title: "16 agents cuidando do meu homelab: atualizações, alertas e PRs com kagent em Kubernetes"
lang: pt-BR
permalink: /pt/2026/12/05/kagent-kubernetes-self-hosted/
description: "Experimento com kagent 1.0: agents declarativos operando um homelab de verdade — atualizações de contêiner com rollback, triagem de alertas, varredura de segurança e pedidos que viram pull request. Pipeline completo, travas humanas e o custo medido (0,7 GiB, ~30 s por invocação)."
resumo: "Coloquei 16 agents para operar o homelab: atualizar contêineres com snapshot e rollback, triar alertas, varrer segurança e transformar pedidos em pull request. Eu continuo aprovando e dando merge. O desenho completo, os erros e o custo medido."
image: /assets/img/kagent-kubernetes-self-hosted/cover-anim-pt.png
---

*[Read in English]({{ "/en/2026/12/05/kagent-kubernetes-self-hosted/" | relative_url }})*

<p class="status"><span class="pill">Série AGENTS · post 1 de 7</span> <span>kagent 1.0.0 · medições de 5 de dezembro de 2026</span></p>

<p class="lead">Quanta operação de um laboratório dá para delegar a agents de IA antes de precisar de uma pessoa? Coloquei <strong>16 agents</strong> para cuidar do meu homelab — atualizar contêineres, triar alertas, varrer segurança e transformar pedidos em texto livre em pull request — com o modelo rodando em casa. Eles chegam até o PR sozinhos; <strong>aprovar e dar merge continua comigo</strong>. Este post é o desenho completo desse experimento, com o que quebrou e o que custou.</p>

Isto é laboratório, não produção: um cluster de nó único, uma GPU doméstica, nenhuma garantia de disponibilidade e uma ferramenta que estou experimentando há poucas semanas.

**Para quem é:** depois de ler, uma pessoa que já opera Kubernetes consegue subir uma plataforma de agents no próprio cluster, ligá-la a um modelo local, dar ferramentas a um agent com permissão restrita e saber de antemão quanto isso custa em memória e em segundos — e onde ela vai travar. Este é o primeiro post da série e serve de glossário para os próximos: `Agent`, `ModelConfig`, `RemoteMCPServer`, harness e schedule aparecem aqui com a definição que os outros posts vão usar.

<div class="toc-box" markdown="1">
<strong>Neste post</strong>

* TOC
{:toc}
</div>

<div class="tiles">
<div class="tile"><div class="tile-value">16</div><div class="tile-label">agents, um diretório cada em Git</div></div>
<div class="tile"><div class="tile-value">0,7 GiB</div><div class="tile-label">memória do namespace em repouso (instantâneo)</div></div>
<div class="tile"><div class="tile-value">10</div><div class="tile-label">servidores MCP registrados no cluster</div></div>
<div class="tile foco"><div class="tile-value">26,5–33,6 s</div><div class="tile-label">invocação ponta a ponta, 3 execuções</div></div>
</div>

<div class="key" markdown="1">
**Em resumo**

- A plataforma inteira (controller, UI, servidor de ferramentas e harness) consome **262 Mi e 25 milicores** em repouso. Os 10 servidores MCP somam outros **450 Mi**, mais que a plataforma.
- Uma invocação de agent que faz uma busca no índice de notas e lê uma nota levou **26,5 s, 29,4 s e 33,6 s** em três execuções com o modelo local de 35 bilhões de parâmetros. Dispersão de 27% entre a menor e a maior.
- **Os schedules não são objetos do Kubernetes.** Eles vivem no banco do kagent, o que quebra a premissa de "tudo em Git" e exige uma fonte versionada em JSON aplicada por fora.
- Trocar o `ModelConfig` deixa cada agent `Ready=False` por cerca de **20 s**, e um `helm upgrade` desfaz qualquer `kubectl patch` feito à mão nesse objeto.
- Resultado negativo: um `RemoteMCPServer` apontando para um **IP literal** nunca fica pronto. A política de egress exige nome DNS; a solução é um `Service` sem selector com `EndpointSlice`.
- Não meço custo por tarefa nem taxa de sucesso aqui: a janela medida teve uma indisponibilidade do servidor de modelos, e esse número fica para o post 4, com uma semana limpa.
</div>

## O que os agents cuidam hoje

O laboratório tem três nós de virtualização, dezenas de contêineres e dois clusters Kubernetes. A operação disso é repetitiva e chata, e foi ela que virou o campo de treino para aprender o kagent. O que está no ar:

| Trabalho | O que o agent faz sozinho | Onde para |
|---|---|---|
| Atualização de contêineres | coleta pendências, classifica risco, aplica dentro da janela: snapshot, upgrade, verificação e rollback automático se falhar | contêineres críticos são marcados como manuais |
| Triagem de alertas | lê o alerta e as métricas, comenta a causa provável no tracker e fecha o que se resolveu sozinho | alerta crítico só é fechado por mim |
| Segurança | varredura semanal dos clusters e dos hipervisores, abre no máximo dois pedidos por rodada, com deduplicação | abre o pedido; não corrige nada |
| Pedidos em texto livre | transforma o pedido em especificação, e depois do meu "aprovado" aplica a mudança via pull request | aprovação e merge são meus |
| Diagnóstico de falhas | analisa o que falhou, anonimiza o conteúdo e decide se vale reenviar (no máximo duas vezes) | três falhas seguidas viram pendência humana |

<figure class="fig">
<img src="{{ '/assets/img/kagent-kubernetes-self-hosted/execucoes-pt.svg' | relative_url }}" alt="Barras empilhadas das execuções recentes por automação: triagem de alertas 9 concluídas de 50, executor de updates 20 de 50, triagem de pedidos 23 de 50, executor de pedidos 25 de 50, triagem de falhas 25 de 38, auditoria de updates 15 de 24, triagem do tracker 1 de 2, resumo diário 1 de 2, varredura de segurança 2 de 2. Azul concluiu, laranja falhou, cinza estourou o tempo." loading="lazy">
<figcaption>Execuções recentes por automação. O que olhar: a fatia laranja é grande porque a janela inclui quase 4 h com o servidor de modelos desligado — por isso este post não cita taxa de sucesso como número do desenho.</figcaption>
</figure>

<figure class="fig anim" tabindex="0">
<div class="anim-palco">
{% include diagramas/kagent-estados-pt.svg %}
</div>
<ol class="anim-passos">
<li>O agent de triagem escreve a especificação.</li>
<li>Só eu aprovo.</li>
<li>O executor abre o PR.</li>
<li>Só eu faço o merge.</li>
<li>O agent verifica no cluster.</li>
<li>PR fechado sem merge, ou falta informação: o pedido volta para a fila.</li>
</ol>
<figcaption>O caminho de um pedido e quem move cada passo. O que olhar: as duas setas vermelhas são as únicas que um agent não consegue acionar.</figcaption>
</figure>

Dois números dessa operação dão a escala: um upgrade que deu errado foi revertido por rollback automático em **82 s**, e a promoção de itens respeita um teto de **8 por dia**, com no máximo 2 em execução e 1 por host.

A pergunta técnica do post é, então: como fica essa operação quando cada agent é um **objeto do Kubernetes** declarado em Git, atendido por um modelo que roda no próprio laboratório? E qual o preço em memória, CPU e latência?

A resposta curta: o preço em recursos é baixo e previsível — menos de 1 GiB para a plataforma e todos os servidores de ferramentas. O preço real está na latência (dezenas de segundos por invocação), na dependência de uma GPU que nem sempre está ligada, e no fato de que uma parte do estado escapa do modelo declarativo.

## Ambiente

| Item | Valor |
|---|---|
| Cluster | k0s de nó único, em VM sobre Proxmox VE |
| Nó | 8 GiB usados de 11,6 GiB (69%); 1,7 vCPU em uso (28%) no momento da medição |
| Plataforma de agents | kagent 1.0.0 (controller 1.0.0, UI 1.0.0, servidor de ferramentas 0.3.0) |
| Harness | `kagent-default`, imagem v1.0.0, sandbox gVisor |
| Instalação | Helm via ArgoCD; CRDs em release separado (`kagent-crds` 1.0.0) |
| API dos CRDs | `api.kagent.dev/v1alpha3` |
| Modelo padrão | 35B-A3B (mistura de especialistas), quantizado, servido por llama.cpp em GPU doméstica de 24 GB, exposto por API compatível com OpenAI |
| Servidores MCP | 10 registrados: 1 oficial em Python, 4 próprios em Python a partir de ConfigMap, 1 em Go, mais instâncias de leitura de índice |
| Banco | Postgres no cluster (estado de sessões e schedules do kagent) |
| Estado na medição | cluster aquecido, carga normal dos agents periódicos, instantâneo entre 19:30 e 20:00 (BRT) de 2026-12-05 |

Cada medição de recurso vem de uma leitura instantânea do agregador de métricas do cluster, não de uma média. Isso está nos limites.

<figure class="fig anim" tabindex="0">
<div class="anim-palco">
{% include diagramas/kagent-ambiente-pt.svg %}
</div>
<ol class="anim-passos">
<li>A plataforma guarda sessões e schedules no Postgres.</li>
<li>Cada agent roda num sandbox, o harness.</li>
<li>O modelo fica fora do cluster, atrás de uma API OpenAI.</li>
<li>As ferramentas são servidores MCP que consultam serviços internos.</li>
</ol>
<figcaption>Onde cada peça roda. O que olhar: o modelo <strong>não</strong> está no cluster — ele é um serviço externo compatível com OpenAI, e o cluster de agents só guarda controle, ferramentas e estado.</figcaption>
</figure>

## Os oito objetos

O kagent instala oito tipos de recurso. Entender quem referencia quem é 80% da operação.

| Objeto | Responde a | Quantos aqui |
|---|---|---|
| `Agent` | o quê, com que prompt e com quais ferramentas | 16 |
| `AgentTemplate` | base reaproveitável de configuração | 1 |
| `Harness` | em que runtime o agent executa (sandbox, imagem) | 1 |
| `ModelConfig` | qual modelo atende, com que timeout | 4 |
| `ModelProviderConfig` | como falar com o provedor (endpoint, credencial) | 1 |
| `RemoteMCPServer` | de onde vêm as ferramentas | 10 |
| `EgressPolicy` | para onde o agent pode abrir conexão | por agent |
| `SandboxTemplate` | isolamento do runtime | 1 |

A leitura da tabela: o volume está em `Agent` e `RemoteMCPServer`. Todo o resto é infraestrutura que se escreve uma vez. Os quatro `ModelConfig` são papéis, não modelos diferentes: modelo padrão, planejador, rota para o modelo público e um de teste do planejador.

<pre class="mermaid">
flowchart LR
  A["Agent (16)"] --> H["Harness"]
  A --> MC["ModelConfig (4)"]
  A --> MCP["RemoteMCPServer (10)"]
  A --> EP["EgressPolicy"]
  H --> ST["SandboxTemplate"]
  MC --> MPC["ModelProviderConfig"]
  MPC --> R["Roteador de modelos (externo)"]
  MCP --> S["Serviço interno ou externo"]
  EP -. autoriza .-> S
  classDef foco fill:#FDF0E7,stroke:#DD8452,color:#0F1B2D
  class EP foco
</pre>
<ol class="anim-passos">
<li data-nos="A H ST">Cada Agent aponta para um Harness, que define o sandbox.</li>
<li data-nos="MC MPC R">O ModelConfig leva ao roteador de modelos, externo ao cluster.</li>
<li data-nos="MCP S">Os RemoteMCPServer dão acesso às ferramentas.</li>
<li data-nos="EP">A EgressPolicy autoriza a saída.</li>
</ol>

O objeto destacado é a `EgressPolicy`: ela não faz o agent funcionar, ela o autoriza a sair — e é onde a configuração mais quebra, como mostra a seção seguinte.

### Um agent em YAML

Um agent é um diretório em Git com um manifesto. Sanitizado, o mínimo viável é isto:

```yaml
apiVersion: api.kagent.dev/v1alpha3
kind: Agent
metadata:
  name: runbook-consulta
  namespace: <NAMESPACE>
spec:
  harnessRef:
    name: kagent-default
  modelConfig: default-model-config
  systemPrompt: |
    Você responde dúvidas de operação consultando o índice de notas.
    Só cite caminhos de nota devolvidos pelas ferramentas.
  tools:
    - type: McpServer
      mcpServer:
        name: notas-rag
        toolNames:
          - search_notes
          - read_note
```

Três decisões importantes estão nesse arquivo. A primeira é `modelConfig`: é o que diz se o agent fala com a GPU local ou com a API pública (assunto do post 2). A segunda é `toolNames`: a lista é **restritiva**, e um agent que não precisa escrever não recebe a ferramenta de escrita. A terceira é a frase do prompt sobre citar só caminhos devolvidos pelas ferramentas — sem ela, o modelo inventa caminhos de nota que não existem, comportamento que observei de forma consistente.

Os 16 agents vivem em diretórios irmãos, com um `_template` como ponto de partida. Isso faz do `git log` o histórico de mudanças de comportamento da plataforma, e é o principal ganho prático do modelo declarativo.

### Ferramentas: o que é MCP aqui

MCP (Model Context Protocol) é o protocolo pelo qual o agent descobre e chama ferramentas. No kagent cada servidor é um `RemoteMCPServer` em transporte HTTP streamable, com autenticação por cabeçalho lido de um Secret.

Os dez servidores do laboratório se dividem em três origens:

| Origem | Exemplos | Observação |
|---|---|---|
| Oficial do projeto consumido | integração com o gerenciador de tarefas | mais memória que os outros (145 Mi) |
| Próprios, Python em ConfigMap | tarefas, updates, redação de segredos | leem o script só ao iniciar: exige reinício após mudança |
| Prontos, em Go | observabilidade | 78 Mi, o mais barato por função entregue |

O detalhe que mais custou tempo: servidores MCP **fora** do cluster não podem ser referenciados por IP. A política de egress exige nome DNS, e um `RemoteMCPServer` com IP literal deixa o agent em `Compatible=False` com a mensagem de origem de egress inválida. A solução é criar um `Service` sem selector e um `EndpointSlice` apontando para o endereço, e usar o nome interno do serviço na URL. Reproduzi isso em 2026-12-05.

### Schedules: onde o modelo declarativo acaba

Dos 13 schedules, 10 estão ativos e 3 pausados. Eles disparam os agents periódicos: triagem de pedidos, execução, auditoria, triagem de alertas e uma varredura semanal de segurança.

E aqui está o limite honesto da promessa de GitOps: **schedule não é recurso do Kubernetes**. É registro no Postgres do kagent. Consequências práticas:

- a fonte de verdade que mantenho é um JSON versionado, aplicado por uma chamada gRPC; o cluster não reconcilia isso sozinho;
- restaurar o cluster a partir do Git não restaura os schedules sem esse passo;
- cinco CronJobs do Kubernetes complementam o que não convém a um agent (coleta determinística, promoção de itens), e esses sim são declarativos.

Prefiro dizer isso do que vender uma plataforma 100% declarativa que não existe.

## O pipeline completo: do gatilho ao efeito

<figure class="fig wide">
<img src="{{ '/assets/img/kagent-kubernetes-self-hosted/operacao-pt.gif' | relative_url }}" alt="Animação do caminho de uma operação: o gatilho (schedule, alerta ou pedido) ativa o agent; o agent chama o roteador de modelos, que manda o pedido para o modelo local de 35B na GPU de casa ou, em contexto grande, para o modelo público; o agent usa as ferramentas (tracker, leitura do cluster, playbook SSH com snapshot, upgrade e rollback); a mudança sai como pull request; o humano aprova e dá merge; o GitOps aplica e o agent verifica e fecha o item." loading="lazy">
<figcaption>O caminho completo de uma operação, passo a passo. O que olhar: o único nó em vermelho é o humano, e nada chega ao cluster sem passar por ele. <a href="{{ '/assets/img/kagent-kubernetes-self-hosted/operacao-estatica-pt.png' | relative_url }}">Versão estática</a>.</figcaption>
</figure>

Os objetos explicam a configuração, não o funcionamento. Na prática o laboratório tem cinco camadas: **o que aciona**, **quem pensa**, **o que ele pode tocar**, **qual modelo responde** e **o que muda no mundo**. O diagrama abaixo é o desenho real, com os papéis em vez dos nomes internos.

<pre class="mermaid">
flowchart TB
  subgraph G["1 · acionamento"]
    S["schedule do kagent (10 ativos)"]
    C["CronJob do Kubernetes (5, determinístico)"]
    E["evento: alerta do monitoramento"]
    H1["humano: comentário ou aprovação"]
  end
  subgraph A["2 · agents (16, declarados em Git)"]
    TR["triagem: pedido vira especificação"]
    EX["execução: aplica o que foi aprovado"]
    AU["auditoria: aprovar, esperar ou manual"]
    DG["diagnóstico: analisa o que falhou"]
  end
  subgraph F["3 · ferramentas (10 servidores MCP)"]
    MT["tracker: ler item, comentar, mudar estado"]
    MG["git: abrir PR em branch próprio"]
    MO["observabilidade: métricas e alertas"]
    MR["índice de notas: busca semântica"]
    MK["cluster: leitura de recursos"]
    MS["playbook por SSH com comando fixo"]
  end
  subgraph M["4 · decisão (modelos)"]
    RO["roteador semântico (regra de prioridade)"]
    L1["executor local 35B-A3B"]
    L2["planejador local"]
    PU["modelo público (API)"]
  end
  subgraph O["5 · efeito"]
    PR["pull request em branch do agent"]
    ES["novo estado do item"]
    EV["comentário com evidência"]
    GA["GitOps aplica no cluster"]
  end
  S --> A
  C --> MT
  E --> MT
  H1 --> A
  TR --> MT
  TR --> MR
  AU --> MT
  DG --> MO
  EX --> MG
  EX --> MK
  EX --> MS
  A --> RO
  RO --> L1
  RO --> L2
  RO --> PU
  MT --> ES
  MT --> EV
  MG --> PR
  PR --> H2["humano: revisa e faz merge"]
  H2 --> GA
  ES --> H1
  classDef foco fill:#FDF0E7,stroke:#DD8452,color:#0F1B2D
  class H1,H2 foco
</pre>
<ol class="anim-passos">
<li data-nos="S C E H1">Acionamento: schedule, CronJob, alerta ou um humano.</li>
<li data-nos="TR EX AU DG">Os agents, declarados em Git, fazem triagem, execução, auditoria e diagnóstico.</li>
<li data-nos="MT MG MO MR MK MS">As ferramentas são servidores MCP.</li>
<li data-nos="RO L1 L2 PU">O roteador escolhe o modelo por regra de prioridade.</li>
<li data-nos="PR ES EV">O efeito é um pull request, um novo estado ou um comentário com evidência.</li>
<li data-nos="H2 GA">Um humano faz o merge, e só então o GitOps aplica no cluster.</li>
</ol>

Dois pontos laranja no diagrama: eles são as **duas travas humanas**. Nenhum agent aprova um pedido e nenhum agent faz merge. Tudo que um agent de execução consegue fazer sozinho é abrir um pull request em um branch próprio, em caminhos permitidos; o efeito no cluster só existe depois que uma pessoa aceita.

### Como um agent é acionado

| Gatilho | Quem dispara | Exemplo aqui | Frequência |
|---|---|---|---|
| Schedule do kagent | o próprio kagent, a partir do banco | triagem de pedidos, execução, auditoria | de 5 em 5 min até semanal |
| CronJob do Kubernetes | o cluster | coleta de pendências de atualização, promoção de itens por política | diário e de 5 em 5 min |
| Evento | o receptor de alertas do monitoramento, que cria um item | alerta de disco ou de serviço fora do ar | quando acontece |
| Humano | uma resposta no tracker | pedido novo, aprovação, resposta a uma pergunta do agent | sob demanda |

A leitura importante: **o agent não é um processo que fica esperando**. Não existe pod por agent. Um gatilho cria uma sessão, a sessão roda em um sandbox efêmero e morre. É por isso que 16 agents custam 0 MiB em repouso e o custo fixo está nos servidores de ferramentas.

A separação entre schedule de agent e CronJob também é uma decisão de desenho, não um acaso: o que é **regra fixa** (janela de manutenção, limite de itens por dia, deduplicação) ficou em código determinístico, em CronJob. O que exige **interpretação** (ler um pedido em texto livre, escrever uma especificação, diagnosticar uma falha) ficou no agent. Essa fronteira é o assunto do post 6.

### O que acontece dentro de uma rodada

<pre class="mermaid">
sequenceDiagram
  participant S as gatilho
  participant K as controller
  participant H as harness (sandbox)
  participant M as modelo
  participant T as servidor MCP
  S->>K: dispara a execução
  K->>H: cria a sessão (prompt + lista de ferramentas permitidas)
  H->>M: mensagens + esquema das ferramentas
  M-->>H: "chame search_notes(...)"
  H->>T: HTTP com token da instância
  T-->>H: resultado compacto
  H->>M: resultado da ferramenta
  M-->>H: resposta final
  H-->>K: transcrição, estado e custo
</pre>
<ol class="anim-passos">
<li data-msgs="1">O gatilho dispara a execução.</li>
<li data-msgs="2">O controller cria a sessão no harness.</li>
<li data-msgs="3 4">O modelo recebe as ferramentas e pede uma chamada.</li>
<li data-msgs="5 6">O harness chama o servidor MCP.</li>
<li data-msgs="7 8">O resultado volta ao modelo, que responde.</li>
<li data-msgs="9">Transcrição, estado e custo voltam ao controller.</li>
</ol>

São três a quatro idas ao modelo por rodada, e é aí que vão os 26,5 a 33,6 s medidos. Duas consequências práticas que só aparecem quando se monta isso:

- **A ferramenta precisa devolver pouco.** Uma tool que lista o tracker inteiro estoura o contexto do slot de inferência. Troquei chamadas genéricas por ferramentas compactas, que devolvem só o próximo item e os campos necessários.
- **A lista de ferramentas entra em toda chamada.** Expor 30 tools a um agent cobra tokens em cada ida ao modelo. Filtrar por `toolNames` é tanto controle de permissão quanto economia.

### O executor: o modelo escolhe a ação, o código executa

<figure class="fig anim" tabindex="0">
<div class="anim-palco">
{% include diagramas/kagent-executor-pt.svg %}
</div>
<ol class="anim-passos">
<li>Primeiro, confere se há pelo menos 500 MB livres.</li>
<li>Tira um snapshot.</li>
<li>Faz o upgrade.</li>
<li>Verifica e, se passar, conclui.</li>
<li>No teste real, o upgrade falhou em 21 s e o rollback levou 82 s.</li>
<li>O item volta para a fila, sem reexecutar em laço.</li>
</ol>
<figcaption>O executor de atualizações é um playbook fixo. O que olhar: o ramo laranja — na execução real, o upgrade falhou em 21 s e o rollback automático devolveu o contêiner ao estado anterior em 82 s.</figcaption>
</figure>

O agent não escreve o comando que vai rodar na máquina: ele escolhe uma ação de uma lista fechada (snapshot, upgrade, verificar, reverter), e um comando fixo no outro lado recusa alvos protegidos. Essa separação existe porque texto de comando gerado por modelo falhou de formas que nenhum lint pega: flags que não existem, comandos truncados, verificação que reexecuta uma ação destrutiva. O post 6 detalha.

### A camada de decisão: três papéis, não um modelo

Nem todo pedido vai para o mesmo lugar. Os `ModelConfig` apontam para um roteador semântico, que escolhe o destino por regra de prioridade antes de a chamada chegar a uma GPU.

| Papel | Quem atende | Para quê | Limite conhecido |
|---|---|---|---|
| Executor | modelo local 35B-A3B na GPU de 24 GB | o trabalho normal dos agents | contexto por slot; prompts grandes estouram |
| Planejador | modelo local menor, em outra GPU | classificar e planejar antes de agir | 1 slot e cerca de 14 tokens/s: fila fácil |
| Rota pública | API de um modelo comercial | contexto muito grande e pedidos difíceis | cota e dependência externa |

A regra de prioridade vem antes do modelo: pedido com padrão de segredo nunca sai para a API pública; contexto acima de um limiar vai para a rota de contexto grande; o padrão é local. Essa é a parte mais interessante de operar IA em casa, e é o post 2 inteiro — aqui fica só a posição dela no pipeline.

O que aprendi montando esta camada: **a plataforma de agents é a parte fácil**. O que dá trabalho é a borda — contexto por slot, timeout coerente com a velocidade real do modelo, e o que fazer quando a GPU está desligada.

## Como reproduzir

**Pré-requisitos:** um cluster Kubernetes de nó único com cerca de 4 GiB livres, Helm, um endpoint compatível com OpenAI (pode ser llama.cpp local) e cerca de 40 minutos.

1. **Instale os CRDs e depois a aplicação**, em releases separados.

   ```bash
   helm install kagent-crds <REPO>/kagent-crds --version 1.0.0 -n <NAMESPACE> --create-namespace
   helm install kagent <REPO>/kagent --version <VERSAO> -n <NAMESPACE> -f values.yaml
   ```

   Critério de sucesso: `kubectl get crd | grep kagent.dev` lista oito recursos.

2. **Aponte o `ModelConfig` para o seu endpoint.** Faça isso nos `values.yaml`, não com `kubectl patch`: o próximo `helm upgrade` desfaz o patch.

   ```yaml
   modelConfig:
     provider: openAI
     openAI:
       baseUrl: http://<HOST_MODELO>:<PORTA>/v1
       model: <NOME_DO_MODELO>
       timeout: 600s
   ```

   Critério de sucesso: `kubectl get modelconfig` com o objeto presente e sem evento de erro.

3. **Registre um servidor MCP.** Se ele estiver fora do cluster, crie `Service` sem selector e `EndpointSlice` e use a URL interna `http://<servico>.<namespace>.svc.cluster.local:<porta>/mcp`.

   Critério de sucesso: `kubectl get remotemcpserver` com `Accepted=True`.

4. **Aplique o agent** do YAML acima.

   Critério de sucesso: as cinco condições em `True`. Essa sequência é o diagnóstico padrão:

   ```bash
   kubectl get agent <NOME> -o jsonpath='{range .status.conditions[*]}{.type}={.status} {end}'
   # Accepted=True EgressPoliciesApplied=True ResolvedRefs=True Compatible=True Ready=True
   ```

5. **Teste de fumaça**, uma linha, pelo CLI:

   ```bash
   kagent agent invoke --session "$(kagent agent session create --agent <NOME> -o id)" --task "liste suas ferramentas"
   ```

   Deve devolver a lista de ferramentas filtrada por `toolNames`. O timeout padrão do CLI é de 5 minutos; com modelo local e prompt grande, use `--timeout 15m`.

6. **Meça**, como fiz aqui: `kubectl top pod` para recursos e três invocações cronometradas da mesma tarefa.

**Variações que mudam o resultado:** o tamanho do prompt do sistema e a quantidade de ferramentas expostas alteram direto a latência, porque entram em cada chamada ao modelo; o número de slots do servidor de inferência divide o contexto disponível; e trocar sandbox gVisor por runtime padrão reduz o custo de inicialização do harness, ao custo do isolamento.

## Resultados

### Custo de recursos: os servidores de ferramentas custam mais que a plataforma

| Componente | CPU | Memória | Requests (CPU/mem) | Limits (CPU/mem) |
|---|---|---|---|---|
| Controller | 21m | 119 Mi | 100m / 128 Mi | 2 / 512 Mi |
| UI | 0m | 2 Mi | 100m / 256 Mi | 1 / 1 Gi |
| Servidor de ferramentas | 1m | 78 Mi | 100m / 128 Mi | 1 / 512 Mi |
| Harness (sandbox) | 3m | 63 Mi | sem | sem |
| MCP oficial (Python) | 5m | 145 Mi | sem | mem 512 Mi |
| MCPs próprios (Python, 3) | 5m cada | 55 / 69 / 49 Mi | 20m / 96 Mi | mem 256 Mi |
| MCP em Go | 1m | 78 Mi | 20m / 64 Mi | mem 256 Mi |
| MCP de índice (anterior) | 5m | 57 Mi | 20m / 128 Mi | mem 384 Mi |

<figure class="fig">
<img src="{{ '/assets/img/kagent-kubernetes-self-hosted/memoria-pt.svg' | relative_url }}" alt="Gráfico de barras horizontais da memória em uso por componente, em MiB: MCP oficial 145, controller 119, servidor de ferramentas 78, MCP em Go 78, MCP de updates 69, harness 63, MCP de índice 57, MCP de tarefas 55, MCP de redação 49, UI 2. Barras da plataforma em azul e barras dos servidores MCP em laranja." loading="lazy">
<figcaption>Memória em uso por componente, instantâneo. O que olhar: a maior barra não é do controller — é de um servidor de ferramentas em Python, com 145 MiB.</figcaption>
</figure>

Três leituras:

- **A plataforma é barata:** controller, UI, servidor de ferramentas e harness somam 262 Mi e 25 milicores. O namespace inteiro, em repouso, fica em cerca de 0,7 GiB e 50 milicores.
- **O custo cresce pelas ferramentas, não pelos agents.** Agent é configuração; não há processo por agent em repouso. Cada servidor MCP, sim, é um pod permanente. Dez deles somam 450 Mi — mais que a plataforma.
- **Linguagem importa nessa escala.** O servidor em Go usa 78 Mi; os em Python, de 49 a 145 Mi para funções mais simples. Em um nó de 11,6 GiB, isso decide quantas ferramentas caber.

Um agente de verdade só gasta durante a execução: os pods efêmeros dos CronJobs ficaram em cerca de 31 Mi cada.

### Latência: cerca de 30 s por invocação, e o modelo é o gargalo

Medi a mesma tarefa três vezes: um agent que faz uma busca semântica no índice de notas, lê uma nota e responde. Modelo local de 35B-A3B, prompts de 2 a 6 mil tokens por chamada.

| Execução | Tempo ponta a ponta |
|---|---|
| 1 | 26,5 s |
| 2 | 29,4 s |
| 3 | 33,6 s |

<figure class="fig">
<img src="{{ '/assets/img/kagent-kubernetes-self-hosted/latencia-pt.svg' | relative_url }}" alt="Gráfico de pontos com as três execuções em 26,5, 29,4 e 33,6 segundos, a mediana marcada em 29,4 e a faixa da amostra sombreada, com anotação de que três execuções não descrevem a distribuição." loading="lazy">
<figcaption>Três execuções da mesma tarefa. O que olhar: a faixa de 7,1 s entre a menor e a maior, com amostra de três — é variação, não um valor.</figcaption>
</figure>

A leitura:

- **O tempo é do modelo, não da plataforma.** São três a quatro chamadas ao modelo em sequência (decidir, chamar ferramenta, ler resultado, responder), cada uma com alguns milhares de tokens de prompt. O overhead do kagent aparece na inicialização do harness, na casa de milissegundos a poucos segundos.
- **A dispersão de 27% é esperada** num servidor de inferência compartilhado com uso interativo. Não isolei a GPU para medir.
- **Isso define o tipo de trabalho que cabe.** Com cerca de 30 s por invocação, agents periódicos a cada 5 ou 10 minutos são confortáveis; agents dentro de um fluxo interativo, não.

Para quem quiser auditar a medição, as sete perguntas de Gregg aplicadas a ela:

| Pergunta | Resposta |
|---|---|
| Qual é o limitador? | o servidor de inferência: tokens gerados por chamada, em sequência |
| Estava ajustado? | sim, servidor aquecido e configuração de produção do laboratório |
| Estourou limites físicos? | não; o modelo cabe na VRAM, prompts bem abaixo do contexto |
| Deu erro? | não nessas três execuções |
| Reproduz? | três execuções, faixa de 26,5 a 33,6 s; insuficiente para distribuição |
| Importa? | sim, é a tarefa real de um dos agents em uso |
| Aconteceu mesmo? | confirmado pelo log de sessão e pelos contadores do servidor de modelos |

### Diagnóstico: as cinco condições

Na prática, 90% dos problemas aparecem como uma dessas condições em `False`:

| Condição | Quando falha | O que verificar |
|---|---|---|
| `Accepted` | manifesto inválido | schema do objeto |
| `ResolvedRefs` | referência inexistente | nome de `ModelConfig`, harness, MCP |
| `EgressPoliciesApplied` | destino não autorizado | política de egress do agent |
| `Compatible` | origem de egress inválida | **IP literal na URL do MCP** |
| `Ready` | reconciliação em curso | esperar; ~20 s após mudança de `ModelConfig` |

## O que deu errado

| Sintoma | Causa | Correção |
|---|---|---|
| Agent `Compatible=False` depois de registrar um MCP externo | URL do `RemoteMCPServer` com IP literal; a política de egress exige nome DNS | `Service` sem selector + `EndpointSlice`, URL interna do serviço |
| Mudança de timeout do modelo revertida sem aviso | `ModelConfig` é gerenciado pelo Helm; `helm upgrade` desfaz `kubectl patch` | persistir o valor nos `values.yaml` |
| MCP próprio continua com o comportamento antigo após editar o script | o pod lê o ConfigMap só na inicialização | `rollout restart` depois de regenerar o ConfigMap |
| Agents de um MCP param sem o MCP ter caído | troca de servidor sem revalidar os agents que o usam | conferir `Accepted` do MCP **e** as condições de cada agent |
| Falhas em série de todos os agents, em cerca de 30 s cada | o servidor de modelos fora do ar; sem destino, a chamada falha rápido | fora do escopo da plataforma: é dependência externa, e precisa de alarme próprio |

A última linha é o achado mais útil para quem for montar isso: a plataforma **não** degrada graciosamente quando o modelo sai do ar. Ela falha rápido e repete no próximo horário. Nos meus números, isso produziu centenas de requisições sem destino em uma tarde, e é a razão pela qual este post não publica taxa de sucesso.

### As saídas que você vai ver

Três desses erros têm sintoma parecido — "o agent parou de funcionar" — e saída diferente. Vale reconhecer cada uma.

**1. MCP externo referenciado por IP.** O objeto do MCP é aceito, o agent não:

```text
$ kubectl get remotemcpserver notas-rag -o jsonpath='{.status.conditions[*].type}={..status}'
Accepted=True

$ kubectl get agent runbook-consulta \
    -o jsonpath='{range .status.conditions[*]}{.type}={.status} {end}'
Accepted=True EgressPoliciesApplied=True ResolvedRefs=True Compatible=False Ready=False

$ kubectl get agent runbook-consulta -o jsonpath='{.status.conditions[?(@.type=="Compatible")].message}'
invalid egress origin "203.0.113.10:8080": expected a DNS name
```

A armadilha é a primeira linha: o servidor MCP fica verde. Quem olha só para ele conclui que o problema está no agent.

**2. ConfigMap novo, código velho.** Depois de regenerar o ConfigMap de um MCP escrito por mim, o pod continua com a versão anterior, porque lê o script só ao iniciar. A verificação é comparar o que está no ConfigMap com o que está rodando:

```bash
kubectl get cm notas-rag-src -o jsonpath='{.data.server\.py}' | grep -c "nome_da_tool_nova"   # 1
kubectl exec deploy/notas-rag -- grep -c "nome_da_tool_nova" /app/server.py                   # 0
kubectl rollout restart deploy/notas-rag
```

**3. Servidor de modelos desligado.** As condições do agent continuam todas em `True` — não é problema de configuração — e a execução morre depois de poucos segundos:

```text
A2A task TASK_STATE_FAILED
```

Esse é o modo de falha mais chato de diagnosticar justamente porque o Kubernetes diz que está tudo bem. O alarme precisa ser do lado do modelo, não do lado do cluster.

## O que ganhei e o que perdi

Trocar agents soltos por objetos do cluster não é só ganho. O que mudou de verdade, medido ou observado neste laboratório:

| Ganho | Preço |
|---|---|
| `git log` vira o histórico de mudanças de comportamento dos agents | o ciclo de edição fica mais lento: commit, reconciliação, `rollout restart` quando é MCP |
| Permissão por ferramenta (`toolNames`) e egress por agent | mais objetos para manter em sincronia; a maior parte das quebras é de referência ou egress |
| Custo fixo pequeno e previsível (0,7 GiB no namespace) | cada ferramenta nova é um pod permanente: as ferramentas já custam mais que a plataforma |
| Execução isolada em sandbox efêmero, sem processo por agent | latência de dezenas de segundos, o que exclui uso interativo |
| Modelo local: dado não sai de casa, sem cobrança por token | o cluster depende de uma GPU que nem sempre está ligada, e falha rápido quando ela não está |

Não comparei isto com serviços de agents gerenciados nem com um orquestrador escrito à mão: não rodei nenhum dos dois neste ambiente. A comparação honesta disponível é contra o que eu tinha antes — scripts em máquinas diferentes — e nessa comparação o ganho de rastreabilidade pagou o custo de latência.

## Limites

- Todos os números de CPU e memória são **leitura instantânea** entre 19:30 e 20:00 de 2026-12-05, não média nem pico. Para dimensionar de verdade, faltam séries no tempo.
- A latência tem **três execuções** de **uma** tarefa, num servidor de inferência compartilhado. Não vale como distribuição e não cobre tarefas com mais chamadas de ferramenta.
- O tempo de 20 s para `Ready` após mudança de `ModelConfig` foi medido em 2026-11-30, não repetido nesta sessão (evitei interromper os agents ativos).
- **Não publico taxa de sucesso dos agents.** A janela disponível inclui quase quatro horas com o servidor de modelos desligado, o que contamina a contagem. Fica para o post 4, após uma semana sem interrupções.
- Também não meço custo por tarefa, nem comparo com agents hospedados por terceiros.
- Não avaliei o isolamento do sandbox: uso gVisor por padrão e não testei fuga.
- Versão única: kagent 1.0.0. Nada aqui foi validado em outra versão nem em cluster de múltiplos nós.

## Conclusão e próximo passo

Uma plataforma de agents declarativa cabe folgada em um nó modesto: 0,7 GiB e 50 milicores para 16 agents, 10 servidores de ferramentas e todo o controle. O que custa é o modelo — cerca de 30 s por invocação — e é isso que define o tipo de trabalho que faz sentido delegar: tarefa periódica, sim; interação, não.

Se for repetir, comece pelo caminho mais curto: um agent, um servidor MCP e um modelo local. O primeiro erro quase certo é o egress com IP literal; o segundo é esquecer o `rollout restart` depois de mudar uma ferramenta.

O próximo post da série abre a camada que ficou de fora aqui: como o roteador decide, por requisição, entre a GPU local e a API pública, e o que isso custa em latência e em cota.

Se você está rodando agents em casa, tenho uma pergunta genuína: alguém encontrou uma forma de versionar os agendamentos junto com o resto, sem a gambiarra do JSON aplicado por fora?

## Material para reproduzir

Em [`labs/kagent-kubernetes-self-hosted/`](https://github.com/mariomenezes/mariomenezes.github.io/blob/main/labs/kagent-kubernetes-self-hosted/): valores de Helm sanitizados, o `Agent` mínimo, um `RemoteMCPServer` de exemplo com `Service` e `EndpointSlice`, os dados brutos das medições e o script que gera as figuras.

## Referências

1. kagent — documentação do projeto, CRDs e instalação por Helm. <https://kagent.dev/> — sustenta os nomes e o papel de cada objeto (`Agent`, `Harness`, `ModelConfig`, `RemoteMCPServer`).
2. Model Context Protocol — especificação, incluindo o transporte HTTP streamable. <https://modelcontextprotocol.io/> — sustenta a descrição do transporte e da descoberta de ferramentas.
3. Kubernetes — `Service` sem selector e `EndpointSlice`. <https://kubernetes.io/docs/concepts/services-networking/service/#services-without-selectors> — sustenta a solução para o MCP fora do cluster.
4. gVisor — modelo de isolamento do sandbox usado pelo harness. <https://gvisor.dev/docs/> — sustenta a afirmação sobre o runtime, não sobre sua eficácia (não testada aqui).
5. llama.cpp — servidor com API compatível com OpenAI. <https://github.com/ggml-org/llama.cpp> — sustenta a forma como o modelo local é consumido.
6. Brendan Gregg, "Evaluating the Evaluation: A Benchmarking Checklist" (2018). <https://www.brendangregg.com/blog/2018-06-30/benchmarking-checklist.html> — origem das sete perguntas aplicadas à medição de latência.

---

**Mario Menezes** — infraestrutura, Kubernetes e service mesh. Comentários, dúvidas ou correções: [LinkedIn](https://www.linkedin.com/in/mario-a-menezes-costa/).
