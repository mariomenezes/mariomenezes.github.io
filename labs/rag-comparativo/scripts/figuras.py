#!/usr/bin/env python3
"""Figuras e capas dos dois posts, a partir de data/. uso: figuras.py <pasta de saida>  (precisa de matplotlib)"""
import sys
from pathlib import Path

import matplotlib.pyplot as plt

from estilo import ANTIGO, ESCURO, FAIXA_REF, FOCO, NEUTRO, REF, TEXTO2, capa, num, salvar, subtitulo, tela, virgula
from tabelas import DATA, jsonl, paired, per_question, phase2, summary

OUT = Path(sys.argv[1])
F1 = jsonl(DATA / "fase1-metricas.jsonl")
F2 = phase2()
COR = {"4b": ANTIGO, "9b": NEUTRO, "35b": REF, "sonnet": FOCO}
MODELO = {"4b": "4B", "9b": "9B", "35b": "35B", "sonnet": "Sonnet"}


def f1(m, field):
    return {r["id"]: r[field] for r in F1 if r["metodo"] == m and r["variante"] == "um_por_nota"}


def q(mo, m, field="correcao", cat=None):
    return per_question(F2, mo, m, field, cat)


def arquivo(nome, lang, ext="svg"):
    return str(OUT / f"{nome}-{lang}.{ext}")


def fase1(lang):
    rot = {"pt": ["por palavra (M2)", "por significado (M3)", "híbrida (M4)", "híbrida + reranker (M5)", "M5 + links (M6)"],
           "en": ["by word (M2)", "by meaning (M3)", "hybrid (M4)", "hybrid + reranker (M5)", "M5 + links (M6)"]}[lang]
    tit = {"pt": [("hit@1", "Nota certa em 1º lugar"), ("recall@10", "Notas certas entre as 10")],
           "en": [("hit@1", "Right note ranked first"), ("recall@10", "Right notes in the top 10")]}[lang]
    fig, axs = plt.subplots(1, 2, figsize=(8.2, 3.7), sharey=True)
    for ax, (campo, nome) in zip(axs, tit):
        for i, m in enumerate(("m2", "m3", "m4", "m5", "m6")):
            v, lo, hi = summary(f1(m, campo))
            cor = FOCO if m == "m5" else REF
            ax.plot([lo, hi], [i, i], color=cor, lw=3, alpha=.45, solid_capstyle="round")
            ax.plot(v, i, "o", color=cor, ms=9)
            ax.text(v, i - .22, f"{v:.0f}%", ha="center", va="bottom", fontsize=11, fontweight="bold", color=ESCURO)
        ax.set_xlim(20, 102); ax.set_ylim(4.5, -.7); ax.set_yticks(range(5), rot); ax.grid(axis="y", visible=False)
        ax.set_title(nome, pad=10, fontsize=13)
        ax.set_xlabel({"pt": "% (73 perguntas)", "en": "% (73 questions)"}[lang])
    fig.tight_layout()
    salvar(fig, arquivo("fase1", lang))


def pares(lang):
    itens = [("m4", "m3", {"pt": "híbrida − significado", "en": "hybrid − meaning"}),
             ("m5", "m4", {"pt": "reranker − híbrida", "en": "reranker − hybrid"}),
             ("m5", "m2", {"pt": "reranker − palavra", "en": "reranker − word"}),
             ("m6", "m5", {"pt": "links − reranker", "en": "links − reranker"})]
    fig, axs = plt.subplots(1, 2, figsize=(8.2, 3.2), sharey=True)
    for ax, campo, nome in zip(axs, ("hit@1", "recall@10"), {"pt": ("1º lugar", "entre as 10"), "en": ("Ranked first", "In the top 10")}[lang]):
        ax.axvline(0, color="#374151", lw=1.2)
        for i, (a, b, _) in enumerate(itens):
            v, lo, hi = paired(f1(a, campo), f1(b, campo))
            claro = lo > 0 or hi < 0
            cor = REF if claro else ANTIGO
            ax.plot([lo, hi], [i, i], color=cor, lw=3, alpha=.6, solid_capstyle="round")
            ax.plot(v, i, "o", color=cor, ms=8, mfc=cor if claro else "white", mew=2)
            ax.text(53, i, f"{v:+.0f}".replace("-", "−").replace("−0", "0").replace("+0", "0"), va="center", ha="right", fontsize=11, fontweight="bold")
        ax.set_xlim(-18, 54); ax.set_ylim(3.6, -.6); ax.set_yticks(range(4), [x[2][lang] for x in itens]); ax.grid(axis="y", visible=False)
        ax.set_title(nome, pad=10, fontsize=13)
        ax.set_xlabel({"pt": "diferença em pontos", "en": "difference in points"}[lang])
    fig.tight_layout()
    salvar(fig, arquivo("pares", lang))


