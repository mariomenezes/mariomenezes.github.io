---
title: "16 agents running my home lab: updates, alerts and PRs with kagent on Kubernetes"
lang: en
permalink: /en/2026/12/05/kagent-kubernetes-self-hosted/
description: "Experimenting with kagent 1.0: declarative agents operating a real home lab — container updates with rollback, alert triage, a security sweep and free-text requests turned into pull requests. Full pipeline, human gates and the measured cost (0.7 GiB, ~30 s per invocation)."
resumo: "I put 16 agents to work operating my home lab: updating containers with snapshot and rollback, triaging alerts, sweeping for security findings and turning requests into pull requests. I still approve and merge. The design, the failures and the measured cost."
image: /assets/img/kagent-kubernetes-self-hosted/cover-anim-en.png
---

*[Leia em português]({{ "/pt/2026/12/05/kagent-kubernetes-self-hosted/" | relative_url }})*

<p class="status"><span class="pill">AGENTS series · post 1 of 7</span> <span>kagent 1.0.0 · measured on 5 December 2026</span></p>

<p class="lead">How much of a lab's operation can you delegate to AI agents before a human is needed? I put <strong>16 agents</strong> in charge of my home lab — updating containers, triaging alerts, sweeping for security findings and turning free-text requests into pull requests — with the model running at home. They get all the way to the PR on their own; <strong>approving and merging is still mine</strong>. This post is the full design of that experiment, with what broke and what it cost.</p>

This is a lab, not production: a single-node cluster, a consumer GPU, no availability guarantee and a tool I have only been experimenting with for a few weeks.

**Who this is for:** after reading, someone who already runs Kubernetes can stand up an agent platform on their own cluster, wire it to a local model, give an agent tools under a restricted permission, and know in advance what it costs in memory and in seconds — and where it will break. It is the first post in the series and it works as the glossary for the rest: `Agent`, `ModelConfig`, `RemoteMCPServer`, harness and schedule appear here with the definition the other posts will use.

<div class="toc-box" markdown="1">
<strong>In this post</strong>

* TOC
{:toc}
</div>

<div class="tiles">
<div class="tile"><div class="tile-value">16</div><div class="tile-label">agents, one Git directory each</div></div>
<div class="tile"><div class="tile-value">0.7 GiB</div><div class="tile-label">namespace memory at rest (snapshot)</div></div>
<div class="tile"><div class="tile-value">10</div><div class="tile-label">MCP servers registered in the cluster</div></div>
<div class="tile foco"><div class="tile-value">26.5–33.6 s</div><div class="tile-label">end-to-end invocation, 3 runs</div></div>
</div>

<div class="key" markdown="1">
**In short**

- The platform itself (controller, UI, tool server and harness) uses **262 Mi and 25 millicores** at rest. The 10 MCP servers add another **450 Mi**, more than the platform.
- An agent invocation that searches the notes index and reads one note took **26.5 s, 29.4 s and 33.6 s** across three runs on a local 35-billion-parameter model. That is 27% spread between fastest and slowest.
- **Schedules are not Kubernetes objects.** They live in kagent's own database, which breaks the "everything in Git" promise and requires a versioned JSON source applied out of band.
- Changing the `ModelConfig` leaves every agent `Ready=False` for about **20 s**, and a `helm upgrade` silently undoes any hand-made `kubectl patch` on that object.
- Negative result: a `RemoteMCPServer` pointing at a **literal IP** never becomes ready. The egress policy requires a DNS name; the fix is a selector-less `Service` with an `EndpointSlice`.
- I do not report cost per task or success rate here: the measured window included a model-server outage, so that number belongs to post 4, with a clean week behind it.
</div>

## What the agents actually handle

The lab has three virtualization nodes, dozens of containers and two Kubernetes clusters. Operating that is repetitive and dull, and it became the training ground for learning kagent. What is live today:

| Job | What the agent does on its own | Where it stops |
|---|---|---|
| Container updates | collects pending work, classifies risk, applies within the window: snapshot, upgrade, verification, and automatic rollback on failure | critical containers are flagged as manual |
| Alert triage | reads the alert and the metrics, comments the likely cause in the tracker and closes what resolved itself | critical alerts are only closed by me |
| Security | weekly sweep of the clusters and hypervisors, opens at most two requests per run, with deduplication | it opens the request; it fixes nothing |
| Free-text requests | turns the request into a spec and, after my "approved", applies the change through a pull request | approval and merge are mine |
| Failure diagnosis | analyses what failed, anonymizes the content and decides whether a retry is worth it (at most twice) | three failures in a row become a human pending item |

