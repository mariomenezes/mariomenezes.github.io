---
title: "LangGraph instead of agents: I moved the state machine out of the prompt in three homelab automations"
lang: en
permalink: /en/2026/12/10/langgraph-agents-homelab/
description: "Three homelab automations stopped being agents and became LangGraph graphs: code picks the tools, state is durable, and the flow stops for my approval. What improved, what broke, and why it is not event-driven yet."
image: /assets/img/langgraph-agents-homelab/cover-en.png
---

*[Leia em português]({{ "/pt/2026/12/10/langgraph-agents-homelab/" | relative_url }})*

<p class="status"><span class="pill">AGENTS series · post 9 (LangGraph)</span> <span>LangGraph 1.3 · kagent 1.0.0 · work done on 10 December 2026</span></p>

<p class="lead">My homelab runs twenty LLM agents, and each one keeps its own state machine inside the prompt, written out as numbered steps. I rewrote three of them as LangGraph graphs, and along the way they stopped being agents: code picks the tools now, and the model only writes text. The biggest win was that the order of the steps stopped depending on the model's goodwill.</p>

<div class="key" markdown="1">
**In short**

- It used to work like this: a schedule wakes the agent, and a six-step prompt tells it what to do. When the run ends, nothing is left behind.
- In the graphs, the code calls the tools. The daily summary now queries ten sources at once, and one source failing does not take the others down.
- Triage gained a critic node: a second model call reviews the spec before publishing. On its debut it rejected its own text with "this is not a spec, it is a list of questions".
- State now lives in Postgres. I deleted the pod mid-run; the new pod picked up where the old one stopped, with the pending question still there.
- On day one, the capacity automation opened an issue claiming a container would fill up in seven days. My fault: the metric drops to zero when the host is off, and the derivative read that as growth.
- **It is not event-driven yet.** All three flows run on a schedule. What changed is the prerequisite, not the trigger.
</div>

<div class="tiles">
<div class="tile"><div class="tile-value">3 of 20</div><div class="tile-label">automations rewritten as graphs; the other 17 are still agents</div></div>
<div class="tile"><div class="tile-value">10/10</div><div class="tile-label">sources collected in parallel in the daily summary</div></div>
<div class="tile foco"><div class="tile-value">1</div><div class="tile-label">false issue opened by my own math bug, on day one</div></div>
<div class="tile neutro"><div class="tile-value">0</div><div class="tile-label">errors restoring both databases from backup</div></div>
</div>

* TOC
{:toc}

## The problem was not the model, it was where the decision lived

The lab runs Proxmox, two small Kubernetes clusters and kagent, which fires LLM sessions on a schedule. The agents talk to Plane, an open-source task-management tool that doubles as queue and human interface, and to a set of MCP servers exposing tools: query metrics, read the repository, open a pull request, check containers.

It worked. The discomfort was structural: **any workflow with more than two steps became a paragraph of instructions**. The request-triage agent, for instance, had a prompt with six numbered steps, including a "step zero" that closed the previous run's cycle. If the model skipped step zero, nothing happened — no error, no red log. Just a request stuck forever.

Three practical consequences:

1. **No resume.** A session interrupted midway left the item stuck. Another process noticed an hour later and pushed it to a waiting state.
2. **State rebuilt every time.** Since only Plane held the situation, each run re-read comments to figure out where it was. That burns context — and the local model has a low ceiling.
3. **No review.** Whatever the model wrote went straight to the item. There was no second opinion before publishing.

<figure class="anim" tabindex="0">
<div class="anim-palco">
{% include diagramas/antes-depois-en.svg %}
</div>
<ol class="anim-passos">
<li>Before: the schedule wakes the agent, and a six-step prompt says what to do.</li>
<li>The only state lives in Plane. If the model skips a step, the request stalls without an error.</li>
<li>After: each step is a node, and code calls the tools.</li>
<li>The model writes and a second node critiques. If it rejects, it loops back at most twice.</li>
<li>Missing information: the flow pauses and checkpoints to Postgres.</li>
<li>Approved: the result is published to Plane, now only the human interface.</li>
</ol>
<figcaption>Figure 1. What moved: the state machine left the prompt and went into code.</figcaption>
</figure>

## The inversion: the LLM stopped choosing tools

This is the change that explains almost everything else.

In the agent model, the LLM gets a list of tools and decides which to call, in what order, with which arguments. It is flexible, and it is exactly where things go wrong with a local model: it picks the wrong tool, inverts the order, or asks for too much data and blows the context.

