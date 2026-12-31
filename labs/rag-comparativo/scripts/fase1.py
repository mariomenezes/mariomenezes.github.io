#!/usr/bin/env python3
"""Fase 1: recuperacao M2 a M6, sem gerar respostas. uso: fase1.py [ajuste|avaliacao]

Metricas sobre as notas de origem, com k trechos entregues (K=10, fixado antes de rodar).
"""
import json
import random
import statistics
import sys
import time

from common import ROOT, questions
from retrieval import Index

METHODS = ["m2", "m3", "m4", "m5", "m6"]
K = 10
METRICS = ["hit@1", "hit@5", "mrr", "recall@5", "recall@10", "recall@20"]


def measure(index: Index, ids: list[int], gold: set[str]) -> dict:
    notes = [index.chunks[i][0] for i in ids]
    ranked = list(dict.fromkeys(notes))
    first = next((r for r, n in enumerate(ranked, 1) if n in gold), 0)
    out = {"hit@1": float(first == 1), "hit@5": float(0 < first <= 5), "mrr": 1 / first if first else 0.0}
    for k in (5, 10, 20):
        out[f"recall@{k}"] = len(gold & set(notes[:k])) / len(gold)
    return out


def interval(values: list[float], seed: int = 1) -> tuple[float, float]:
    rng = random.Random(seed)
    means = sorted(statistics.fmean(rng.choices(values, k=len(values))) for _ in range(2000))
    return means[50], means[1949]


def main() -> None:
    name = sys.argv[1] if len(sys.argv) > 1 else "avaliacao"
    index = Index()
    len(index.vectors)
    everything = questions(name)
    qs = [q for q in everything if q["notas_origem"]]
    rows, contexts = [], {}
    for q in everything:
        for method in METHODS:
            started = time.time()
            ids = index.search(method, q["pergunta"])
            elapsed = time.time() - started
            contexts.setdefault(q["id"], {})[method] = index.one_per_note(ids)[:K]
            if not q["notas_origem"]:
                continue
            for variant, ranked in (("todos", ids), ("um_por_nota", index.one_per_note(ids))):
                rows.append({"id": q["id"], "categoria": q["categoria"], "metodo": method, "variante": variant,
                             "latencia_s": round(elapsed, 3), "trechos": ranked[:20],
                             "chars_contexto": len(index.context(ranked[:K])),
                             **measure(index, ranked, set(q["notas_origem"]))})
        print(q["id"], flush=True)

    (ROOT / "results").mkdir(exist_ok=True)
    (ROOT / "results" / f"fase1-{name}.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows))
    (ROOT / "results" / f"contextos-{name}.json").write_text(json.dumps(contexts))
    lines = [f"# Fase 1: recuperacao ({name}, {len(qs)} perguntas com nota de origem)", "",
             f"Preparo: {json.dumps(index.prep)}. K={K} trechos; intervalo de 95% por bootstrap sobre perguntas.", ""]
    for variant in ("todos", "um_por_nota"):
        lines += [f"## Variante: {variant}", "", "| Metodo | " + " | ".join(METRICS) + " | latencia p50 / p95 (s) | chars |",
                  "|---|" + "---|" * (len(METRICS) + 2)]
        for method in METHODS:
            sel = [r for r in rows if r["metodo"] == method and r["variante"] == variant]
            cells = []
            for m in METRICS:
                values = [r[m] for r in sel]
                low, high = interval(values)
                cells.append(f"{statistics.fmean(values):.2f} ({low:.2f}-{high:.2f})")
            lat = sorted(r["latencia_s"] for r in sel)
            lines.append(f"| {method} | " + " | ".join(cells)
                         + f" | {lat[len(lat) // 2]:.2f} / {lat[int(len(lat) * 0.95)]:.2f} "
                         + f"| {statistics.fmean(r['chars_contexto'] for r in sel):.0f} |")
        lines.append("")
    lines += ["## Recall@10 por categoria (todos os trechos)", "", "| Categoria | " + " | ".join(METHODS) + " |",
              "|---|" + "---|" * len(METHODS)]
    for cat in sorted({q["categoria"] for q in qs}):
        cells = [statistics.fmean(r["recall@10"] for r in rows if r["categoria"] == cat and r["metodo"] == m
                                  and r["variante"] == "todos") for m in METHODS]
        lines.append(f"| {cat} | " + " | ".join(f"{c:.2f}" for c in cells) + " |")
    lines += ["", "## Diferenca pareada de recall@10 (todos)", ""]
    for a, b in (("m3", "m2"), ("m4", "m3"), ("m5", "m4"), ("m5", "m3"), ("m6", "m5")):
        pick = lambda m: {r["id"]: r["recall@10"] for r in rows if r["metodo"] == m and r["variante"] == "todos"}
        ra, rb = pick(a), pick(b)
        diff = [ra[i] - rb[i] for i in ra]
        low, high = interval(diff)
        lines.append(f"- {a} - {b}: {statistics.fmean(diff):+.3f} ({low:+.3f} a {high:+.3f})")
    (ROOT / "results" / f"fase1-{name}.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