<figure class="fig">
<img src="{{ '/assets/img/kagent-kubernetes-self-hosted/execucoes-en.svg' | relative_url }}" alt="Stacked bars of recent runs per automation: alert triage 9 completed of 50, update executor 20 of 50, request triage 23 of 50, request executor 25 of 50, failure triage 25 of 38, update audit 15 of 24, tracker triage 1 of 2, daily summary 1 of 2, security sweep 2 of 2. Blue completed, orange failed, grey timed out." loading="lazy">
<figcaption>Recent runs per automation. What to look at: the orange slice is large because the window includes almost 4 h with the model server switched off — which is why this post quotes no success rate as a design number.</figcaption>
</figure>

<figure class="fig anim" tabindex="0">
<div class="anim-palco">
{% include diagramas/kagent-estados-en.svg %}
</div>
<ol class="anim-passos">
<li>The triage agent writes the specification.</li>
<li>Only I approve.</li>
<li>The executor opens the PR.</li>
<li>Only I merge.</li>
<li>The agent verifies it in the cluster.</li>
<li>PR closed without merge, or info missing: the request goes back to the queue.</li>
</ol>
<figcaption>The path of a request and who moves each step. What to look at: the two red arrows are the only ones an agent cannot trigger.</figcaption>
</figure>

Two numbers give the scale of that operation: a failed upgrade was reverted by automatic rollback in **82 s**, and item promotion respects a cap of **8 per day**, with at most 2 in flight and 1 per host.

The technical question of this post is then: what does that operation look like when each agent is a **Kubernetes object** declared in Git and served by a model running in the lab itself? And what does it cost in memory, CPU and latency?

The short answer: the resource cost is low and predictable — under 1 GiB for the platform and every tool server. The real cost is latency (tens of seconds per invocation), the dependency on a GPU that is not always on, and the fact that part of the state escapes the declarative model.

## Environment

| Item | Value |
|---|---|
| Cluster | single-node k0s, in a VM on Proxmox VE |
| Node | 8 GiB used of 11.6 GiB (69%); 1.7 vCPU in use (28%) at measurement time |
| Agent platform | kagent 1.0.0 (controller 1.0.0, UI 1.0.0, tool server 0.3.0) |
| Harness | `kagent-default`, image v1.0.0, gVisor sandbox |
| Install | Helm via ArgoCD; CRDs in a separate release (`kagent-crds` 1.0.0) |
| CRD API | `api.kagent.dev/v1alpha3` |
| Default model | 35B-A3B (mixture of experts), quantized, served by llama.cpp on a 24 GB consumer GPU, exposed through an OpenAI-compatible API |
| MCP servers | 10 registered: 1 upstream Python one, 4 of my own in Python from a ConfigMap, 1 in Go, plus index-reading instances |
| Database | in-cluster Postgres (kagent session and schedule state) |
| State at measurement | warm cluster, normal periodic-agent load, snapshot between 19:30 and 20:00 local time on 2026-12-05 |

Every resource figure is a single reading from the cluster metrics aggregator, not an average. That is in the limits.

<figure class="fig anim" tabindex="0">
<div class="anim-palco">
{% include diagramas/kagent-ambiente-en.svg %}
</div>
<ol class="anim-passos">
<li>The platform keeps sessions and schedules in Postgres.</li>
<li>Each agent runs in a sandbox, the harness.</li>
<li>The model lives outside the cluster, behind an OpenAI API.</li>
<li>Tools are MCP servers that query internal services.</li>
</ol>
<figcaption>Where each piece runs. What to look at: the model is <strong>not</strong> in the cluster — it is an external OpenAI-compatible service, and the agent cluster only holds control, tools and state.</figcaption>
</figure>

## The eight objects

kagent installs eight resource types. Knowing which one references which is 80% of operating it.

| Object | Answers | How many here |
|---|---|---|
| `Agent` | what to do, with which prompt and which tools | 16 |
| `AgentTemplate` | reusable configuration base | 1 |
| `Harness` | which runtime the agent executes in (sandbox, image) | 1 |
| `ModelConfig` | which model serves it, with which timeout | 4 |
| `ModelProviderConfig` | how to talk to the provider (endpoint, credential) | 1 |
| `RemoteMCPServer` | where the tools come from | 10 |
| `EgressPolicy` | where the agent may open connections | per agent |
| `SandboxTemplate` | runtime isolation | 1 |

