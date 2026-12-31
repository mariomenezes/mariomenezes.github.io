---
title: "A 4B model with search beat Sonnet without context, but no local model replaced Sonnet"
lang: en
permalink: /en/2026/12/31/rag-modelo-local-ou-sonnet/
description: "Qwen at 4B, 9B and 35B against Claude Sonnet on 90 questions about homelab notes: what mattered more, size or context, how often each one makes things up, and where the local model gets close."
resumo: "Local 4B, 9B and 35B against Claude Sonnet, with and without context. For facts, context mattered more than size. The 35B got close on correctness and made up more."
image: /assets/img/rag-comparativo/capa-post2-en.png
---

*[Leia em português]({{ "/pt/2026/12/31/rag-modelo-local-ou-sonnet/" | relative_url }})*

<p class="status"><span class="pill">Lab</span> <span>Part 2 of 2 · measured on December 30 and 31, 2026 · preliminary numbers, see <a href="#limits">limits</a></span></p>

<p class="lead">Can a model running at home replace Claude Sonnet if it can look things up in your notes? By the rule I set before measuring, no. The best local model came within 4 points of Sonnet on correctness, but made something up in 19% of its answers, against 9%.</p>

<div class="callout">
<p><strong>Why the numbers are preliminary.</strong> A local model did the grading, and I have not done my manual check yet. A blind second grading by another model agreed on 89% of the correctness grades and 88% of the fabrication grades. That does not replace a human check.</p>
</div>

<div class="key" markdown="1">
**In short**

- **For facts in the notes, context mattered more than size.** The 4B with search got 69% of single-fact questions right; Sonnet without context got 5%.
- **For reasoning, size mattered more.** The 4B with search scored 32%; Sonnet without context, 57%.
- **No local model met the replacement rule**, in any of the five categories.
- **Given the right notes, the 35B nearly tied with Sonnet:** 97% against 99%. What mostly separates it from the ceiling is search.
- **With search, fabrication also went up**, in all four models.
</div>

<div class="tiles">
<div class="tile"><div class="tile-value">50%</div><div class="tile-label">correctness of the 4B with search, over 90 questions; Sonnet without context got 31%</div></div>
<div class="tile foco"><div class="tile-value">40%</div><div class="tile-label">of the 4B's answers with search contain something made up; Sonnet without context, 0%</div></div>
<div class="tile"><div class="tile-value">77% and 82%</div><div class="tile-label">correctness with the same search: local 35B and Sonnet</div></div>
</div>

<div class="toc-box" markdown="1">
**In this post**

* TOC
{:toc}
</div>

## What I compared

RAG means finding passages in your documents and handing them to the model with the question. In [part 1]({{ "/en/2026/12/31/rag-qual-busca-recupera-melhor/" | relative_url }}) I measured five search methods and picked one. Here, four models answer with different amounts of help.

| Code | Name | What the model gets | Where |
|---|---|---|---|
| **M0** | **No context** | only the question | **here** |
| **M1** | **Whole notes** | every note that fit in ~115k tokens | **here**, local only |
| M2 to M4 | Search by word, by meaning, and hybrid | 10 chunks | part 1 |
| **M5** | **Search** (hybrid + reranker) | 10 chunks, one per note | **here** |
| M6 | M5 + links | 10 chunks, including linked notes | part 1 |
| **M7** | **Agentic search** | nothing; the model lists, searches and reads notes, in up to 10 calls | **here**, local only |
| **M8** | **Ideal context** | exactly the answer-key notes; the ceiling | **here** |

There are 90 questions: 20 about a fact in one note, 20 that need several notes, 15 about something that changed over time, 15 whose answer is not in the notes, and 20 general or reasoning questions.

Each answer gets two grades. **Correctness** runs from 0 to 100% depending on the required facts present. **Fabrication** flags an answer that states something contrary to the notes, or that answers when it should say "I don't know".

## Environment

