# labs/kagent-gitops

Material para reproduzir o setup do post "kagent no homelab". Todos os arquivos usam placeholders; **nenhum valor real** (endereços, chaves, nomes de servidores).

| Arquivo | O que faz |
|---|---|
| `applicationset.yaml` | ApplicationSet (ArgoCD) com os 6 charts em sync waves (CRDs -> Substrate -> kagent) |
| `kagent.values.yaml` | values do chart `kagent`: Substrate, `ModelConfig` apontando para um modelo local, worker gVisor |
| `modelo-externo.yaml` | `Service` sem selector + `EndpointSlice` para um servidor de modelo fora do cluster (egress exige DNS) |
| `remotemcpserver.yaml` | `RemoteMCPServer` com token em Secret por `headersFrom` |
| `agent-minimo.yaml` | Agent somente leitura com 4 tools do `kagent-tool-server` |
| `schedule-exemplo.json` | schedule semanal (cron) para o agent |
| `sched.sh` | wrapper de `grpcurl` para o serviço de schedules do kagent |

## Passos
1. Substitua os placeholders `<...>`.
2. Aplique o `applicationset.yaml` no cluster que roda o ArgoCD e confirme os 6 Apps `Synced/Healthy`. Critério: pods de `kagent` e `ate-system` em `Running`.
3. Se o modelo estiver fora do cluster, aplique `modelo-externo.yaml` e use o nome DNS no `baseUrl`.
4. Aplique `agent-minimo.yaml`. Critério: `kubectl -n kagent get agent analista` com `Ready=True`.
5. Fumaça: `kagent agent session create --agent analista`; `kagent agent invoke --session <id> --task "Liste os pods que nao estao Running"`.
6. Schedule: `kubectl -n kagent port-forward svc/kagent-controller 8083:8083`; `./sched.sh CreateScheduledRun "$(cat schedule-exemplo.json)"` (precisa dos `.proto` do kagent em `./proto` e do `grpcurl`).

## Versões usadas
kagent 1.0.0, Substrate 1.0.0, worker `ateworker-gvisor` v1.0.0, k0s v1.37.2, ArgoCD 3.6.4.
