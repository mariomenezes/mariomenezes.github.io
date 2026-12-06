"""Figuras do post sobre a plataforma de agents (kagent) no homelab.

Uso (container com matplotlib):
  python3 make_figures.py <dir de dados> <dir de saida>

Gera, para pt e en: ambiente, memoria por componente, latencia das 3 execucoes
e capa 1200x627. Estilo comum em estilo.py.
"""
import json, os, sys

from estilo import *

DATA, OUT = sys.argv[1], sys.argv[2]

rec = json.load(open(os.path.join(DATA, "recursos.json"), encoding="utf-8"))
lat = json.load(open(os.path.join(DATA, "latencia.json"), encoding="utf-8"))

T = {
    "pt": dict(
        amb_t="Onde cada peça roda",
        amb_s="Em laranja, o que está fora do cluster de agents",
        vm="VM: cluster de nó único",
        fora="fora do cluster",
        plat="plataforma de agents\ncontroller · UI · ferramentas",
        harness="harness\nsandbox do agent",
        pg="Postgres\nsessões e schedules",
        mcps="10 servidores MCP\npods permanentes",
        host="nó do hipervisor (Proxmox VE)",
        modelo="servidor de modelos\nGPU de 24 GB, llama.cpp",
        servicos="serviços internos\nconsultados pelas ferramentas",
        l_model="API OpenAI",
        l_mcp="ferramentas",
        mem_t="Memória em uso por componente",
        mem_s="Instantâneo de 05/12; a maior barra é um servidor de ferramentas, não o controller",
        mem_x="memória em uso (MiB)",
        leg_plat="plataforma (262 MiB no total)",
        leg_mcp="servidores MCP (450 MiB no total)",
        lat_t="Invocação ponta a ponta de um agent",
        lat_s="3 execuções da mesma tarefa, modelo local; faixa de 7,1 s",
        lat_x="segundos",
        lat_y="execução",
        med="mediana 29,4 s",
        faixa="faixa das 3 execuções",
        nota="3 execuções descrevem faixa,\nnão distribuição",
        mini_t="memória por componente (MiB)",
        mini_l1="azul: plataforma (262 MiB)",
        mini_l2="laranja: servidores de ferramentas (450 MiB)",
        cover1="16 agents declarativos\npor 0,7 GiB",
        cover2="kagent 1.0 em Kubernetes self-hosted:\no custo medido da plataforma",
    ),
    "en": dict(
        amb_t="Where each piece runs",
        amb_s="In orange, what sits outside the agent cluster",
        vm="VM: single-node cluster",
        fora="outside the cluster",
        plat="agent platform\ncontroller · UI · tools",
        harness="harness\nagent sandbox",
        pg="Postgres\nsessions and schedules",
        mcps="10 MCP servers\npermanent pods",
        host="hypervisor node (Proxmox VE)",
        modelo="model server\n24 GB GPU, llama.cpp",
        servicos="internal services\nqueried by the tools",
        l_model="OpenAI API",
        l_mcp="tools",
        mem_t="Memory in use per component",
        mem_s="Snapshot of 5 Dec; the longest bar is a tool server, not the controller",
        mem_x="memory in use (MiB)",
        leg_plat="platform (262 MiB total)",
        leg_mcp="MCP servers (450 MiB total)",
        lat_t="End-to-end agent invocation",
        lat_s="3 runs of the same task, local model; 7.1 s range",
        lat_x="seconds",
        lat_y="run",
        med="median 29.4 s",
        faixa="range of the 3 runs",
        nota="3 runs describe a range,\nnot a distribution",
        mini_t="memory per component (MiB)",
        mini_l1="blue: platform (262 MiB)",
        mini_l2="orange: tool servers (450 MiB)",
        cover1="16 declarative agents\nin 0.7 GiB",
        cover2="kagent 1.0 on self-hosted Kubernetes:\nthe measured cost of the platform",
    ),
}


def titulo(ax, t, s):
    ax.set_title(t)
    subtitulo(ax, s)


def dupla(ax, x, y, w, h, texto, cor=REF, fundo="#FFFFFF", tam=9.5):
    cab, det = texto.split("\n", 1)
    caixa(ax, x, y, w, h, cab, det, cor=cor, fundo=fundo, tam=tam)