| Item | Value |
|---|---|
| Qwen3.5-4B and Qwen3.5-9B | IQ4_XS, 2.48 GB and 5.17 GB |
| Qwen4-35B-A3B | UD-IQ4_XS, MoE (only part of the weights works on each token) |
| Claude Sonnet 5.6 | through opencode, with a subscription, no tools |
| Local server | llama.cpp `7a7142b`, Vulkan, Radeon RX 7900 XTX 24 GB |
| Thinking | off in the local models |
| Local sampling | temperature 1.0, top-p 0.95, top-k 20 |
| Volume | 3,780 answers, no failed call |
| Judge | the 35B itself, not told which model or method answered |

Notes, questions and answers are in Portuguese.

## The overall picture

| Correctness (%) | 4B | 9B | 35B | Sonnet |
|---|---|---|---|---|
| No context (M0) | 17 | 19 | 27 | 31 |
| Search (M5) | 50 | 56 | 77 | 82 |
| Whole notes (M1) | 46 | 56 | 85 | not measured |
| Agentic search (M7) | 26 | 39 | 88 | not measured |
| Ideal context (M8) | 66 | 73 | 97 | 99 |

| Fabrication (%) | 4B | 9B | 35B | Sonnet |
|---|---|---|---|---|
| No context (M0) | 17 | 16 | 4 | 0 |
| Search (M5) | 40 | 30 | 19 | 9 |
| Whole notes (M1) | 53 | 20 | 10 | not measured |
| Agentic search (M7) | 28 | 39 | 7 | not measured |
| Ideal context (M8) | 21 | 17 | 1 | 0 |

<figure class="fig">
<img src="{{ "/assets/img/rag-comparativo/acerto-invencao-en.svg" | relative_url }}" alt="Scatter of correctness against fabrication for four models and five methods. The 4B and 9B sit in the middle, with 16% to 53% fabrication. The 35B with agentic search reaches 88% correctness and 7% fabrication, and with ideal context 97% and 1%, close to Sonnet at 99% and 0%.">
<figcaption>The best spot is bottom right. The 4B and 9B do not get there even with ideal context.</figcaption>
</figure>

Nearly all of the 4B's 17% without context comes from the questions with no answer, where saying "I don't know" counts as right. Outside those, it scores 2%.

## Size or context?

**Overall, context mattered more.** Giving the same model search added 33 to 51 points of correctness. Moving from the 4B to the 9B, with the same search, added 6. Moving from the 9B to the 35B added 22.

| What changed | Effect on correctness (points) |
|---|---|
| 4B gets search | +32.8 (24.3 to 41.5) |
| 9B gets search | +36.1 (28.1 to 43.9) |
| 35B gets search | +50.0 (41.3 to 58.7) |
| Sonnet gets search | +51.1 (41.7 to 60.6) |
| From 4B to 9B, with search | +5.7 (0.9 to 10.7) |
| From 9B to 35B, with search | +21.7 (16.7 to 26.9) |

The 4B with search landed 19.3 points above Sonnet without context (8.7 to 30.0). That makes sense: no model can know what is in my notes. The price was fabrication, 39.6 points higher (31.5 to 47.8).

**The two effects add up, and the larger model makes better use of context.** The 35B gained 17.2 points more from search than the 4B did (10.4 to 23.7).

<figure class="fig">
<img src="{{ "/assets/img/rag-comparativo/contexto-tamanho-en.svg" | relative_url }}" alt="Two panels of correctness by model. For a fact in one note, the line with search goes from 69% for the 4B to 78% for Sonnet, and the line without context stays between 0% and 5%. For general or reasoning questions, with search it goes from 32% to 92%, and without context from 7% to 57%.">
<figcaption>On the left the lines are nearly flat and far apart: context decides. On the right they climb: size counts too. Bands are 95% intervals.</figcaption>
</figure>