How to read the table: the volume lives in `Agent` and `RemoteMCPServer`. Everything else is infrastructure you write once. The four `ModelConfig` objects are roles, not four different models: default model, planner, route to the public model, and one for testing the planner.

<pre class="mermaid">
flowchart LR
  A["Agent (16)"] --> H["Harness"]
  A --> MC["ModelConfig (4)"]
  A --> MCP["RemoteMCPServer (10)"]
  A --> EP["EgressPolicy"]
  H --> ST["SandboxTemplate"]
  MC --> MPC["ModelProviderConfig"]
  MPC --> R["Model router (external)"]
  MCP --> S["Internal or external service"]
  EP -. allows .-> S
  classDef foco fill:#FDF0E7,stroke:#DD8452,color:#0F1B2D
  class EP foco
</pre>
<ol class="anim-passos">
<li data-nos="A H ST">Each Agent points to a Harness, which defines the sandbox.</li>
<li data-nos="MC MPC R">The ModelConfig leads to the model router, outside the cluster.</li>
<li data-nos="MCP S">RemoteMCPServers give access to tools.</li>
<li data-nos="EP">The EgressPolicy authorizes egress.</li>
</ol>

The highlighted object is the `EgressPolicy`: it does not make the agent work, it authorizes the agent to reach out — and it is where configuration breaks most often, as the next section shows.

### An agent in YAML

An agent is a Git directory with one manifest. Sanitized, the minimum viable one is this:

```yaml
apiVersion: api.kagent.dev/v1alpha3
kind: Agent
metadata:
  name: runbook-lookup
  namespace: <NAMESPACE>
spec:
  harnessRef:
    name: kagent-default
  modelConfig: default-model-config
  systemPrompt: |
    You answer operations questions by querying the notes index.
    Only cite note paths returned by the tools.
  tools:
    - type: McpServer
      mcpServer:
        name: notes-rag
        toolNames:
          - search_notes
          - read_note
```

Three decisions matter in that file. First, `modelConfig`: it decides whether the agent talks to the local GPU or to the public API (the subject of post 2). Second, `toolNames`: the list is **restrictive**, and an agent that never needs to write does not get a write tool. Third, the prompt sentence about citing only tool-returned paths — without it the model invents note paths that do not exist, a behaviour I have seen consistently.

The 16 agents live in sibling directories with a `_template` as the starting point. That makes `git log` the behaviour-change history of the platform, and it is the main practical win of the declarative model.

### Tools: what MCP means here

MCP (Model Context Protocol) is how the agent discovers and calls tools. In kagent each server is a `RemoteMCPServer` on streamable HTTP, authenticated with a header read from a Secret.

The lab's ten servers come from three origins:

| Origin | Examples | Note |
|---|---|---|
| Upstream project being consumed | task-tracker integration | more memory than the rest (145 Mi) |
| My own, Python from a ConfigMap | tasks, updates, secret redaction | read the script only at startup: needs a restart after changes |
| Off-the-shelf, in Go | observability | 78 Mi, cheapest per function delivered |

The detail that cost me the most time: MCP servers **outside** the cluster cannot be referenced by IP. The egress policy requires a DNS name, and a `RemoteMCPServer` with a literal IP leaves the agent at `Compatible=False` with an invalid-egress-origin message. The fix is a selector-less `Service` plus an `EndpointSlice` pointing at the address, with the in-cluster service name in the URL. I reproduced this on 2026-12-05.

### Schedules: where the declarative model ends

Of the 13 schedules, 10 are active and 3 paused. They fire the periodic agents: request triage, execution, auditing, alert triage, and a weekly security sweep.

And here is the honest limit of the GitOps promise: **a schedule is not a Kubernetes resource**. It is a row in kagent's Postgres. Practical consequences:

- the source of truth I keep is a versioned JSON, applied through a gRPC call; the cluster does not reconcile it on its own;
- restoring the cluster from Git does not restore the schedules without that step;
- five Kubernetes CronJobs cover what does not belong in an agent (deterministic collection, item promotion), and those are declarative.

I would rather say this than sell a 100% declarative platform that does not exist.

## The full pipeline: from trigger to effect

