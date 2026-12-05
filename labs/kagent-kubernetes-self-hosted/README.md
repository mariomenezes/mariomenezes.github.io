# kagent 1.0 em Kubernetes self-hosted — material de reprodução

Material do post "16 agents declarativos por 0,7 GiB".

## Ambiente medido

- Cluster k0s de nó único em VM sobre Proxmox VE; 8 GiB usados de 11,6 GiB, 1,7 vCPU em uso.
- kagent 1.0.0 (controller, UI, servidor de ferramentas 0.3.0, harness com sandbox gVisor), instalado por Helm.
- Modelo: 35B-A3B quantizado, servido por llama.cpp em GPU de 24 GB, API compatível com OpenAI, fora do cluster.
- Medição em 2026-12-05, entre 19:30 e 20:00 (horário local).

## Conteúdo

```
config/agent-minimo.yaml        Agent mínimo (sanitizado)
config/mcp-externo.yaml         RemoteMCPServer + Service sem selector + EndpointSlice
config/values-modelconfig.yaml  trecho dos values do Helm com o ModelConfig
data/recursos.json              CPU, memória, requests/limits por componente e inventário
data/latencia.json              3 execuções cronometradas da mesma tarefa
scripts/estilo.py               estilo comum das figuras (paleta do blog)
scripts/make_figures.py         gera ambiente, memória, latência e capa, em pt e en
```

## Como coletar os mesmos números

```bash
# inventário
kubectl get agent,remotemcpserver,modelconfig -n <NAMESPACE> --no-headers | wc -l
kubectl get crd | grep kagent.dev

# recursos (leitura instantânea; exige metrics-server)
kubectl top pod -n <NAMESPACE>
kubectl get pod -n <NAMESPACE> -o custom-columns=\
'NOME:.metadata.name,REQ:.spec.containers[*].resources.requests,LIM:.spec.containers[*].resources.limits'

# condições de um agent
kubectl get agent <NOME> -n <NAMESPACE> \
  -o jsonpath='{range .status.conditions[*]}{.type}={.status} {end}'

# latência ponta a ponta (repetir 3 vezes)
time kagent agent invoke --timeout 15m \
  --session "$(kagent agent session create --agent <NOME> -o id)" \
  --task "<tarefa fixa>"
```

## Como gerar as figuras

```bash
docker run --rm -u $(id -u):$(id -g) -e HOME=/tmp \
  -v "$PWD/scripts:/w" -v "$PWD/data:/d" -v "<repo>/assets/img/kagent-kubernetes-self-hosted:/out" \
  python:3.12-slim sh -c 'pip install -q --user matplotlib && cd /w && python3 make_figures.py /d /out'
```

Saída esperada: `ok`, e oito arquivos (`ambiente`, `memoria`, `latencia` em `-pt.svg` e `-en.svg`, mais `cover-pt.png` e `cover-en.png`).

## Limites dos dados

- `recursos.json` é uma leitura instantânea, não média nem pico.
- `latencia.json` tem 3 execuções de 1 tarefa, com a GPU compartilhada com uso interativo: é faixa, não distribuição.
- Taxa de sucesso dos agents **não** está aqui: a janela disponível inclui uma indisponibilidade do servidor de modelos.