**For general or reasoning questions, the conclusion flips for the 4B.** With search, it was 25 points below Sonnet without context (interval 1.7 to 49.2). The 9B with search was 3.3 below, with an interval that includes zero.

## When the local model replaces Sonnet

I set the rule before running anything. With the same search, a local model replaces Sonnet in a category if it is **at most 5 points lower on correctness and does not make up more**. None passed.

| 35B minus Sonnet, with search | Correctness (points) | Fabrication (points) |
|---|---|---|
| All | −4.4 (−8.7 to −0.4) | +9.6 (2.6 to 17.4) |
| Fact in one note | +2.5 (0.0 to 7.5) | +11.7 (0.0 to 25.0) |
| Several notes | −3.3 (−15.8 to 9.2) | +23.3 (1.7 to 43.3) |
| Changed over time | −14.4 (−24.4 to −5.6) | +4.4 (−20.0 to 31.1) |
| No answer in the notes | −2.2 (−6.7 to 0.0) | +2.2 (0.0 to 6.7) |
| General or reasoning | −6.7 (−18.3 to 0.0) | +3.3 (0.0 to 8.3) |

The rule is strict: with 15 or 20 questions per category, one extra fabrication fails it. It still separates the cases well:

- **4B and 9B:** far from Sonnet, 32 and 26 points lower on overall correctness. A 4B that makes something up in 40% of its answers is not fit to answer unreviewed.
- **35B on facts, several notes and unanswerable questions:** average correctness within the 5-point margin. Fabrication is what fails it. It can work if the answer shows its source note and someone checks.
- **35B on what changed over time:** 14 points lower, the worst case. Even Sonnet made something up in 33% of these. Search looks like the cause: with whole notes, the 35B scored 93% in this category and made nothing up. Ten chunks may carry only part of the story.

## Where the 35B loses: search

Given the right notes, the 35B scored 97% and Sonnet 99%. The difference of −2.4 points has an interval of −5.4 to 0.0. Going from search to ideal context, the 35B gains 20 points and Sonnet 18. For these two, better search is worth more than a different model.

**Agentic search was the 35B's best route.** Searching and reading notes on its own, it scored 10.7 points higher than with prepared search (3.5 to 18.1) and made up 11.5 points less (4.4 to 18.9). The cost is time: a median of 16.2 s per answer, against 4.5 s.

Its 88% is higher than Sonnet's 82% with search, but the interval of the difference includes zero, and Sonnet was not measured with agentic search. **This is not a win for the local model; it is the next thing to measure.**

**In the small models it lowered correctness.** The 4B lost 24.3 points and the 9B lost 16.5. Here, they did better when handed the chunks.

**Whole notes did not pay for themselves.** They take 115k tokens per question and about 80 s per answer on the 35B. The 7.8-point gain over search was not demonstrated (−2.0 to 17.6). On questions whose notes all fit, though, it reached 98%.

## What I would do

1. **Give it context before changing models.** That was the largest average gain for all four.
2. **For facts, with the source in view, a local 35B is workable.** Require it to cite the note.
3. **For unreviewed answers, stay with the larger model**, or limit the local one to pointing at where the information is.
4. **With a capable model, try agentic search.** With a small one, hand over the chunks.
5. **Date your notes and mark what was superseded.** With search, questions about changes produced the most fabrication. This is a suggestion; I did not test its effect.

## How to reproduce