def acerto_invencao(lang):
    marca = {"m0": "X", "best": "o", "m1": "s", "m7": "^", "m8": "D"}
    nome = {"pt": {"m0": "sem contexto (M0)", "best": "busca (M5)", "m1": "notas inteiras (M1)", "m7": "agêntica (M7)", "m8": "contexto ideal (M8)"},
            "en": {"m0": "no context (M0)", "best": "search (M5)", "m1": "whole notes (M1)", "m7": "agentic (M7)", "m8": "ideal context (M8)"}}[lang]
    fig, ax = plt.subplots(figsize=(8.2, 5))
    for mo in COR:
        for m, k in marca.items():
            if (c := summary(q(mo, m))):
                ax.plot(c[0], summary(q(mo, m, "inventou"))[0], k, color=COR[mo], ms=11, mec="white", mew=1)
    a = ax.legend(handles=[plt.Line2D([], [], ls="", marker="o", color=c, ms=9, label=MODELO[m]) for m, c in COR.items()],
                  loc="upper right", title={"pt": "Modelo", "en": "Model"}[lang])
    ax.add_artist(a)
    ax.legend(handles=[plt.Line2D([], [], ls="", marker=k, color="#374151", ms=8, label=nome[m]) for m, k in marca.items()],
              loc="upper right", bbox_to_anchor=(.86, 1), title={"pt": "O que o modelo recebeu", "en": "What the model got"}[lang])
    ax.set_xlim(10, 103); ax.set_ylim(-3, 62)
    ax.set_xlabel({"pt": "acerto (%)", "en": "correctness (%)"}[lang])
    ax.set_ylabel({"pt": "respostas com invenção (%)", "en": "answers with fabrication (%)"}[lang])
    ax.set_title({"pt": "Quanto acerta e quanto inventa", "en": "How often right, how often made up"}[lang])
    subtitulo(ax, {"pt": "Melhor: embaixo e à direita. Médias de 90 perguntas.", "en": "Better: bottom right. Means over 90 questions."}[lang])
    salvar(fig, arquivo("acerto-invencao", lang))


def contexto_tamanho(lang):
    linhas = [("m8", {"pt": "contexto ideal", "en": "ideal context"}, ANTIGO, "--"), ("best", {"pt": "com busca", "en": "with search"}, REF, "-"),
              ("m0", {"pt": "sem contexto", "en": "no context"}, FOCO, "-")]
    fig, axs = plt.subplots(1, 2, figsize=(8.2, 4.2), sharey=True)
    for ax, cat, titulo in ((axs[0], "fato_unica", {"pt": "Fato em uma nota", "en": "Fact in one note"}),
                            (axs[1], "geral_raciocinio", {"pt": "Geral ou raciocínio", "en": "General or reasoning"})):
        for m, nome, cor, ls in linhas:
            s = [summary(q(mo, m, cat=cat)) for mo in COR]
            ax.plot(range(4), [x[0] for x in s], ls, color=cor, marker="o", lw=2.2)
            if m != "m8":
                ax.fill_between(range(4), [x[1] for x in s], [x[2] for x in s], color=cor, alpha=.12, lw=0)
            if ax is axs[0]:
                ax.text(.05, s[0][0] + {"m8": 14, "best": -10, "m0": 4}[m], nome[lang], color=cor if m != "m8" else TEXTO2, fontsize=11, fontweight="bold")
        ax.set_xticks(range(4), MODELO.values()); ax.set_xlim(-.25, 3.25); ax.set_ylim(-3, 105)
        ax.set_title(titulo[lang], pad=10, fontsize=13)
    axs[0].set_ylabel({"pt": "acerto (%)", "en": "correctness (%)"}[lang])
    fig.tight_layout()
    salvar(fig, arquivo("contexto-tamanho", lang))


def capas(lang):
    def m1(ax):
        v = [summary(f1(m, "recall@10"))[0] for m in ("m2", "m3", "m4", "m5", "m6")]
        ax.bar(["M2", "M3", "M4", "M5", "M6"], v, color=[REF, REF, REF, FOCO, REF], width=.6)
        ax.set_ylim(0, 118); ax.set_yticks([])
        for i, x in enumerate(v):
            ax.text(i, x + 3, f"{x:.0f}%", ha="center", color="white", fontsize=13)

    def m2(ax):
        dados = [("4B", "4b", "m0"), ("4B + RAG", "4b", "best"), ("Sonnet", "sonnet", "m0"), ("Sonnet + RAG", "sonnet", "best")]
        v = [summary(q(mo, m))[0] for _, mo, m in dados]
        ax.barh([d[0] for d in dados][::-1], v[::-1], color=[FOCO, FOCO, REF, REF], height=.6)
        ax.set_xlim(0, 112); ax.set_xticks([]); ax.tick_params(labelsize=13, colors="#C9D3E0")
        for i, x in enumerate(v[::-1]):
            ax.text(x + 2, i, f"{x:.0f}%", va="center", color="white", fontsize=13)
    a = {"pt": ("Cinco formas de buscar\nnas minhas notas", "O reranker pôs a nota certa em 1º mais vezes.\nSeguir links não ajudou.\nRecall@10 em 73 perguntas"),
         "en": ("Five ways to search\nmy notes", "The reranker put the right note first more often.\nFollowing links did not help.\nRecall@10 over 73 questions")}[lang]
    b = {"pt": ("Nos fatos, contexto pesou\nmais que tamanho", "Um 4B com busca acertou mais que o Sonnet\nsem contexto, e inventou mais.\nAcerto em 90 perguntas"),
         "en": ("For facts, context mattered\nmore than size", "A 4B with search beat Sonnet without context,\nand made up more.\nCorrectness over 90 questions")}[lang]
    capa(arquivo("capa-post1", lang, "png"), *a, m1)
    capa(arquivo("capa-post2", lang, "png"), *b, m2)


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    for lang in ("pt", "en"):
        for f in (fase1, pares, acerto_invencao, contexto_tamanho, capas):
            f(lang)
