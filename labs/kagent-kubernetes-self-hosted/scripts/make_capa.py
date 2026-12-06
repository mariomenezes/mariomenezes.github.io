"""Capa do post (1200x627 em 2x), em pt e en.

Uso (container com matplotlib):
  python3 make_capa.py <dir de saida>

Gera cover-anim-<lang>.png (nome mantido por compatibilidade com o front matter).
"""
import os, sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Circle

OUT = sys.argv[1]

FUNDO, AZUL, LARANJA, VERDE_AGUA = "#0F1B2D", "#7FA7E0", "#FFA066", "#5BC8C0"
VERM, BRANCO, CINZA = "#FF7B82", "#FFFFFF", "#9FB2CA"
W, H, DPI = 12.0, 6.27, 200
MARGEM = 0.95

plt.rcParams.update({"font.family": "DejaVu Sans"})

T = {
    "pt": dict(
        t1="16 agents cuidando",
        t2="do meu homelab",
        sub="atualizações, alertas e pull requests, com kagent em Kubernetes e modelo rodando em casa",
        chips=[("16", "agents"), ("10", "ferramentas MCP"), ("82 s", "rollback automático")],
        fluxo=["gatilho", "agent", "LLM local", "pull request", "eu aprovo"],
        rodape="mariomenezes.github.io · laboratório, não produção",
    ),
    "en": dict(
        t1="16 agents running",
        t2="my home lab",
        sub="updates, alerts and pull requests, with kagent on Kubernetes and the model running at home",
        chips=[("16", "agents"), ("10", "MCP tools"), ("82 s", "automatic rollback")],
        fluxo=["trigger", "agent", "local LLM", "pull request", "I approve"],
        rodape="mariomenezes.github.io · lab, not production",
    ),
}

CORES_FLUXO = [AZUL, AZUL, LARANJA, VERDE_AGUA, VERM]


def capa(lang):
    t = T[lang]
    fig = plt.figure(figsize=(W, H), dpi=DPI)
    fig.patch.set_facecolor(FUNDO)
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, W); ax.set_ylim(0, H); ax.axis("off")

    for i, (cor, alpha, raio, cx, cy) in enumerate([
        (LARANJA, 0.10, 3.4, 11.3, 5.6), (AZUL, 0.10, 4.2, 12.6, 1.2),
        (VERDE_AGUA, 0.07, 2.0, 9.9, 3.1),
    ]):
        ax.add_patch(Circle((cx, cy), raio, color=cor, alpha=alpha, lw=0))

    ax.add_patch(FancyBboxPatch((MARGEM, 4.42), 0.14, 1.42,
                                boxstyle="round,pad=0,rounding_size=0.07",
                                facecolor=LARANJA, edgecolor="none"))

    ax.text(MARGEM + 0.42, 5.58, t["t1"], color=BRANCO, fontsize=35, fontweight="bold", va="top")
    ax.text(MARGEM + 0.42, 4.86, t["t2"], color=BRANCO, fontsize=35, fontweight="bold", va="top")
    ax.text(MARGEM, 4.06, t["sub"], color=CINZA, fontsize=15, va="top")

    x = MARGEM
    for valor, rotulo in t["chips"]:
        larg = 0.45 + 0.145 * len(rotulo) + 0.17 * len(valor)
        ax.add_patch(FancyBboxPatch((x, 2.80), larg, 0.82,
                                    boxstyle="round,pad=0.02,rounding_size=0.14",
                                    facecolor="#1A2B42", edgecolor="#2E4466",
                                    linewidth=1.2))
        ax.text(x + 0.26, 3.21, valor, color=LARANJA, fontsize=17, fontweight="bold", va="center")
        ax.text(x + 0.26 + 0.18 * len(valor) + 0.26, 3.21, rotulo, color="#C9D3E0",
                fontsize=12.5, va="center")
        x += larg + 0.35

    y = 1.30
    passos = t["fluxo"]
    larguras = [0.55 + 0.155 * len(p) for p in passos]
    total = sum(larguras) + 0.45 * (len(passos) - 1)
    x = (W - total) / 2
    for i, p in enumerate(passos):
        cor = CORES_FLUXO[i]
        ax.add_patch(FancyBboxPatch((x, y), larguras[i], 0.86,
                                    boxstyle="round,pad=0.02,rounding_size=0.16",
                                    facecolor="#16243A", edgecolor=cor, linewidth=2.0))
        ax.text(x + larguras[i] / 2, y + 0.43, p, color=BRANCO, fontsize=13,
                fontweight="bold", ha="center", va="center")
        if i < len(passos) - 1:
            ax.annotate("", xy=(x + larguras[i] + 0.36, y + 0.43),
                        xytext=(x + larguras[i] + 0.09, y + 0.43),
                        arrowprops=dict(arrowstyle="-|>", color=CORES_FLUXO[i + 1], lw=2.2,
                                        mutation_scale=15))
        x += larguras[i] + 0.45

    ax.text(W / 2, 0.52, t["rodape"], color="#64768E", fontsize=11.5, ha="center", va="center")

    fig.savefig(os.path.join(OUT, f"cover-anim-{lang}.png"), facecolor=FUNDO, dpi=DPI)
    plt.close(fig)


for lang in ("pt", "en"):
    capa(lang)
print("ok")