In the graphs, **the code calls the tools**. The collect node of the daily summary fires ten queries in parallel — eight metrics, one 24-hour log search and the list of open alert items — with each source failing in isolation. Whatever fails goes into a `failures` list that the final text reports as "no data". The LLM runs once, at the end, receiving compact JSON and a fixed output format.

Compared with the text the agent used to produce for the same report: the agent listed several gaps ("could not get a comparison", "service unavailable"). The graph wrote "No data: none" — because it had in fact collected everything. The difference is not eloquence, it is coverage.

The same principle, taken further, shows up in the capacity flow: it computes current usage, daily growth rate and days-to-threshold **in Python**, handing finished numbers to the model so it only builds the table. Asking an LLM to project is the cheapest way to get a wrong number that looks confident.

## The critic node: a second opinion before publishing

The triage flow ended up like this:

<figure class="anim" tabindex="0">
<div class="anim-palco">
{% include diagramas/triagem-en.svg %}
</div>
<ol class="anim-passos">
<li>The flow fetches a request and collects context in parallel.</li>
<li>A draft node asks the model for the text.</li>
<li>A second call, with another prompt, critiques what was written.</li>
<li>Verdict “redo”: back one node, at most twice.</li>
<li>Verdict “ok”: the spec is published.</li>
<li>Verdict “missing info”: the flow asks instead of making it up.</li>
</ol>
<figcaption>Figure 2. Triage: fetch → context → draft spec → critique → publish, redo or ask.</figcaption>
</figure>

The `critique` node is a second model call, with a different prompt, that receives the request, the available context and the freshly written spec. It returns JSON: `ok`, `redo` or `missing_info`, plus the list of problems. On `redo`, the conditional edge loops back to `draft spec` — with a counter in the state, capped at two rounds. The cap is a line of code, not a hopeful sentence in a prompt.

On the first real run, the critic vetoed the flow's own spec:

> "This is not a spec: it is a list of questions. There is no defined deliverable (files, repo path, rule name, severity), and no acceptance criteria — an executor would have to guess everything."

That kind of review simply did not exist before.

## The `interrupt`: a pause that outlives the pod

When information is missing that only a human can supply, the flow neither fails nor invents: it **stops**. LangGraph's `interrupt()` writes the checkpoint and returns the question. The answer arrives later and execution continues from the same point, with all the context already gathered.

I tested it in the crudest way possible: started a run up to the pause, **deleted the pod**, waited for the new one and queried the state. The pending question was there, and the answer drove the run to completion down the correct branch.

For the scheduled flow I turned the `interrupt` off, deliberately: the questions stay in Plane and the item comes back naturally on the next round once the human replies. Leaving suspended threads behind on every scheduled run would trade one problem for another.

## The platform that had to exist first

None of this runs without somewhere to keep state. The order was: dynamic storage, image registry, Postgres with CloudNativePG, object store (self-hosted S3), backup — and only then the first graph.

<figure class="anim" tabindex="0">
<div class="anim-palco">
{% include diagramas/arquitetura-en.svg %}
</div>
<ol class="anim-passos">
<li>CronJobs call the service over HTTP. The webhook is still a next step.</li>
<li>The graphs call the MCP servers that already existed.</li>
<li>The local model is only used to write.</li>
<li>kagent is still there, now as an MCP client of the flows.</li>
<li>State goes to Postgres managed by CloudNativePG.</li>
<li>Database backups go to the S3 object store.</li>
<li>Images come from the local registry, and each graph node emits a span.</li>
</ol>
<figcaption>Figure 3. Architecture. New pieces at the bottom; existing ones on the right.</figcaption>
</figure>

Three decisions worth explaining:

**No "BYO" agent.** kagent does offer a bring-your-own-image mode, but the image must implement an internal, undocumented contract and run under its runtime. That would tie the service to a component that will not exist in other environments. Instead, I **exposed the flows as an MCP server**: any agent can trigger a graph, and the service keeps running on its own if kagent disappears.

**Build inside the cluster.** The image is built by a Job in the cluster itself and pushed to a local OCI registry (Zot). Besides avoiding insecure configuration on my laptop, it is the same path a CI pipeline would take.

**Configuration only per environment.** No registry, database or MCP address appears in the code. The Helm chart refuses to render without an explicit image tag — `latest` is forbidden by construction, not by discipline.

## What went wrong

This is the most useful section of the piece.

