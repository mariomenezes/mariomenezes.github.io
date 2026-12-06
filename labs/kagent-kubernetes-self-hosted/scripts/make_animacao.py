"""Animação da operação dos agents: do gatilho ao merge.

Uso (container com matplotlib + pillow):
  python3 make_animacao.py <dir de saida>

Gera, para pt e en:
  operacao-<lang>.gif   animação (fundo escuro, identidade do blog)
  cover-anim-<lang>.png quadro estático equivalente (capa / fallback)
"""
import os, sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.animation import FuncAnimation, PillowWriter
from matplotlib.patches import FancyBboxPatch

OUT = sys.argv[1]

FUNDO, AZUL, LARANJA, CINZA, BRANCO = "#0F1B2D", "#7FA7E0", "#FFA066", "#8FA3BF", "#FFFFFF"
VERM = "#E8737A"
W, H = 12.0, 6.27

plt.rcParams.update({"font.family": "DejaVu Sans", "svg.fonttype": "none"})

T = {
    "pt": dict(
        titulo="Como 16 agents operam meu homelab",
        sub="gatilho → decisão do modelo → ferramentas → pull request → humano",
        rodape="mariomenezes.github.io · kagent 1.0 · laboratório, não produção",
        boxes={
            "G": "gatilho\nschedule, alerta ou pedido",
            "A": "agent\nlê o item e decide",
            "R": "roteador de modelos\nregra antes do modelo",
            "L": "LLM local 35B\nGPU de 24 GB em casa",
            "C": "LLM público\ncontexto grande",
            "T": "tracker\nestado e comentário",
            "K": "cluster\nleitura de recursos",
            "S": "playbook SSH\nsnapshot · upgrade · rollback",
            "P": "pull request\nbranch do agent",
            "Hu": "humano\naprova e dá merge",
            "GO": "GitOps\naplica no cluster",
            "V": "agent verifica\ne fecha o item",
        },
        passos=[
            ("G", "A", "um schedule a cada 5 min, um alerta ou um pedido meu"),
            ("A", "R", "o agent monta o pedido com as ferramentas permitidas"),
            ("R", "L", "padrão: fica no modelo local, em casa"),
            ("R", "C", "contexto grande ou pedido difícil: vai para a API pública"),
            ("A", "T", "lê o item, comenta a especificação, muda o estado"),
            ("A", "K", "consulta o cluster, somente leitura"),
            ("A", "S", "atualização de contêiner: snapshot, upgrade, verificação"),
            ("A", "P", "a mudança sai como pull request, nunca direto"),
            ("P", "Hu", "trava humana: só eu aprovo e dou merge"),
            ("Hu", "GO", "depois do merge, o GitOps aplica"),
            ("GO", "V", "o agent confere no cluster e fecha com evidência"),
        ],
        nota="segredo nunca sai para a API pública",
    ),
    "en": dict(
        titulo="How 16 agents operate my home lab",
        sub="trigger → model decision → tools → pull request → human",
        rodape="mariomenezes.github.io · kagent 1.0 · lab, not production",
        boxes={
            "G": "trigger\nschedule, alert or request",
            "A": "agent\nreads the item and decides",
            "R": "model router\nrules before the model",
            "L": "local LLM 35B\n24 GB GPU at home",
            "C": "public LLM\nlarge context",
            "T": "tracker\nstate and comments",
            "K": "cluster\nread-only access",
            "S": "SSH playbook\nsnapshot · upgrade · rollback",
            "P": "pull request\nagent branch",
            "Hu": "human\napproves and merges",
            "GO": "GitOps\napplies to the cluster",
            "V": "agent verifies\nand closes the item",
        },
        passos=[
            ("G", "A", "a schedule every 5 min, an alert, or a request from me"),
            ("A", "R", "the agent builds the call with its allowed tools"),
            ("R", "L", "default: stays on the local model, at home"),
            ("R", "C", "large context or hard request: goes to the public API"),
            ("A", "T", "reads the item, comments the spec, changes the state"),
            ("A", "K", "queries the cluster, read-only"),
            ("A", "S", "container update: snapshot, upgrade, verification"),
            ("A", "P", "the change leaves as a pull request, never directly"),
            ("P", "Hu", "human gate: only I approve and merge"),
            ("Hu", "GO", "after the merge, GitOps applies it"),
            ("GO", "V", "the agent checks the cluster and closes with evidence"),
        ],
        nota="secrets never leave for the public API",
    ),
}

POS = {
    "G": (0.45, 4.18), "A": (3.25, 4.18), "R": (6.05, 4.18),
    "L": (8.85, 4.72), "C": (8.85, 3.58),
    "T": (0.45, 2.55), "K": (3.25, 2.55), "S": (6.05, 2.55),
    "P": (0.45, 0.95), "Hu": (3.25, 0.95), "GO": (6.05, 0.95), "V": (8.85, 0.95),
}
BW, BH = 2.45, 0.92
COR = {"L": LARANJA, "C": LARANJA, "Hu": VERM}
QUADROS = 5