<figure class="fig wide">
<img src="{{ '/assets/img/kagent-kubernetes-self-hosted/operacao-en.gif' | relative_url }}" alt="Animation of one operation's path: the trigger (schedule, alert or request) activates the agent; the agent calls the model router, which sends the request to the local 35B model on the home GPU or, for large context, to the public model; the agent uses its tools (tracker, read-only cluster access, SSH playbook with snapshot, upgrade and rollback); the change leaves as a pull request; the human approves and merges; GitOps applies it and the agent verifies and closes the item." loading="lazy">
<figcaption>The full path of one operation, step by step. What to look at: the only red node is the human, and nothing reaches the cluster without passing through it. <a href="{{ '/assets/img/kagent-kubernetes-self-hosted/operacao-estatica-en.png' | relative_url }}">Static version</a>.</figcaption>
</figure>

The objects explain the configuration, not the behaviour. In practice the lab has five layers: **what triggers**, **who thinks**, **what it may touch**, **which model answers** and **what changes in the world**. The diagram below is the real design, with roles instead of internal names.

<pre class="mermaid">
flowchart TB
  subgraph G["1 · trigger"]
    S["kagent schedule (10 active)"]
    C["Kubernetes CronJob (5, deterministic)"]
    E["event: monitoring alert"]
    H1["human: comment or approval"]
  end
  subgraph A["2 · agents (16, declared in Git)"]
    TR["triage: request becomes a spec"]
    EX["execution: applies what was approved"]
    AU["audit: approve, wait or manual"]
    DG["diagnosis: analyses what failed"]
  end
  subgraph F["3 · tools (10 MCP servers)"]
    MT["tracker: read item, comment, change state"]
    MG["git: open a PR on its own branch"]
    MO["observability: metrics and alerts"]
    MR["notes index: semantic search"]
    MK["cluster: read resources"]
    MS["SSH playbook with a fixed command"]
  end
  subgraph M["4 · decision (models)"]
    RO["semantic router (priority rules)"]
    L1["local executor 35B-A3B"]
    L2["local planner"]
    PU["public model (API)"]
  end
  subgraph O["5 · effect"]
    PR["pull request on an agent branch"]
    ES["new item state"]
    EV["comment with evidence"]
    GA["GitOps applies to the cluster"]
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
  PR --> H2["human: reviews and merges"]
  H2 --> GA
  ES --> H1
  classDef foco fill:#FDF0E7,stroke:#DD8452,color:#0F1B2D
  class H1,H2 foco
</pre>
<ol class="anim-passos">
<li data-nos="S C E H1">Trigger: schedule, CronJob, alert or a human.</li>
<li data-nos="TR EX AU DG">Agents declared in Git handle triage, execution, audit and diagnosis.</li>
<li data-nos="MT MG MO MR MK MS">Tools are MCP servers.</li>
<li data-nos="RO L1 L2 PU">The router picks the model by priority rules.</li>
<li data-nos="PR ES EV">The effect is a pull request, a new state or a comment with evidence.</li>
<li data-nos="H2 GA">A human merges, and only then does GitOps apply it to the cluster.</li>
</ol>

Two orange nodes in the diagram: those are the **two human gates**. No agent approves a request and no agent merges. All an execution agent can do on its own is open a pull request on its own branch, under allowed paths; the cluster only changes after a person accepts it.

### How an agent is triggered

| Trigger | Who fires it | Example here | Frequency |
|---|---|---|---|
| kagent schedule | kagent itself, from its database | request triage, execution, audit | every 5 minutes up to weekly |
| Kubernetes CronJob | the cluster | collecting pending updates, promoting items by policy | daily and every 5 minutes |
| Event | the monitoring alert receiver, which creates an item | disk alert or a service going down | when it happens |
| Human | a reply in the tracker | a new request, an approval, an answer to the agent's question | on demand |

The important reading: **an agent is not a process sitting there waiting**. There is no pod per agent. A trigger creates a session, the session runs in an ephemeral sandbox and dies. That is why 16 agents cost 0 MiB at rest and the fixed cost lives in the tool servers.

The split between agent schedules and CronJobs is also a design decision, not an accident: anything that is a **fixed rule** (maintenance window, items-per-day cap, deduplication) went into deterministic code, in a CronJob. Anything that needs **interpretation** (reading a free-text request, writing a spec, diagnosing a failure) went into an agent. That boundary is the subject of post 6.

### What happens inside one run