| Symptom | Cause | Fix |
|---|---|---|
| False issue: "container fills up in 6.7 days", when usage had been flat for six days | The exporter publishes **zero** when the host is off; the derivative read the climb from zero to the real value as growth | Rate computed over a subquery that drops samples ≤ 0, with a minimum of 24 samples in the window |
| The critic accused a fact the human had just supplied of being "invented data" | The critic's prompt never received the human answer | The answer goes into the prompt, explicitly marked as fact |
| The graph reported "no requests" with a full queue | The tool returns the object at the JSON root, not wrapped; I was reading the wrong key | Added an introspection endpoint to inspect MCPs instead of guessing payload shapes |
| An MCP server answered only "server error" | A missing authorization header; the message never said so | Per-server token support through environment variables |
| Image built "live" without the new code | The build-context file is GitOps-managed with self-heal: my local change was reverted within seconds | Fixed sequence: generate, commit, sync, only then build |
| Registry refused the push with "manifest invalid" | The chosen registry only accepts OCI media types; the builder pushed the older format | One flag on the build command |
| No private registry worked on the cluster at all | A container-runtime setting used the key in *camelCase*; the runtime ignored it **silently** | Correct key in *snake_case* |

The first row is the instructive one. The flow "worked": it collected, computed, wrote convincing prose and opened an issue in the right place. The conclusion was simply false. **Projecting over a series with gaps is the easiest way for a well-behaved automation to produce garbage that looks rigorous.** Every target now carries its sample count in the state, so the number can be audited.

## Backup: I tested the restore, not just the backup

With real state accumulating, a backup without a tested restore is a belief, not a guarantee. I tested both paths:

- **Checkpoint database:** created a fresh cluster from the object store, without touching the original. It came up healthy in about two minutes, with the same run identifiers I knew — minus the runs that happened after the backup, as expected.
- **kagent database:** restored the latest dump into a throwaway database. Zero errors, and the tables that matter (agent definitions and schedules) with identical counts.

Two mistakes of mine along the way: I counted tables only in the default schema and saw **zero** — they live in two other schemas; and I guessed plural table names when they were singular. Both guesses produced "failures" that looked like a backup problem and were not.

## So, is it event-driven?

**No, and it matters not to oversell that.** All three flows are still clock-driven: one in the morning, one weekly, one hourly during business hours. The trigger is a Job making an HTTP request to the service.

What changed is the **prerequisite**. Clock-driven automation is the only option when a run has nowhere to keep state: if you cannot resume, you cannot react to an event midway — you can only start over. With durable state keyed by work item, the trigger becomes a detail: an alert webhook, a pull-request merge or a reply in Plane can drive the same graph, including resuming a paused run.

The distance between "runs at 07:30" and "runs when the alert fires" becomes a line of configuration rather than a redesign. But today it is still a clock.

## Limits

- This is a **home lab**, not production. One node per cluster, a local LLM, low load.
- This is not a benchmark: there is no controlled quality comparison between agent and graph. What exists are side-by-side runs of the same flow, read by me.
- The real metrics history window was 6.3 days when I wrote this. Every capacity projection came out marked as low confidence — correctly.
- I rewrote 3 of the 20 automations. Ad-hoc ones and deterministic automations (no LLM) stay as they are, on purpose: a graph adds nothing to an idempotent one-step script.
- One day of work says nothing about maintenance. I will revisit this after weeks of operation.

## References

1. LangGraph — persistence and human-in-the-loop documentation. <https://docs.langchain.com/oss/python/langgraph/interrupts> — supports the use of `interrupt()`/resume with a checkpointer and a run identifier.
2. LangGraph — add memory / Postgres checkpointer. <https://docs.langchain.com/oss/python/langgraph/add-memory> — supports choosing Postgres for checkpoint storage and separating schema migration.
3. LangChain v1.4 changelog — built-in MCP support replacing the adapters package. <https://docs.langchain.com/oss/python/releases/changelog> — supports how the existing MCPs were reused.
4. CloudNativePG — backup and recovery documentation. <https://cloudnative-pg.io/documentation/> — supports recovery into a fresh cluster and the deprecation notice for the native object-store integration.
5. Model Context Protocol — specification. <https://modelcontextprotocol.io/> — supports exposing the flows as an MCP server instead of adopting a proprietary contract.

---

**Mario Menezes** — infrastructure, Kubernetes and service mesh. Comments, questions or corrections: [LinkedIn](https://www.linkedin.com/in/mario-a-menezes-costa/).
