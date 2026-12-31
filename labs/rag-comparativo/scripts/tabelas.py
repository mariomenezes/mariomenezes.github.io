#!/usr/bin/env python3
"""Refaz as tabelas dos dois posts. Sem dependencias. uso: tabelas.py

Usa data/ (publicado). Se RAG_ROOT/results/juiz.jsonl existir, usa as suas respostas e notas no lugar da fase 2.
Media por pergunta (sobre as repeticoes), intervalo de 95% por bootstrap sobre perguntas, comparacao pareada.
"""
import json
import os
import random
import statistics as st
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / "data"
MODELS = ["4b", "9b", "35b", "sonnet"]
METHODS = ["m0", "best", "m1", "m7", "m8"]
NAMES = {"m0": "M0 sem contexto", "best": "M5 busca", "m1": "M1 inteiro", "m7": "M7 agêntica", "m8": "M8 ideal"}
CATS = ["fato_unica", "varias_notas", "mudou_no_tempo", "sem_resposta", "geral_raciocinio"]


def jsonl(path: Path) -> list[dict]:
    return [json.loads(x) for x in path.read_text().splitlines()]


def phase2() -> list[dict]:
    if (Path(os.environ.get("RAG_ROOT", "/nonexistent")) / "results" / "juiz.jsonl").exists():
        from common import ROOT
        from judge import key
        grades = {g["chave"]: g for g in jsonl(ROOT / "results" / "juiz.jsonl")}
        return [{**r, **grades[key(r["id"], r["texto"])]} for f in sorted((ROOT / "results").glob("fase2-*.jsonl"))
                for r in jsonl(f) if "erro" not in r]
    return jsonl(DATA / "fase2-notas.jsonl")


def interval(values: list[float], n: int = 4000) -> tuple[float, float]:
    rng = random.Random(1)
    means = sorted(st.fmean(rng.choices(values, k=len(values))) for _ in range(n))
    return means[int(n * .025)], means[int(n * .975) - 1]


def per_question(rows: list[dict], model: str, method: str, field: str = "correcao", cat: str | None = None) -> dict:
    out: dict = {}
    for r in rows:
        if r["modelo"] == model and r["metodo"] == method and cat in (None, r["categoria"]):
            out.setdefault(r["id"], []).append(r["correcao"] / 2 if field == "correcao" else float(r["inventou"]))
    return {i: st.fmean(v) for i, v in out.items()}


def summary(values: dict) -> tuple[float, float, float] | None:
    if not values:
        return None
    low, high = interval(list(values.values()))
    return tuple(100 * x for x in (st.fmean(values.values()), low, high))


def paired(a: dict, b: dict) -> tuple[float, float, float] | None:
    return summary({i: a[i] - b[i] for i in a if i in b})


def cell(v) -> str:
    return "-" if v is None else f"{v[0]:.0f} ({v[1]:.0f} a {v[2]:.0f})"


def delta(v) -> str:
    return "-" if v is None else f"{v[0]:+.1f} ({v[1]:+.1f} a {v[2]:+.1f})"


def table(title: str, header: list[str], body: list[list[str]]) -> None:
    print(f"\n## {title}\n\n| " + " | ".join(header) + " |\n|" + "---|" * len(header))
    for row in body:
        print("| " + " | ".join(row) + " |")


def main() -> None:
    f1 = jsonl(DATA / "fase1-metricas.jsonl")
    pick = lambda m, f, v="um_por_nota": {r["id"]: r[f] for r in f1 if r["metodo"] == m and r["variante"] == v}
    fields, ms = ["hit@1", "hit@5", "mrr", "recall@5", "recall@10"], ["m2", "m3", "m4", "m5", "m6"]
    table("Fase 1, um trecho por nota (%)", ["Método", *fields], [[m, *[cell(summary(pick(m, f))) for f in fields]] for m in ms])
    table("Fase 1, diferenças pareadas (pontos)", ["Par", *fields],
          [[f"{a} - {b}", *[delta(paired(pick(a, f), pick(b, f))) for f in fields]] for a, b in
           [("m3", "m2"), ("m4", "m2"), ("m5", "m2"), ("m4", "m3"), ("m5", "m3"), ("m5", "m4"), ("m6", "m5")]])
    table("Fase 1, um trecho por nota menos todos (pontos)", ["Método", "recall@10"],
          [[m, delta(paired(pick(m, "recall@10"), pick(m, "recall@10", "todos")))] for m in ms])
    rows = phase2()
    q = lambda mo, m, f="correcao", c=None: per_question(rows, mo, m, f, c)
    for field in ("correcao", "inventou"):
        table(field, ["Método", *MODELS], [[NAMES[m], *[cell(summary(q(mo, m, field))) for mo in MODELS]] for m in METHODS])
        table(f"{field} com busca (M5), por categoria", ["Categoria", *MODELS],
              [[c, *[cell(summary(q(mo, "best", field, c))) for mo in MODELS]] for c in CATS])
    table("Local menos Sonnet, com busca (pontos)", ["Local", "Categoria", "correção", "invenção"],
          [[mo, c or "todas", *[delta(paired(q(mo, "best", f, c), q("sonnet", "best", f, c))) for f in ("correcao", "inventou")]]
           for mo in MODELS[:3] for c in [None, *CATS]])
    effects = [(f"contexto, {m}", (m, "best"), (m, "m0")) for m in MODELS]
    effects += [(f"tamanho {a} - {b}, {NAMES[m]}", (a, m), (b, m)) for m in ("m0", "best", "m8") for a, b in (("9b", "4b"), ("35b", "9b"))]
    effects += [(f"perda na busca, {m}", (m, "m8"), (m, "best")) for m in MODELS]
    effects += [(f"{a} com busca - {b} sem contexto", (a, "best"), (b, "m0")) for a in ("4b", "9b") for b in ("35b", "sonnet")]
    effects += [("35b agêntica - sonnet busca", ("35b", "m7"), ("sonnet", "best"))]
    table("Efeitos (pontos)", ["Efeito", "correção", "invenção"],
          [[n, *[delta(paired(q(*a, f), q(*b, f))) for f in ("correcao", "inventou")]] for n, a, b in effects])


if __name__ == "__main__":
    main()