<pre class="mermaid">
sequenceDiagram
  participant S as trigger
  participant K as controller
  participant H as harness (sandbox)
  participant M as model
  participant T as MCP server
  S->>K: fires the run
  K->>H: creates the session (prompt + allowed tool list)
  H->>M: messages + tool schemas
  M-->>H: "call search_notes(...)"
  H->>T: HTTP with the instance token
  T-->>H: compact result
  H->>M: tool result
  M-->>H: final answer
  H-->>K: transcript, state and cost
</pre>
<ol class="anim-passos">
<li data-msgs="1">The trigger starts the run.</li>
<li data-msgs="2">The controller creates the session in the harness.</li>
<li data-msgs="3 4">The model gets the tools and asks for a call.</li>
<li data-msgs="5 6">The harness calls the MCP server.</li>
<li data-msgs="7 8">The result goes back to the model, which answers.</li>
<li data-msgs="9">Transcript, state and cost go back to the controller.</li>
</ol>

That is three to four round trips to the model per run, and that is where the measured 26.5 to 33.6 s go. Two practical consequences that only show up once you build it:

- **A tool must return little.** A tool that lists the whole tracker blows past the inference slot's context. I replaced generic calls with compact tools that return only the next item and the fields needed.
- **The tool list rides along on every call.** Exposing 30 tools to an agent costs tokens on each round trip. Filtering with `toolNames` is both a permission control and a cost control.

### The executor: the model picks the action, code runs it

<figure class="fig anim" tabindex="0">
<div class="anim-palco">
{% include diagramas/kagent-executor-en.svg %}
</div>
<ol class="anim-passos">
<li>First, it checks for at least 500 MB free.</li>
<li>Takes a snapshot.</li>
<li>Runs the upgrade.</li>
<li>Verifies and, if it passes, finishes.</li>
<li>In the real test the upgrade failed after 21 s and rollback took 82 s.</li>
<li>The item returns to the queue, with no retry loop.</li>
</ol>
<figcaption>The update executor is a fixed playbook. What to look at: the orange branch — in the real run the upgrade failed in 21 s and the automatic rollback restored the container in 82 s.</figcaption>
</figure>

The agent does not write the command that runs on the machine: it picks an action from a closed list (snapshot, upgrade, verify, roll back), and a fixed command on the other side refuses protected targets. That separation exists because model-generated command text failed in ways no linter catches: flags that do not exist, truncated commands, a verification step that re-runs a destructive action. Post 6 goes into it.

### The decision layer: three roles, not one model

Not every request goes to the same place. The `ModelConfig` objects point at a semantic router, which picks the destination by priority rules before the call ever reaches a GPU.

| Role | Served by | For what | Known limit |
|---|---|---|---|
| Executor | local 35B-A3B model on the 24 GB GPU | the agents' normal work | per-slot context; large prompts overflow |
| Planner | smaller local model on another GPU | classify and plan before acting | 1 slot and about 14 tokens/s: queues easily |
| Public route | a commercial model's API | very large context and hard requests | quota and an external dependency |

The priority rule comes before the model: a request matching a secret pattern never leaves for the public API; context above a threshold goes to the large-context route; the default is local. This is the most interesting part of running AI at home, and it is the whole of post 2 — here it only gets its position in the pipeline.

What I learned building this layer: **the agent platform is the easy part**. The work is at the edges — context per slot, timeouts that match the model's real speed, and what to do when the GPU is switched off.

## How to reproduce

**Prerequisites:** a single-node Kubernetes cluster with roughly 4 GiB free, Helm, an OpenAI-compatible endpoint (local llama.cpp is fine) and about 40 minutes.

1. **Install the CRDs, then the application**, as separate releases.

   ```bash
   helm install kagent-crds <REPO>/kagent-crds --version 1.0.0 -n <NAMESPACE> --create-namespace
   helm install kagent <REPO>/kagent --version <VERSION> -n <NAMESPACE> -f values.yaml
   ```

   Success criterion: `kubectl get crd | grep kagent.dev` lists eight resources.

2. **Point the `ModelConfig` at your endpoint.** Do it in `values.yaml`, not with `kubectl patch`: the next `helm upgrade` undoes the patch.

   ```yaml
   modelConfig:
     provider: openAI
     openAI:
       baseUrl: http://<MODEL_HOST>:<PORT>/v1
       model: <MODEL_NAME>
       timeout: 600s
   ```

   Success criterion: `kubectl get modelconfig` shows the object with no error event.