The scripts are in [`labs/rag-comparativo`](https://github.com/mariomenezes/mariomenezes.github.io/tree/main/labs/rag-comparativo). After phase 1 from part 1, with a `llama-server` for the model under test on port 8099:

```bash
llama-server -m Qwen3.5-9B-IQ4_XS.gguf -ngl 99 -c 131072 -np 1 -fa on \
  -ctk q8_0 -ctv q8_0 -b 2048 -ub 1024 --jinja --cache-ram 0 --port 8099

export LLM_URL=http://127.0.0.1:8099
python3 scripts/run.py --set avaliacao --models 9b \
  --methods m0,best,m1,m7,m8 --reps 3 --out fase2-9b
python3 scripts/judge.py      # with the judge model on the same port
python3 scripts/tabelas.py
```

**Success criterion:** `run.py` prints one line per answer, with no error, and `tabelas.py` shows correctness and fabrication per method. The name in `--models` is only a label; whichever model the server has loaded does the answering.

## What went wrong

**The 4B did not use its tools.** In the agentic search pilot, it answered without looking anything up in 8 of 10 questions. I changed the instruction to require a lookup before saying "I don't know", for all four models, and that fell to 2 of 10. In the final run it still happened in 34 of 270.

**A 429 that was not a usage limit.** Without the third-party login plugin, opencode with a subscription returned `429 rate_limit_error`. It looked like an exhausted quota; it was authentication. Test the credential before waiting for the quota to reset.

**"I don't know" is not a measure of fabrication.** Counting answers that open with "I don't know" overstated the problem, because some models say it and then answer anyway. The whole text had to be graded.

## How far to trust the judge

Models that evaluate themselves can favor their own output [[1]](#ref-1), and automated judges have known biases, such as preferring long answers [[2]](#ref-2). So I set aside 201 answers for a second grading. For now that was done by Claude Opus, with the same rubric and without seeing the model, the method or the judge's grade.

| Exact agreement (%) | Answers | Correctness | Fabrication |
|---|---|---|---|
| All | 201 | 89.1 (84.2 to 93.7) | 87.6 (83.3 to 91.8) |
| 4B | 51 | 84.3 | 74.5 |
| 9B | 49 | 81.6 | 81.6 |
| 35B | 63 | 95.2 | 95.2 |
| Sonnet | 38 | 94.7 | 100.0 |

The total clears the 85% I had set, but **fabrication in the small models is the least solid number in this post**. Once chance is discounted, agreement on fabrication is only moderate (kappa of 0.58). The 35B did not appear to favor itself: the average gap between the two gradings of its answers was 0.0 points on correctness (−4.3 to 3.5).

Opus comes from the same company as Sonnet, so it may be biased too.

## Limits

- **Small corpus**, 78 notes from a single homelab.
- **Few models, almost all Qwen.** The 35B is from another generation and is an MoE: its difference from the 4B and 9B is not only size.
- **Questions and answer key were written and reviewed by Claude Sonnet agents**, which may favor Sonnet.
- **The judge is the local 35B**, which also grades its own answers. The agreement above is with another model; the human sample is pending.
- **The search method (M5) was chosen with the same questions used here.**
- **Sonnet ran once per question**, without whole notes (M1) or agentic search (M7). Opencode with a subscription adds fixed lines to the prompt and does not allow setting the temperature. Local models ran three times (M1 once).
- **For whole notes, the cut at about 115k tokens left out 23 of the 78 notes**, and 22 of the 73 questions with a source note lost at least one.
- **Sonnet's latency is not comparable with the local one**, so I do not show it.

## Material

[`labs/rag-comparativo`](https://github.com/mariomenezes/mariomenezes.github.io/tree/main/labs/rag-comparativo) has the scripts, the grades of each of the 3,780 answers, versions and the figure code.

## References

1. <span id="ref-1"></span>Panickssery, Bowman and Feng, [LLM Evaluators Recognize and Favor Their Own Generations](https://arxiv.org/abs/2404.13076), 2024. Links a model's ability to recognize its own text with giving it higher scores.
2. <span id="ref-2"></span>Zheng et al., [Judging LLM-as-a-Judge with MT-Bench and Chatbot Arena](https://arxiv.org/abs/2306.05685), 2023. Position, verbosity and self-enhancement biases in automated judges.

---

**Mario Menezes** — infrastructure, Kubernetes and service mesh. Comments, questions or corrections: [LinkedIn](https://www.linkedin.com/in/mario-a-menezes-costa/).
