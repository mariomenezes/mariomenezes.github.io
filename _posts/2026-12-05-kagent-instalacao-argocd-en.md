---
title: "Installing kagent 1.0 with ArgoCD: six charts, a local model and the 16 agents running today"
lang: en
permalink: /en/2026/12/05/kagent-instalacao-argocd/
image: /assets/img/kagent-instalacao-argocd/cover-en.png
description: "Step-by-step GitOps installation of kagent 1.0 (an ApplicationSet with six charts in sync waves), wiring it to a local model, what each of the 16 agents does, and what the 269 most recent scheduled runs show."
resumo: "How to set up kagent 1.0 with ArgoCD: six charts in order, a local model outside the cluster, a first agent and a schedule. Plus what the 16 agents do and the measured success rate, with the outage that skews it."
---

*[Leia em português]({{ "/pt/2026/12/05/kagent-instalacao-argocd/" | relative_url }})*

<p class="status"><span class="pill">AGENTS series · post 8 (installation)</span> <span>kagent 1.0.0 · measurements from December 5, 2026 · version 1</span></p>

<p class="lead"><a href="{{ '/en/2026/12/05/kagent-kubernetes-self-hosted/' | relative_url }}">Post 1</a> showed what the platform is and what it costs. This one shows <strong>how to install it with GitOps</strong>, how to connect it to a local model, what each of the 16 agents does, and what the scheduled runs have shown so far, including a success rate that is not good.</p>

This is a lab, not production: a single-node cluster, one home GPU and no availability guarantee. The numbers hold for this environment.