def fig_ambiente(lang):
    t = T[lang]
    fig, ax = tela(h=4.6)
    ax.add_patch(FancyBboxPatch((0.15, 0.5), 5.3, 4.3, boxstyle="round,pad=0.02,rounding_size=0.1",
                                linewidth=1.4, edgecolor=REF, facecolor="#F7FAFD"))
    ax.text(0.4, 4.52, t["vm"], fontsize=10.5, fontweight="bold", color=REF, va="center")
    dupla(ax, 0.42, 2.95, 2.26, 1.05, t["plat"])
    dupla(ax, 2.92, 2.95, 2.26, 1.05, t["harness"])
    dupla(ax, 0.42, 1.35, 2.26, 1.05, t["pg"])
    dupla(ax, 2.92, 1.35, 2.26, 1.05, t["mcps"])
    ax.text(6.35, 4.52, t["fora"], fontsize=10.5, fontweight="bold", color=FOCO, va="center")
    dupla(ax, 6.35, 2.95, 3.4, 1.05, t["modelo"], cor=FOCO, fundo="#FEF7F2")
    dupla(ax, 6.35, 1.35, 3.4, 1.05, t["servicos"], cor=FOCO, fundo="#FEF7F2")
    seta(ax, (5.58, 3.48), (6.3, 3.48), t["l_model"], tam=9.5, off=(0, 0.1))
    seta(ax, (5.58, 1.88), (6.3, 1.88), t["l_mcp"], tam=9.5, off=(0, 0.1))
    ax.text(0.15, 0.1, t["host"], fontsize=10, color=TEXTO2, va="bottom")
    ax.set_title(t["amb_t"]); ax.text(0, 1.0, t["amb_s"], transform=ax.transAxes, fontsize=11,
                                      color=TEXTO2, va="bottom")
    salvar(fig, os.path.join(OUT, f"ambiente-{lang}.svg"))


def fig_memoria(lang):
    t = T[lang]
    comps = sorted(rec["componentes"], key=lambda c: c["mem_mi"])
    nomes = [c[lang] for c in comps]
    vals = [c["mem_mi"] for c in comps]
    cores = [FOCO if c["grupo"] == "mcp" else REF for c in comps]
    fig, ax = plt.subplots(figsize=(LARGURA, 4.6))
    ax.barh(nomes, vals, color=cores, height=0.68)
    for n, v in zip(nomes, vals):
        ax.text(v + 2.5, n, num(v, 0, lang), va="center", fontsize=11, color=TEXTO2)
    ax.set_xlabel(t["mem_x"]); ax.set_xlim(0, 168)
    ax.grid(axis="y", visible=False)
    if lang == "pt":
        virgula(ax)
    titulo(ax, t["mem_t"], t["mem_s"])
    ax.legend(handles=[plt.Rectangle((0, 0), 1, 1, color=REF), plt.Rectangle((0, 0), 1, 1, color=FOCO)],
              labels=[t["leg_plat"], t["leg_mcp"]], loc="lower right")
    salvar(fig, os.path.join(OUT, f"memoria-{lang}.svg"))


def fig_latencia(lang):
    t = T[lang]
    xs = lat["execucoes_s"]
    ys = list(range(1, len(xs) + 1))
    med = sorted(xs)[len(xs) // 2]
    fig, ax = plt.subplots(figsize=(LARGURA, 3.6))
    ax.axvspan(min(xs), max(xs), color=FAIXA, zorder=0)
    ax.axvline(med, color=ALARME, ls="--", lw=1.6, zorder=2)
    ax.plot(xs, ys, "o", color=FOCO, ms=12, zorder=3)
    for x, y in zip(xs, ys):
        ax.text(x, y + 0.22, num(x, 1, lang) + " s", ha="center", fontsize=11, color=TEXTO2)
    ax.text(med, 3.62, t["med"], ha="center", fontsize=11, color=ALARME)
    ax.text(max(xs), 0.45, t["faixa"], ha="right", fontsize=10.5, color=TEXTO2)
    ax.annotate(t["nota"], xy=(max(xs), 3), xytext=(max(xs) + 1.6, 1.7), fontsize=10.5, color=TEXTO2,
                arrowprops=dict(arrowstyle="->", color="#9ca3af", lw=1.2))
    ax.set_yticks(ys); ax.set_ylim(0.3, 3.9)
    ax.set_xlim(24, 38)
    ax.set_xlabel(t["lat_x"]); ax.set_ylabel(t["lat_y"])
    ax.grid(axis="y", visible=False)
    if lang == "pt":
        virgula(ax)
    titulo(ax, t["lat_t"], t["lat_s"])
    salvar(fig, os.path.join(OUT, f"latencia-{lang}.svg"))


def cover(lang):
    t = T[lang]
    comps = sorted(rec["componentes"], key=lambda c: c["mem_mi"])

    def mini(ax):
        vals = [c["mem_mi"] for c in comps]
        cores = ["#FFA066" if c["grupo"] == "mcp" else "#7FA7E0" for c in comps]
        ax.barh(range(len(vals)), vals, color=cores, height=0.7)
        ax.set_xticks([]); ax.set_yticks([]); ax.set_xlim(0, max(vals) * 1.32)
        ax.text(max(vals) * 1.03, len(vals) - 1, f"{max(vals)} MiB", va="center",
                fontsize=11, color="#C9D3E0")
        ax.text(0, len(vals) + 0.9, t["mini_t"], fontsize=11.5, color="#FFFFFF", va="bottom")
        ax.text(0, -2.1, t["mini_l1"], fontsize=10.5, color="#7FA7E0", va="top")
        ax.text(0, -3.4, t["mini_l2"], fontsize=10.5, color="#FFA066", va="top")

    capa(os.path.join(OUT, f"cover-{lang}.png"), t["cover1"], t["cover2"], mini)


for lang in ("pt", "en"):
    fig_ambiente(lang); fig_memoria(lang); fig_latencia(lang); cover(lang)
print("ok")
