---
title: "RAG over my notes: the reranker put the right note first more often, and following links did not help"
lang: en
permalink: /en/2026/12/31/rag-qual-busca-recupera-melhor/
description: "Five ways to search 78 homelab notes, measured with 73 questions: BM25, vector, hybrid, hybrid with a reranker, and with wikilinks. What each step added, with intervals, and what the data cannot support."
resumo: "BM25, vector, hybrid, reranker and links, measured with 73 questions over 78 notes. The reranker improved the top of the list; links only doubled latency."
image: /assets/img/rag-comparativo/capa-post1-en.png
---

*[Leia em português]({{ "/pt/2026/12/31/rag-qual-busca-recupera-melhor/" | relative_url }})*

<p class="status"><span class="pill">Lab</span> <span>Part 1 of 2 · measured on December 30, 2026 · preliminary numbers, see <a href="#limits">limits</a></span></p>

<p class="lead">If you are building RAG over your own notes, which search should you use? I measured five, with the same 73 questions. Hybrid search with a reranker put a right note first for 66% of the questions, against 41% for keyword search. Following the links between notes brought no gain.</p>

<div class="key" markdown="1">
**In short**

- **The reranker improved the top of the list:** 14 points more right-note-first than hybrid search without it (interval 1 to 26).
- **Across the 10 notes delivered, its gain over hybrid was not demonstrated:** 4 points, with an interval that includes zero.
- **Combining words and meaning did not demonstrably beat meaning alone** in this sample.
- **Delivering one chunk per note**, instead of the 10 best chunks, added 7 points of recall to the chosen method, at no cost.
- **Following wikilinks** did not change the result and more than doubled latency.
</div>

<div class="tiles">
<div class="tile foco"><div class="tile-value">66%</div><div class="tile-label">of 73 questions with a right note ranked first, using hybrid + reranker</div></div>
<div class="tile"><div class="tile-value">41%</div><div class="tile-label">on the same measure, using keyword search (BM25)</div></div>
<div class="tile neutro"><div class="tile-value">0.68 s</div><div class="tile-label">median search time with the reranker; 0.06 s without it</div></div>
</div>

<div class="toc-box" markdown="1">
**In this post**

* TOC
{:toc}
</div>

## What RAG is, and what I compared