3. **Register an MCP server.** If it lives outside the cluster, create a selector-less `Service` and an `EndpointSlice` and use the internal URL `http://<service>.<namespace>.svc.cluster.local:<port>/mcp`.

   Success criterion: `kubectl get remotemcpserver` shows `Accepted=True`.

4. **Apply the agent** from the YAML above.

   Success criterion: all five conditions `True`. This command is the standard diagnostic:

   ```bash
   kubectl get agent <NAME> -o jsonpath='{range .status.conditions[*]}{.type}={.status} {end}'
   # Accepted=True EgressPoliciesApplied=True ResolvedRefs=True Compatible=True Ready=True
   ```

5. **One-line smoke test**, through the CLI:

   ```bash
   kagent agent invoke --session "$(kagent agent session create --agent <NAME> -o id)" --task "list your tools"
   ```

   It should return the tool list filtered by `toolNames`. The CLI default timeout is 5 minutes; with a local model and a large prompt, use `--timeout 15m`.

6. **Measure**, as I did here: `kubectl top pod` for resources, and three timed invocations of the same task.

**Variations that change the result:** the size of the system prompt and the number of exposed tools change latency directly, because they ride along on every model call; the inference server's slot count divides the available context; and swapping the gVisor sandbox for the default runtime cuts harness startup cost at the price of isolation.

## Results

### Resource cost: the tool servers cost more than the platform

| Component | CPU | Memory | Requests (CPU/mem) | Limits (CPU/mem) |
|---|---|---|---|---|
| Controller | 21m | 119 Mi | 100m / 128 Mi | 2 / 512 Mi |
| UI | 0m | 2 Mi | 100m / 256 Mi | 1 / 1 Gi |
| Tool server | 1m | 78 Mi | 100m / 128 Mi | 1 / 512 Mi |
| Harness (sandbox) | 3m | 63 Mi | none | none |
| Upstream MCP (Python) | 5m | 145 Mi | none | mem 512 Mi |
| My own MCPs (Python, 3) | 5m each | 55 / 69 / 49 Mi | 20m / 96 Mi | mem 256 Mi |
| MCP in Go | 1m | 78 Mi | 20m / 64 Mi | mem 256 Mi |
| Index MCP (previous one) | 5m | 57 Mi | 20m / 128 Mi | mem 384 Mi |

<figure class="fig">
<img src="{{ '/assets/img/kagent-kubernetes-self-hosted/memoria-en.svg' | relative_url }}" alt="Horizontal bar chart of memory in use per component, in MiB: upstream MCP 145, controller 119, tool server 78, Go MCP 78, updates MCP 69, harness 63, index MCP 57, tasks MCP 55, redaction MCP 49, UI 2. Platform bars in blue and MCP server bars in orange." loading="lazy">
<figcaption>Memory in use per component, snapshot. What to look at: the longest bar is not the controller — it is a Python tool server, at 145 MiB.</figcaption>
</figure>

Three readings:

- **The platform is cheap:** controller, UI, tool server and harness add up to 262 Mi and 25 millicores. The whole namespace at rest sits around 0.7 GiB and 50 millicores.
- **Cost grows with tools, not with agents.** An agent is configuration; there is no per-agent process at rest. An MCP server, on the other hand, is a permanent pod. Ten of them add up to 450 Mi — more than the platform.
- **Language matters at this scale.** The Go server uses 78 Mi; the Python ones range from 49 to 145 Mi for simpler jobs. On an 11.6 GiB node, that decides how many tools fit.

A real agent only spends while running: the CronJobs' ephemeral pods came in at about 31 Mi each.

### Latency: about 30 s per invocation, and the model is the bottleneck

I timed the same task three times: an agent performing a semantic search on the notes index, reading one note and answering. Local 35B-A3B model, 2,000 to 6,000-token prompts per call.

| Run | End-to-end time |
|---|---|
| 1 | 26.5 s |
| 2 | 29.4 s |
| 3 | 33.6 s |

<figure class="fig">
<img src="{{ '/assets/img/kagent-kubernetes-self-hosted/latencia-en.svg' | relative_url }}" alt="Dot plot of the three runs at 26.5, 29.4 and 33.6 seconds, with the median marked at 29.4 and the sample range shaded, annotated to note that three runs do not describe a distribution." loading="lazy">
<figcaption>Three runs of the same task. What to look at: the 7.1 s range between fastest and slowest, with a sample of three — this is spread, not a single value.</figcaption>
</figure>