def centro(k):
    x, y = POS[k]
    return x + BW / 2, y + BH / 2


def desenhar(lang):
    t = T[lang]
    fig = plt.figure(figsize=(W, H), dpi=88)
    fig.patch.set_facecolor(FUNDO)
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, W); ax.set_ylim(0, H); ax.axis("off")
    ax.set_facecolor(FUNDO)

    fig.text(0.037, 0.955, t["titulo"], color=BRANCO, fontsize=23, fontweight="bold", va="top")
    fig.text(0.037, 0.893, t["sub"], color=CINZA, fontsize=13, va="top")
    fig.text(0.037, 0.022, t["rodape"], color="#5C6E86", fontsize=10.5, va="bottom")

    caixas, rotulos = {}, {}
    for k, (x, y) in POS.items():
        cor = COR.get(k, AZUL)
        p = FancyBboxPatch((x, y), BW, BH, boxstyle="round,pad=0.015,rounding_size=0.08",
                           linewidth=1.4, edgecolor="#2B3C55", facecolor="#16243A", zorder=2)
        ax.add_patch(p)
        cab, det = t["boxes"][k].split("\n")
        r1 = ax.text(x + BW / 2, y + BH * 0.64, cab, ha="center", va="center", color="#9FB2CA",
                     fontsize=10.5, fontweight="bold", zorder=3)
        r2 = ax.text(x + BW / 2, y + BH * 0.27, det, ha="center", va="center", color="#64768E",
                     fontsize=8.6, zorder=3)
        caixas[k] = (p, cor); rotulos[k] = (r1, r2)

    linhas = []
    for a, b, _ in t["passos"]:
        xa, ya = centro(a); xb, yb = centro(b)
        ln, = ax.plot([xa, xb], [ya, yb], color="#24354C", lw=1.4, zorder=1)
        linhas.append(ln)

    ponto, = ax.plot([], [], "o", color=BRANCO, ms=13, zorder=5)
    halo, = ax.plot([], [], "o", color=LARANJA, ms=22, alpha=0.25, zorder=4)
    legenda = ax.text(0.45, 0.46, "", color=BRANCO, fontsize=13.5, va="bottom", zorder=6)
    nota = ax.text(W - 0.45, 0.46, t["nota"], color=LARANJA, fontsize=11, ha="right",
                   va="bottom", zorder=6, alpha=0.0)
    return fig, ax, caixas, rotulos, linhas, ponto, halo, legenda, nota


def animar(lang):
    t = T[lang]
    fig, ax, caixas, rotulos, linhas, ponto, halo, legenda, nota = desenhar(lang)
    passos = t["passos"]
    total = len(passos) * QUADROS

    def apagar():
        for k, (p, _) in caixas.items():
            p.set_edgecolor("#2B3C55"); p.set_facecolor("#16243A"); p.set_linewidth(1.4)
            rotulos[k][0].set_color("#9FB2CA"); rotulos[k][1].set_color("#64768E")
        for ln in linhas:
            ln.set_color("#24354C"); ln.set_linewidth(1.4)

    def acender(k):
        p, cor = caixas[k]
        p.set_edgecolor(cor); p.set_facecolor("#1D3048"); p.set_linewidth(2.2)
        rotulos[k][0].set_color(BRANCO); rotulos[k][1].set_color("#A9BBD0")

    def quadro(i):
        passo, fase = divmod(i, QUADROS)
        a, b, texto = passos[passo]
        apagar()
        for j in range(passo):
            acender(passos[j][1])
        acender(a)
        linhas[passo].set_color("#46618A"); linhas[passo].set_linewidth(2.0)
        f = fase / (QUADROS - 1)
        xa, ya = centro(a); xb, yb = centro(b)
        x, y = xa + (xb - xa) * f, ya + (yb - ya) * f
        ponto.set_data([x], [y]); halo.set_data([x], [y])
        if f > 0.6:
            acender(b)
        legenda.set_text(texto)
        nota.set_alpha(0.95 if b == "C" else 0.0)
        return []

    anim = FuncAnimation(fig, quadro, frames=total, interval=130, blit=False)
    caminho = os.path.join(OUT, f"operacao-{lang}.gif")
    anim.save(caminho, writer=PillowWriter(fps=7))
    quadro(total - 1)
    legenda.set_text(t["passos"][-1][2])
    fig.savefig(os.path.join(OUT, f"operacao-estatica-{lang}.png"), facecolor=FUNDO, dpi=100)
    plt.close(fig)
    print(caminho, os.path.getsize(caminho) // 1024, "KiB")


for lang in ("pt", "en"):
    animar(lang)
print("ok")