RAG (retrieval-augmented generation) means finding passages in your documents and handing them to the model along with the question [[1]](#ref-1). If the search misses the right note, the model answers without it. So I measured search on its own first, without generating a single answer.

The full study has nine ways of giving a model context. This post covers the five search methods; [part 2]({{ "/en/2026/12/31/rag-modelo-local-ou-sonnet/" | relative_url }}) uses the others and compares local models with Claude Sonnet.

| Code | Name | What the model gets | Where |
|---|---|---|---|
| M0 | No context | only the question | part 2 |
| M1 | Whole notes | every note that fits | part 2 |
| **M2** | **Search by word** | chunks sharing words with the question (BM25) | **here** |
| **M3** | **Search by meaning** | chunks with a similar meaning (vectors) | **here** |
| **M4** | **Hybrid search** | M2 and M3 merged into one list (RRF) | **here** |
| **M5** | **Hybrid + reranker** | M4 reordered by a model that reads question and chunk together | **here** and part 2 |
| **M6** | **M5 + links** | M5, adding notes wikilinked to the top ones | **here** |
| M7 | Agentic search | nothing; the model itself lists, searches and reads notes | part 2 |
| M8 | Ideal context | exactly the answer-key notes; an upper bound | part 2 |

<figure class="fig anim" tabindex="0">
<div class="anim-palco">
{% include diagramas/rag-busca-fluxo-en.svg %}
</div>
<ol class="anim-passos">
<li>M2 looks for chunks that share words with the question.</li>
<li>M3 looks for chunks with a similar meaning.</li>
<li>M4 merges the two lists into one.</li>
<li>M5 rereads each chunk together with the question and reorders the list.</li>
<li>M6 adds notes linked to the top ones and reorders again.</li>
<li>Each method delivers 10 chunks, one per note.</li>
</ol>
<figcaption>Each method adds a step to the previous one. The question is whether each step earns its cost.</figcaption>
</figure>

## Environment

| Item | Value |
|---|---|
| Notes | 78 Markdown files from one homelab, in Portuguese, 156k tokens, split into 830 chunks |
| Chunking | by section, 1,000 characters with 150 of overlap |
| Questions | 90 in total; 73 have a source note and count here |
| Embeddings | Qwen3-Embedding-0.6B (Q8_0), 1,024 dimensions |
| Reranker | bge-reranker-v2-m3 (Q8_0) |
| Server | llama.cpp `7a7142b`, Vulkan, Radeon RX 7900 XTX 24 GB |
| Search | plain Python, no vector database; BM25 with k1 = 1.5 and b = 0.75 |

Of the 17 questions left out, 15 have no answer in the notes and 2 are general knowledge. There is no right note to find for them.

**Three measures appear below.** *Right note first* (hit@1) is the share of questions whose top note is a right one. *Recall@10* is how many of the right notes show up among the 10 chunks delivered. *MRR* summarizes the position of the first right note: 1 if it is first, 0.5 if second.

## The reranker improved the top of the list

| Method | First place | MRR | Recall@10 | Median latency |
|---|---|---|---|---|
| By word (M2) | 41% (30 to 53) | 0.56 | 74% (65 to 83) | 0.01 s |
| By meaning (M3) | 55% (44 to 66) | 0.68 | 82% (74 to 89) | 0.07 s |
| Hybrid (M4) | 52% (41 to 63) | 0.65 | 85% (78 to 91) | 0.06 s |
| Hybrid + reranker (M5) | 66% (53 to 77) | 0.76 | 89% (83 to 94) | 0.68 s |
| M5 + links (M6) | 66% (53 to 77) | 0.77 | 89% (83 to 94) | 1.60 s |

Parentheses hold the 95% interval. Latency includes the network between my computer and the server.

<figure class="fig">
<img src="{{ "/assets/img/rag-comparativo/fase1-en.svg" | relative_url }}" alt="Right note first: M2 41%, M3 55%, M4 52%, M5 66%, M6 66%. Recall@10: M2 74%, M3 82%, M4 85%, M5 89%, M6 89%. Bars show wide, overlapping 95% intervals.">
<figcaption>The bars are wide because there are 73 questions. Judge the methods by the differences in the next figure, not by overlapping bars here.</figcaption>
</figure>

Every method answered the same questions, so I compare them question by question. When the interval of a difference includes zero, I call it **not demonstrated**.

<figure class="fig">
<img src="{{ "/assets/img/rag-comparativo/pares-en.svg" | relative_url }}" alt="Paired differences in points. First place: hybrid minus meaning -3, reranker minus hybrid +14, reranker minus word +25, links minus reranker 0. Top 10: +3, +4, +15 and 0. Only reranker minus hybrid in first place and reranker minus word exclude zero.">
<figcaption>Filled dots: the interval excludes zero. Hollow dots: difference not demonstrated.</figcaption>
</figure>

**The reranker beat keyword search across the board.** Recall@10 rose 14.8 points (8.2 to 22.4). It found more right notes in 16 questions and fewer in none.

**Over hybrid search, it improved the order.** It gained 13.7 points in first place (1.4 to 26.0). On recall@10, the 4.1 points carry an interval of −0.2 to 9.1, so I cannot claim a gain.

**Hybrid did not separate from search by meaning.** It was 2.7 points lower in first place and 3.3 higher on recall@10, with zero inside both intervals. The original RRF paper reports gains over the individual systems [[2]](#ref-2), and the BEIR benchmark places reranking among the best on average, at a high computational cost [[3]](#ref-3). Here, only the reranker part showed up clearly.

These are several comparisons with no statistical correction. The ones that barely clear zero, such as reranker versus meaning on recall@10 (0.2 to 14.4), need another sample before anyone treats them as a rule.

## One chunk per note was the cheapest gain

With 10 chunks, three or four often come from the same note and crowd out another. Delivering only the best chunk of each note raised recall@10 by 7.8 points for hybrid (3.9 to 12.3) and by 6.8 for the reranker (2.7 to 11.9).

Context size barely changed, and the rule takes two lines of code. There is a trade-off: if an answer spans several chunks of one note, you deliver only one. Recall counts the note, not the exact passage.

## Following links did not help

My notes have wikilinks, and the idea was sound: if a note ranks high, the ones linked to it may matter too. Recall@10 moved by −0.2 points (−4.1 to 3.4), while the median went from 0.68 s to 1.60 s.

That holds for one link hop over 78 notes. I did not test knowledge graphs or larger bases.

## What I would build

1. **Start with search by meaning and one chunk per note.** In this sample it did not separate from hybrid, and it has fewer parts.
2. **Combine words and meaning if your questions contain exact codes and names.** That is a reasonable hypothesis I did not demonstrate.
3. **Add the reranker when order matters**, for instance if you deliver few chunks. It cost about 0.6 s per question.
4. **Leave links for later**, and only after measuring on your own notes.

For the rest of the study I picked hybrid + reranker, one chunk per note, 10 chunks.

## How to reproduce

You need Python 3.12 or newer and two `llama-server` instances: one for embeddings, one for reranking. The scripts are in [`labs/rag-comparativo`](https://github.com/mariomenezes/mariomenezes.github.io/tree/main/labs/rag-comparativo), with a three-note example.

```bash
# embeddings and reranker, each on its own port
llama-server -m Qwen3-Embedding-0.6B-Q8_0.gguf --embeddings \
  -c 4096 -b 2048 -ub 2048 -ngl 99 -np 1 --cache-ram 0 --port 8084
llama-server -m bge-reranker-v2-m3-Q8_0.gguf --reranking \
  -c 2048 -b 2048 -ub 2048 -ngl 99 -np 1 --cache-ram 0 --port 8085

# your notes in corpus/, your questions in questions/avaliacao.jsonl
export RAG_ROOT=$PWD/exemplo EMBED_URL=http://127.0.0.1:8084 RERANK_URL=http://127.0.0.1:8085
python3 scripts/fase1.py avaliacao
```

**Success criterion:** the script ends with one table row per method, also saved to `results/fase1-avaliacao.md`. To rebuild the tables in this post from the published data, run `python3 scripts/tabelas.py`. Script output is in Portuguese.

The hard part is not code. It is writing the questions and marking the right note **before** seeing any result.

## What went wrong

**An embedding batch froze a server in use.** I sent about 40 requests to a server that was already serving other things. `llama-server` caches prompts in RAM with a default ceiling of 8 GiB [[4]](#ref-4), and the process reached 5.2 GB. The machine was left with 2 GB free, another model started rereading the disk nonstop, and embeddings were down for about 20 minutes. For batches, run a separate server with `--cache-ram 0`.

**The secret scan found nothing, and the text still held personal data.** It looked for keys, IPs and e-mails. Reading turned up a name in a camera label, a surname in a URL and device identifiers. A second read, before this post, still found numbers that undid the pseudonyms. A clean scan does not replace reading.

## Limits

**Of this part:**

- **Small corpus**, 78 notes from a single homelab. On large bases the distance between methods may differ.
- **The method was chosen with the same questions used to evaluate it.** M5's number may be optimistic.
- **Questions and answer key were written and reviewed by Claude Sonnet agents**, from the notes. Whoever writes while reading a note tends to reuse its words.
- One embedding model, one reranker and one chunk size.

**Of the full study, which weigh on part 2:**

- Few models, almost all Qwen; the 35B is from another generation and is an MoE (only part of the weights works on each token).
- Answers are graded by the local 35B itself, including its own. **The human check has not been done yet.** A blind second grading by another model (Claude Opus) agreed on 89% of correctness grades and 88% of fabrication grades, over 201 answers.
- Sonnet ran once per question, without whole notes (M1) or agentic search (M7), through opencode with a subscription: the prompt carries fixed lines and temperature cannot be set. Local models ran three times (M1 once).
- For whole notes (M1), the cut at about 115k tokens left out 23 of the 78 notes.
- Sonnet's latency is not comparable with the local one.

## Material

[`labs/rag-comparativo`](https://github.com/mariomenezes/mariomenezes.github.io/tree/main/labs/rag-comparativo) has the scripts, per-question metrics, versions and the figure code.

## References

1. <span id="ref-1"></span>Lewis et al., [Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks](https://arxiv.org/abs/2005.11401), 2020. Defines RAG as a generator model combined with an external memory reached by search.
2. <span id="ref-2"></span>Cormack, Clarke and Büttcher, [Reciprocal Rank Fusion outperforms Condorcet and individual Rank Learning Methods](https://cormack.uwaterloo.ca/cormacksigir09-rrf.pdf), SIGIR 2009. The RRF formula and the reported gain over individual systems.
3. <span id="ref-3"></span>Thakur et al., [BEIR: A Heterogenous Benchmark for Zero-shot Evaluation of Information Retrieval Models](https://arxiv.org/abs/2104.08663), 2021. BM25 as a robust baseline and reranking among the best on average, at a high cost.
4. <span id="ref-4"></span>llama.cpp, [server documentation](https://github.com/ggml-org/llama.cpp/blob/master/tools/server/README.md), read on 2026-12-31. Default of 8,192 MiB for `--cache-ram`.

---

**Mario Menezes** — infrastructure, Kubernetes and service mesh. Comments, questions or corrections: [LinkedIn](https://www.linkedin.com/in/mario-a-menezes-costa/).