The reading:

- **The time belongs to the model, not the platform.** There are three to four sequential model calls (decide, call tool, read result, answer), each with a few thousand prompt tokens. kagent's own overhead shows up in harness startup, in the milliseconds-to-a-few-seconds range.
- **The 27% spread is expected** on an inference server shared with interactive use. I did not isolate the GPU for this measurement.
- **This defines the kind of work that fits.** At roughly 30 s per invocation, periodic agents every 5 or 10 minutes are comfortable; agents inside an interactive loop are not.

For anyone auditing the measurement, Gregg's seven questions applied to it:

| Question | Answer |
|---|---|
| What is the limiter? | the inference server: tokens generated per call, in sequence |
| Was it tuned? | yes, warm server and the lab's production configuration |
| Did it exceed physical limits? | no; the model fits in VRAM, prompts well under the context window |
| Were there errors? | none in these three runs |
| Does it reproduce? | three runs, 26.5 to 33.6 s; not enough for a distribution |
| Does it matter? | yes, it is the real task of one of the agents in use |
| Did it really happen? | confirmed by the session log and the model server's counters |

### Diagnostics: the five conditions

In practice, 90% of problems surface as one of these conditions being `False`:

| Condition | When it fails | What to check |
|---|---|---|
| `Accepted` | invalid manifest | object schema |
| `ResolvedRefs` | missing reference | `ModelConfig`, harness or MCP name |
| `EgressPoliciesApplied` | destination not allowed | the agent's egress policy |
| `Compatible` | invalid egress origin | **literal IP in the MCP URL** |
| `Ready` | reconciliation in progress | wait; ~20 s after a `ModelConfig` change |

## What went wrong

| Symptom | Cause | Fix |
|---|---|---|
| Agent `Compatible=False` after registering an external MCP | `RemoteMCPServer` URL with a literal IP; the egress policy requires a DNS name | selector-less `Service` + `EndpointSlice`, internal service URL |
| Model timeout change reverted with no warning | `ModelConfig` is Helm-managed; `helm upgrade` undoes `kubectl patch` | persist the value in `values.yaml` |
| My own MCP keeps the old behaviour after editing the script | the pod reads the ConfigMap only at startup | `rollout restart` after regenerating the ConfigMap |
| Agents of one MCP stop without the MCP being down | server swapped without revalidating the agents that use it | check the MCP's `Accepted` **and** each agent's conditions |
| All agents failing in series, in about 30 s each | model server down; with no destination, the call fails fast | outside the platform's scope: it is an external dependency and needs its own alert |

That last row is the most useful finding for anyone building this: the platform does **not** degrade gracefully when the model goes away. It fails fast and retries at the next scheduled time. In my numbers that produced hundreds of destination-less requests in one afternoon, and it is the reason this post publishes no success rate.

### The output you will actually see

Three of these failures share one symptom — "the agent stopped working" — and produce different output. It pays to recognise each one.

**1. External MCP referenced by IP.** The MCP object is accepted, the agent is not:

```text
$ kubectl get remotemcpserver notes-rag -o jsonpath='{.status.conditions[*].type}={..status}'
Accepted=True

$ kubectl get agent runbook-lookup \
    -o jsonpath='{range .status.conditions[*]}{.type}={.status} {end}'
Accepted=True EgressPoliciesApplied=True ResolvedRefs=True Compatible=False Ready=False

$ kubectl get agent runbook-lookup -o jsonpath='{.status.conditions[?(@.type=="Compatible")].message}'
invalid egress origin "203.0.113.10:8080": expected a DNS name
```

The trap is the first line: the MCP server is green. Anyone looking only at it concludes the problem is in the agent.

**2. New ConfigMap, old code.** After regenerating the ConfigMap of an MCP I wrote myself, the pod keeps the previous version, because it reads the script only at startup. The check is to compare what is in the ConfigMap with what is running:

```bash
kubectl get cm notes-rag-src -o jsonpath='{.data.server\.py}' | grep -c "new_tool_name"   # 1
kubectl exec deploy/notes-rag -- grep -c "new_tool_name" /app/server.py                   # 0
kubectl rollout restart deploy/notes-rag
```

**3. Model server switched off.** The agent's conditions stay `True` — this is not a configuration problem — and the run dies after a few seconds:

