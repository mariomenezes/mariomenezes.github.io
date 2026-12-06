"""Figuras da operação: execuções por automação, estados de um pedido e executor de updates.

Uso (container com matplotlib):
  python3 make_figuras_operacao.py <dir de dados> <dir de saida>

Gera, para pt e en, em SVG (blog) e PNG (LinkedIn):
  execucoes-<lang>  barras empilhadas por automação
  estados-<lang>    máquina de estados de um pedido, com as transições humanas em vermelho
  executor-<lang>   máquina de estados do executor determinístico, com o rollback de 82 s
"""
import json, os, sys

from estilo import *

DATA, OUT = sys.argv[1], sys.argv[2]
ex = json.load(open(os.path.join(DATA, "execucoes.json"), encoding="utf-8"))

T = {
    "pt": dict(
        ex_t="Execuções recentes por automação",
        ex_s="Até 50 por automação; a fatia laranja inclui uma indisponibilidade da GPU de quase 4 h",
        ex_x="execuções",
        l_ok="concluiu", l_falha="falhou", l_to="estourou o tempo",
        est_t="O caminho de um pedido, e quem move cada passo",
        est_s="Em vermelho, as duas transições que só um humano faz",
        est=["Pedido", "Pronto para\naprovar", "Aprovado", "In Progress",
             "Em revisão\n(PR)", "Done"],
        est_quem=["o agent de triagem\nescreve a especificação", "EU aprovo",
                  "o executor abre PR", "EU dou merge", "o agent verifica\nno cluster"],
        est_falha="PR fechado sem merge, ou falta informação: volta para a fila",
        exe_t="Executor de updates: o LLM escolhe a ação, o código executa",
        exe_s="Nenhum comando é gerado por modelo; o rollback real levou 82 s",
        exe=["espaço livre\n>= 500 MB", "snapshot", "upgrade", "verificação", "Done"],
        exe_rb="rollback automático\n82 s",
        exe_bk="volta para a fila\n(não reexecuta em laço)",
        exe_falha="falhou em 21 s",
    ),
    "en": dict(
        ex_t="Recent runs per automation",
        ex_s="Up to 50 per automation; the orange slice includes a ~4 h GPU outage",
        ex_x="runs",
        l_ok="completed", l_falha="failed", l_to="timed out",
        est_t="The path of a request, and who moves each step",
        est_s="In red, the two transitions only a human makes",
        est=["Request", "Ready for\napproval", "Approved", "In Progress",
             "In review\n(PR)", "Done"],
        est_quem=["the triage agent\nwrites the spec", "I approve",
                  "the executor opens a PR", "I merge", "the agent verifies\nin the cluster"],
        est_falha="PR closed without merge, or missing info: back to the queue",
        exe_t="Update executor: the LLM picks the action, code runs it",
        exe_s="No command is model-generated; the real rollback took 82 s",
        exe=["free space\n>= 500 MB", "snapshot", "upgrade", "verification", "Done"],
        exe_rb="automatic rollback\n82 s",
        exe_bk="back to the queue\n(no retry loop)",
        exe_falha="failed in 21 s",
    ),
}


def salvar2(fig, base):
    fig.savefig(base + ".png")
    salvar(fig, base + ".svg")


def fig_execucoes(lang):
    t = T[lang]
    linhas = sorted(ex["schedules"], key=lambda s: s["sucesso"] + s["falha"] + s["timeout"])
    nomes = [s[lang] for s in linhas]
    ok = [s["sucesso"] for s in linhas]
    fa = [s["falha"] for s in linhas]
    to = [s["timeout"] for s in linhas]
    fig, ax = plt.subplots(figsize=(LARGURA, 4.8))
    ax.barh(nomes, ok, color=REF, height=0.66, label=t["l_ok"])
    ax.barh(nomes, fa, left=ok, color=FOCO, height=0.66, label=t["l_falha"])
    ax.barh(nomes, to, left=[a + b for a, b in zip(ok, fa)], color=NEUTRO, height=0.66,
            label=t["l_to"])
    for i, s in enumerate(linhas):
        tot = s["sucesso"] + s["falha"] + s["timeout"]
        ax.text(tot + 1.0, i, f"{s['sucesso']}/{tot}", va="center", fontsize=10.5, color=TEXTO2)
    ax.set_xlabel(t["ex_x"]); ax.set_xlim(0, 60)
    ax.grid(axis="y", visible=False)
    ax.legend(loc="lower right")
    ax.set_title(t["ex_t"]); subtitulo(ax, t["ex_s"])
    salvar2(fig, os.path.join(OUT, f"execucoes-{lang}"))


