"""Capa do post de instalação do kagent com ArgoCD, em pt e en.

Uso (container com matplotlib):  python3 make_capa.py <dir de saida>
"""
import os, sys
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

FUNDO, AZUL, LARANJA, BRANCO, CINZA = "#0F1B2D", "#4C72B0", "#DD8452", "#FFFFFF", "#C9D3E0"
T = {
    "pt": dict(t="Instalando o kagent 1.0\ncom ArgoCD", s="seis charts em sync waves, um modelo local\ne os 16 agents que rodam hoje", w="sync wave"),
    "en": dict(t="Installing kagent 1.0\nwith ArgoCD", s="six charts in sync waves, a local model\nand the 16 agents running today", w="sync wave"),
}
CHARTS = [("CRDs", "×2"), ("podcert", ""), ("Substrate", ""), ("atelet", ""), ("kagent", "")]

for lang, t in T.items():
    fig = plt.figure(figsize=(12, 6.27), dpi=200)
    fig.patch.set_facecolor(FUNDO)
    ax = fig.add_axes([0, 0, 1, 1]); ax.set_xlim(0, 12); ax.set_ylim(0, 6.27); ax.axis("off")
    ax.text(0.8, 5.5, t["t"], color=BRANCO, fontsize=34, fontweight="bold", va="top", linespacing=1.25)
    ax.text(0.8, 3.55, t["s"], color=CINZA, fontsize=17, va="top", linespacing=1.5)
    for i, (nome, extra) in enumerate(CHARTS):
        x, cor = 0.8 + i * 2.14, LARANJA if nome == "kagent" else AZUL
        ax.add_patch(FancyBboxPatch((x, 1.2), 1.74, 0.85, boxstyle="round,pad=0.02,rounding_size=0.14",
                                    facecolor="#16243A", edgecolor=cor, linewidth=2))
        ax.text(x + 0.87, 1.625, f"{nome} {extra}".strip(), color=BRANCO, fontsize=14, fontweight="bold", ha="center", va="center")
        ax.text(x + 0.87, 0.95, f"{t['w']} {i}", color="#64768E", fontsize=10.5, ha="center", va="center")
        if i < 4:
            ax.annotate("", xy=(x + 2.08, 1.625), xytext=(x + 1.8, 1.625),
                        arrowprops=dict(arrowstyle="-|>", color=AZUL, lw=2, mutation_scale=14))
    ax.text(0.8, 0.4, "mariomenezes.github.io", color="#64768E", fontsize=11.5)
    fig.savefig(os.path.join(sys.argv[1], f"cover-{lang}.png"), facecolor=FUNDO, dpi=200)
    plt.close(fig)