<div class="tiles">
<div class="tile"><div class="tile-value">6</div><div class="tile-label">charts in 5 sync waves: kagent depends on Substrate, which depends on the CRDs</div></div>
<div class="tile"><div class="tile-value">16</div><div class="tile-label">agents in 10 roles, with 13 schedules (10 active)</div></div>
<div class="tile foco"><div class="tile-value">~66%</div><div class="tile-label">success in scheduled runs outside an outage (54 of 82; ~85% in another window: 44 of 52)</div></div>
<div class="tile"><div class="tile-value">~96%</div><div class="tile-label">of the requests on Dec 4 and 5 were served by the local model (bias: dominated by the agents' own traffic)</div></div>
</div>

<div class="key" markdown="1">
**Summary**

- **The installation is an `ApplicationSet` with six charts**, all at version `1.0.0`, from the project's OCI registry, in sync waves: CRDs (0), podcert (1), Substrate (2), atelet (3) and kagent (4). The kagent chart values point to Substrate, so it has to be ready first.
- **A model outside the cluster needs a DNS name.** A selector-less `Service` with an `EndpointSlice` works; a literal IP in the URL leaves the agent `Ready=False`.
- **Outside an outage of the model server, scheduled-run success was ~66% (10h to 16h UTC) and ~85% (21h to 22h UTC).** The cause of the failures in the first window was not investigated. This is not a platform that "just works": it needs human review and guardrails.
- **The window is short.** The API returns the last 50 runs of each schedule (8 to 12 hours for the frequent ones). There is no long series.
- **Agents fail in predictable ways** (they invent the cause of a failure, cite paths that do not exist, generate invalid commands). That is why anything that changes state goes through a PR with human approval or a fixed playbook.
</div>

## Environment

Hardware and resource cost are in [post 1]({{ "/en/2026/12/05/kagent-kubernetes-self-hosted/" | relative_url }}). What matters here:

| Item | Value |
|---|---|
| Agents cluster | k0s v1.37.2, single node (VM), 6 vCPU, ~11.4 GiB, Debian 12, kernel 6.12 |
| GitOps | ArgoCD 3.6.4 on another cluster; one repository manages both |
| kagent | 1.0.0 (controller, UI, `kagent-tools` 0.3.0), OCI chart |
| Substrate | 1.0.0; worker `ateworker-gvisor` v1.0.0 (gVisor sandbox, chart default) |
| Secrets | Sealed Secrets; no plaintext secret in the repository |
| Main model | Qwen3.6-35B-A3B Q4_K_M, llama.cpp (Vulkan), 24 GB GPU, 128k context (2 slots of 64k) |
| Fallback | same model on two 16 GB GPUs, 128k, ~53 tok/s |
| Planner | Qwen3.8-Flash-Next on another 16 GB GPU |
| Routing | semantic router, plus a shim that normalizes errors and does failover |
| Task tracker | self-hosted (the agents' requests and results live there) |
| State during measurement | 2026-12-05; the model server was off from ~14h to ~17h47 (local time, UTC-3) |

## Architecture

<pre class="mermaid">
flowchart LR
  GIT[("Git repository")] --> A["ArgoCD (hub cluster)"]
  A --> CRD["kagent-crds and substrate-crds"]
  CRD --> SUB["substrate (podcert, substrate, atelet)"]
  SUB --> K["kagent (controller, UI, tools)"]
  K --> AG["16 Agents and 13 schedules"]
  AG -->|"tools over MCP"| M["10 RemoteMCPServer"]
  AG -->|"OpenAI API"| SH["shim (normalized errors and failover)"]
  SH --> G1["24 GB GPU"]
  SH -.->|"fallback"| G2["2 x 16 GB GPUs"]
</pre>
<ol class="anim-passos">
<li data-nos="GIT A">ArgoCD reads the Git repository.</li>
<li data-nos="CRD">The CRDs go in first.</li>
<li data-nos="SUB">Then Substrate.</li>
<li data-nos="K AG">Only then kagent, with agents and schedules.</li>
<li data-nos="M">Agents reach tools over MCP.</li>
<li data-nos="SH G1 G2">The model is called through a shim, with failover to the 16 GB GPUs.</li>
</ol>

*Figure 1. The ApplicationSet waves follow the dependencies: CRDs, then Substrate, then kagent. The agents are applied by other ArgoCD Apps, one per directory.*

## How to install

Prerequisites: a Kubernetes cluster (tested on k0s 1.37), ArgoCD, a model server with an OpenAI-compatible API (llama.cpp, vLLM or similar) and Sealed Secrets (or another secrets mechanism). Estimated time: about an hour if the model already exists. **I did not redo the installation from scratch for this post**: the steps come from the environment running today, and validation on a clean cluster is left for v2.

**1. The six charts, in order.** An `ApplicationSet` with a list generator and `argocd.argoproj.io/sync-wave`:

```yaml
# excerpt: each element becomes an App `agents-<name>`
- {name: kagent-crds,       ns: kagent,                           repo: ghcr.io/kagent-dev/kagent/helm,    wave: "0"}
- {name: substrate-crds,    ns: ate-system,                       repo: ghcr.io/kagent-dev/substrate/helm, wave: "0"}
- {name: substrate-podcert, ns: podcertificate-controller-system, repo: ghcr.io/kagent-dev/substrate/helm, wave: "1"}
- {name: substrate,         ns: ate-system,                       repo: ghcr.io/kagent-dev/substrate/helm, wave: "2"}
- {name: substrate-atelet,  ns: ate-system,                       repo: ghcr.io/kagent-dev/substrate/helm, wave: "3"}
- {name: kagent,            ns: kagent,                           repo: ghcr.io/kagent-dev/kagent/helm,    wave: "4"}
```

Each chart uses `targetRevision: "1.0.0"` and one values file per name in Git (`$values/.../<name>.values.yaml`). *Success criterion:* the six Apps `Synced/Healthy`; `kagent` and `ate-system` pods `Running`.

**2. The local model in `ModelConfig`.** In the `kagent` chart values:

```yaml
providers:
  default: openAI
  openAI:
    provider: OpenAI
    model: <LOCAL_MODEL>
    apiKeySecretRef: kagent-openai
    apiKeySecretKey: OPENAI_API_KEY
    config:
      baseUrl: http://<MODEL_SERVICE>.kagent.svc.cluster.local:8081/v1
      timeout: 900
substrateWorkerPool:
  create: true
  workerImage: ghcr.io/kagent-dev/substrate/ateworker-gvisor:v1.0.0
```

The 900 s `timeout` exists because a local model with long context blows through the default. The gVisor sandbox is the chart default; microVM needs KVM and assets that kagent does not install, and I did not use it. *Criterion:* `kubectl -n kagent get modelconfig` lists `default-model-config`.

**3. A model outside the cluster: DNS name, not IP.** If the model server runs on another machine, create a selector-less `Service` and an `EndpointSlice` for the IP, and use the Service name in `baseUrl`:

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
endpoints: [{addresses: ["<MODEL_SERVER_IP>"], conditions: {}}]
ports: [{name: "", port: 8081, protocol: TCP}]
```

`conditions: {}` and the empty port `name` keep ArgoCD from marking the App `OutOfSync` because of fields the server fills in.

**4. First agent.** A read-only `Agent` with four tools from `kagent-tool-server` (shipped with the chart):

```yaml
apiVersion: api.kagent.dev/v1alpha3
kind: Agent
metadata: {name: analyst, namespace: kagent}
spec:
  harnessRef: {name: kagent-default}
  template:
    inline:
      modelConfig: {name: default-model-config}
      systemPrompt: |
        You are a READ-ONLY cluster analyst. Never change anything.
        Cite the data (value, pod, namespace) behind every claim.
      tools:
      - mcp:
          server: {kind: RemoteMCPServer, name: kagent-tool-server}
          tools: [k8s_get_resources, k8s_describe_resource, k8s_get_events, k8s_get_pod_logs]
```

*Criterion:* `kubectl -n kagent get agent analyst` shows `Ready=True`.

**5. Smoke test.**

```bash
kubectl -n kagent port-forward svc/kagent-controller 8083:8083 &
kagent agent session create --agent analyst        # no namespace prefix
kagent agent invoke --session <id> --task "List the pods that are not Running"
```

It should answer within tens of seconds, with real data from the cluster.

**6. Schedule.** Schedules live in kagent's database; they are not Kubernetes resources. I keep one JSON per schedule in Git and apply it over gRPC (`grpcurl` with the kagent `.proto` files):

```json
{"agent": {"namespace": "kagent", "name": "analyst"},
 "request_id": "analyst-weekly-1",
 "config": {"name": "analyst-weekly", "schedule": "0 8 * * 1", "time_zone": "America/Sao_Paulo",
            "paused": false, "execution_timeout": "1800s",
            "prompt": "Run your weekly review following your instructions."}}
```

**7. MCPs with a token.** One `RemoteMCPServer` per server, with the token in a Secret through `headersFrom`. In each Agent, list only the tools it may call.

**Change flow.** I edit the agent YAML, open a PR, ArgoCD applies it. The new prompt takes effect on the next session. Changing the `ModelConfig` leaves agents `Ready=False` for ~20 s while kagent rebuilds the worker snapshot, and `kubectl patch` on that object is lost on the next `helm upgrade`: the change goes into the values.

## The 16 agents

| Agent | When it runs | What it is for |
|---|---|---|
| triagem-pedidos | every 10 min | reads the request in the tracker and comments a specification |
| executor-pedidos | every 10 min | runs an approved request (only opens a PR, never on `main`) and verifies after the merge |
| planejador-updates, auditor-updates, executor-updates | daily; hourly; every 5 min | plans, audits and runs LXC updates (snapshot, upgrade, rollback) |
| alertas-homelab | every 15 min | Prometheus alert triage |
| saude-diaria, capacidade-semanal | 07:30 daily; Monday 07:45 | health summary and capacity trend |
| seguranca-homelab | Monday 08:00 | reads Trivy Operator reports and opens up to 2 requests per run |
| triagem-falhas | every 30 min | diagnoses failed items; for the public model it only sends anonymized text |
| triagem-plane | 09h, 13h and 17h on weekdays | triage of recent tracker items |
| runbook-homelab | on demand | answers "how did I do X?" by searching the homelab notes |
| analista, logs, postmortem, triage | on demand | cluster reading, logs and post-mortem drafts |

A request flows like this: `Pedido` (request) → triage comments → **a human moves it to `Aprovado` (approved)** → the executor opens the PR → **a human merges** → ArgoCD applies → the executor verifies in the cluster and comments the evidence. No agent moves a request to `Aprovado`.

## Results

### Scheduled runs

| Schedule | Runs | Success | Failure | Timeout |
|---|---|---|---|---|
| executor-pedidos (*/10) | 50 | 25 | 21 | 4 |
| triagem-pedidos (*/10) | 50 | 23 | 22 | 5 |
| executor-updates (*/5) | 50 | 20 | 29 | 0 |
| alerts (*/15) | 50 | 9 | 36 | 5 |
| triagem-falhas (*/30) | 38 | 25 | 7 | 6 |
| auditor-updates (hourly) | 24 | 15 | 8 | 1 |
| others (daily and weekly) | 7 | 6 | 1 | 0 |
| **Total** | **269** | **123** | **124** | **22** |

*Reading:* the total (46% success) **is not the system's rate**. Between 17h and ~20h47 UTC the model server was off: the shim logged 348 requests with no destination, and the agents failed in about 30 s with `A2A task TASK_STATE_FAILED`. Outside that window, 10h to 16h UTC had 54 successes in 82 runs (~66%), and 21h to 22h UTC had 44 in 52 (~85%). **The cause of the failures between 10h and 16h was not investigated** (at 13h there were 4 failures in 7). The window is a single afternoon and one evening; a stable number needs a repeat after a week without shutdowns.

### Tokens served by the local model

From the shim log (200 responses, Nov 24 to Dec 6):

| Path | Requests | New input | Cached input | Output |
|---|---|---|---|---|
| Main GPU (35B) | 3,403 | 7.29 M | 102.9 M | 1.00 M |
| Fallback | 642 | 1.10 M | 37.2 M | 0.14 M |
| Planner | 145 | 0.23 M | 2.9 M | 0.08 M |
| **Total** | **4,190** | **8.6 M** | **143 M** | **1.22 M** |

On the main GPU that was ~2.7 M tokens per day (new input plus output) on Dec 4 and 5. The local KV cache has no usage cost.

## What went wrong

The egress, `Ready=False` and schedules-outside-Git issues are in [post 1]({{ "/en/2026/12/05/kagent-kubernetes-self-hosted/" | relative_url }}). The rest:

| Condition | Symptom | Cause and fix |
|---|---|---|
| Editing the script of an in-house MCP | the agent uses the old version | the MCP reads its ConfigMap only on start: `rollout restart` after regenerating |
| Prompt above the slot context | the router returns `invalid error response` | llama.cpp returns an error with extra fields and the strict decoder rejects it; a shim normalizes the error to the standard format |
| Local model with a long prompt | run timeout | `ModelConfig` `timeout` (900 s) and the schedule `execution_timeout` |
| Agent reports the cause of a failure | the described cause was not the real one | check the PR, files and cluster state; do not trust the comment |
| Agent generates a shell command | commands that do not exist (`apt-get list`) or truncated ones | the model defines scope and risk; execution is a fixed playbook (snapshot, upgrade, check, rollback) |
| Agent cites a vault note | cites a path that does not exist | the prompt only allows citing paths returned by the tools, and the MCP refuses paths outside its scope |

## Economics (partial)

- **I do not convert to money.** GPU energy and equipment depreciation are not computed; this is marginal cost.
- **What the data supports:** in 12 days, 4,190 requests (8.6 M new input tokens, 143 M reused from cache and 1.22 M output) were served locally, and ~96% of the requests on Dec 4 and 5 stayed on the local network.
- **What that means:** subscription plans for public models limit usage per window. The official Pro plan page describes a five-hour session limit and a weekly limit, and says the number of messages depends on message length, attachments, the conversation and the model; **I did not find a published token figure**. So these tokens cannot be converted into a percentage of the quota or into messages. The post only claims that this automated traffic did not compete with the quota of a limited plan.
- **What is missing:** separating agent traffic from interactive use. The shim log did not record the client; it started on Dec 5, and the seven-day measurement goes into the next version.

## Limits

- **Single node, no high availability.** If the cluster or the model server goes down, the agents stop; the Dec 5 outage is the example.
- **Short run window** (last 50 per schedule) and **the cause of the failures between 10h and 16h UTC was not investigated**.
- **Installation not repeated from scratch** for this post: the walkthrough comes from the environment in use.
- **Quality and latency of a local model are not equivalent to a public model.** The post does not compare them.
- **The local-request percentage is dominated by the agents' traffic.** There is no reliable split from interactive use yet.
- A single version, kagent 1.0.0; no validation on another version or on a multi-node cluster.

## Material to reproduce

In [`labs/kagent-gitops/`](https://github.com/mariomenezes/mariomenezes.github.io/blob/main/labs/kagent-gitops/): `applicationset.yaml`, `kagent.values.yaml`, `modelo-externo.yaml`, `remotemcpserver.yaml`, `agent-minimo.yaml`, `schedule-exemplo.json` and `sched.sh`, all with placeholders (`<MODELO_LOCAL>`, `<IP_DO_SERVIDOR_DE_MODELO>`). No real key or address.

## References

1. kagent: project documentation and chart README (`gvisor` sandbox by default, `microvm` optional). <https://kagent.dev/> and <https://github.com/kagent-dev/kagent>.
2. ArgoCD: sync waves in `ApplicationSet`. <https://argo-cd.readthedocs.io/>.
3. Kubernetes: selector-less `Service` and `EndpointSlice`. <https://kubernetes.io/docs/concepts/services-networking/service/#services-without-selectors>.
4. Claude Help Center: "What is the Pro plan?" (five-hour session and weekly limits), accessed on 2026-12-05. <https://support.claude.com/en/articles/8325606-what-is-the-pro-plan>.
5. Series post 1: [16 declarative agents in 0.7 GiB: kagent 1.0 on self-hosted Kubernetes]({{ "/en/2026/12/05/kagent-kubernetes-self-hosted/" | relative_url }}).

---

**Mario Menezes** — infrastructure, Kubernetes and service mesh. Comments, questions or corrections: [LinkedIn](https://www.linkedin.com/in/mario-a-menezes-costa/).