def fig_estados(lang):
    t = T[lang]
    fig, ax = tela(h=4.3)
    xs = [0.1 + i * 1.66 for i in range(6)]
    w, h, y = 1.5, 1.0, 2.55
    humanos = {1, 3}
    for i, nome in enumerate(t["est"]):
        cor = ALARME if i == 2 else REF
        cab = nome.split("\n")
        caixa(ax, xs[i], y, w, h, cab[0], cab[1] if len(cab) > 1 else "", cor=cor,
              fundo="#FEF2F2" if i == 2 else "#FFFFFF", tam=9.5)
    for i, quem in enumerate(t["est_quem"]):
        a = (xs[i] + w, y + h / 2)
        b = (xs[i + 1], y + h / 2)
        cor = ALARME if i in humanos else "#6B7280"
        meio = (a[0] + b[0]) / 2
        ax.annotate("", xy=b, xytext=a, arrowprops=dict(arrowstyle="-|>", color=cor, lw=1.8,
                                                        shrinkA=1, shrinkB=1, mutation_scale=13))
        ax.text(meio, y + h + 0.14, quem, ha="center", va="bottom", fontsize=8.2,
                color=ALARME if i in humanos else TEXTO2)
    ax.annotate("", xy=(xs[0] + w / 2, y - 0.08), xytext=(xs[4] + w / 2, y - 0.95),
                arrowprops=dict(arrowstyle="-|>", color=NEUTRO, lw=1.4, linestyle="--",
                                connectionstyle="arc3,rad=0.12", mutation_scale=12))
    ax.text(xs[2] + w / 2, y - 1.18, t["est_falha"], ha="center", fontsize=9.5, color=TEXTO2)
    ax.set_title(t["est_t"]); ax.text(0, 1.0, t["est_s"], transform=ax.transAxes, fontsize=11,
                                      color=TEXTO2, va="bottom")
    salvar2(fig, os.path.join(OUT, f"estados-{lang}"))


def fig_executor(lang):
    t = T[lang]
    fig, ax = tela(h=4.0)
    xs = [0.15, 2.15, 4.15, 6.15, 8.15]
    w, h, y = 1.78, 1.0, 2.5
    for i, nome in enumerate(t["exe"]):
        cab = nome.split("\n")
        cor = REF if i < 4 else ALARME
        caixa(ax, xs[i], y, w, h, cab[0], cab[1] if len(cab) > 1 else "", cor=cor,
              fundo="#FEF2F2" if i == 4 else "#FFFFFF", tam=10)
        if i < 4:
            seta(ax, (xs[i] + w, y + h / 2), (xs[i + 1], y + h / 2))
    rbx, rby = 3.1, 0.75
    caixa(ax, rbx, rby, 2.2, 0.95, t["exe_rb"].split("\n")[0], t["exe_rb"].split("\n")[1],
          cor=FOCO, fundo="#FEF7F2", tam=10)
    caixa(ax, 6.0, rby, 2.5, 0.95, t["exe_bk"].split("\n")[0], t["exe_bk"].split("\n")[1],
          cor=NEUTRO, tam=10)
    seta(ax, (xs[2] + w / 2, y), (rbx + 2.2, rby + 0.95), t["exe_falha"], cor=FOCO, tam=9.5,
         off=(0.55, 0.0))
    seta(ax, (rbx + 2.2, rby + 0.45), (6.0, rby + 0.45), cor=FOCO)
    ax.set_title(t["exe_t"]); ax.text(0, 1.0, t["exe_s"], transform=ax.transAxes, fontsize=11,
                                      color=TEXTO2, va="bottom")
    salvar2(fig, os.path.join(OUT, f"executor-{lang}"))


for lang in ("pt", "en"):
    fig_execucoes(lang); fig_estados(lang); fig_executor(lang)
print("ok")