```text
A2A task TASK_STATE_FAILED
```

This is the most annoying failure to diagnose precisely because Kubernetes says everything is fine. The alert has to live on the model side, not on the cluster side.

## What I gained and what I paid

Trading loose agents for cluster objects is not pure upside. What actually changed, measured or observed in this lab:

| Gain | Price |
|---|---|
| `git log` becomes the history of agent behaviour changes | the edit cycle slows down: commit, reconciliation, `rollout restart` for an MCP |
| Per-tool permission (`toolNames`) and per-agent egress | more objects to keep in sync; most breakage is a reference or an egress rule |
| Small, predictable fixed cost (0.7 GiB in the namespace) | every new tool is a permanent pod: tools already cost more than the platform |
| Isolated execution in an ephemeral sandbox, no per-agent process | tens of seconds of latency, which rules out interactive use |
| Local model: data stays home, no per-token billing | the cluster depends on a GPU that is not always on, and fails fast when it is not |

I did not compare this against managed agent services or a hand-written orchestrator: I ran neither in this environment. The honest comparison available is against what I had before — scripts on different machines — and in that comparison the traceability gain paid for the latency cost.

## Limits

- Every CPU and memory number is a **single reading** between 19:30 and 20:00 on 2026-12-05, not an average or a peak. Proper sizing would need time series.
- The latency figure has **three runs** of **one** task on a shared inference server. It is not a distribution and does not cover tasks with more tool calls.
- The 20 s to `Ready` after a `ModelConfig` change was measured on 2026-11-30 and not repeated in this session (I avoided interrupting active agents).
- **I do not publish agent success rate.** The available window includes almost four hours with the model server powered off, which contaminates the count. It belongs to post 4, after a week without interruptions.
- I also do not measure cost per task, nor compare against third-party hosted agents.
- I did not evaluate sandbox isolation: I use gVisor by default and have not tested escape.
- Single version: kagent 1.0.0. Nothing here was validated on another version or on a multi-node cluster.

## Conclusion and next step

A declarative agent platform fits comfortably on a modest node: 0.7 GiB and 50 millicores for 16 agents, 10 tool servers and all the control plane. What costs is the model — about 30 s per invocation — and that is what decides the kind of work worth delegating: periodic tasks, yes; interaction, no.

If you are going to repeat this, take the shortest path first: one agent, one MCP server, one local model. The first near-certain error is egress with a literal IP; the second is forgetting the `rollout restart` after changing a tool.

The next post in the series opens the layer left out here: how the router decides, per request, between the local GPU and the public API, and what that costs in latency and quota.

If you run agents at home, I have a genuine question: has anyone found a way to version the schedules along with everything else, without the out-of-band JSON workaround?

## Material to reproduce

In [`labs/kagent-kubernetes-self-hosted/`](https://github.com/mariomenezes/mariomenezes.github.io/blob/main/labs/kagent-kubernetes-self-hosted/): sanitized Helm values, the minimal `Agent`, an example `RemoteMCPServer` with `Service` and `EndpointSlice`, the raw measurement data and the script that generates the figures.

## References

1. kagent — project documentation, CRDs and Helm install. <https://kagent.dev/> — supports the names and the role of each object (`Agent`, `Harness`, `ModelConfig`, `RemoteMCPServer`).
2. Model Context Protocol — specification, including the streamable HTTP transport. <https://modelcontextprotocol.io/> — supports the description of the transport and of tool discovery.
3. Kubernetes — selector-less `Service` and `EndpointSlice`. <https://kubernetes.io/docs/concepts/services-networking/service/#services-without-selectors> — supports the fix for the out-of-cluster MCP server.
4. gVisor — the sandbox isolation model used by the harness. <https://gvisor.dev/docs/> — supports the statement about the runtime, not about its effectiveness (not tested here).
5. llama.cpp — server with an OpenAI-compatible API. <https://github.com/ggml-org/llama.cpp> — supports how the local model is consumed.
6. Brendan Gregg, "Evaluating the Evaluation: A Benchmarking Checklist" (2018). <https://www.brendangregg.com/blog/2018-06-30/benchmarking-checklist.html> — origin of the seven questions applied to the latency measurement.

---

**Mario Menezes** — infrastructure, Kubernetes and service mesh. Comments, questions or corrections: [LinkedIn](https://www.linkedin.com/in/mario-a-menezes-costa/).
