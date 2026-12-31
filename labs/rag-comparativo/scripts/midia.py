#!/usr/bin/env python3
"""Vídeos (1080x1350) e capas (1200x627) para redes, com os valores de data/.

uso: midia.py <pasta dos videos> <pasta das capas>   (precisa de Pillow e ffmpeg; FONTE aponta para um .ttf/.ttc)
"""
import os
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from tabelas import DATA, jsonl, per_question, phase2, summary

VIDEOS, CAPAS = Path(sys.argv[1]), Path(sys.argv[2])
FONTE = os.environ.get("FONTE", "/System/Library/Fonts/HelveticaNeue.ttc")
FUNDO, TRILHO, AZUL, LARANJA, BRANCO, CLARO, APAGADO = "#0F1B2D", "#1E2E47", "#6C97DB", "#F0925A", "#FFFFFF", "#C9D3E0", "#8FA3BF"
FPS, ESCALA = 30, 2
F1, F2 = jsonl(DATA / "fase1-metricas.jsonl"), phase2()


def hit(m):
    return summary({r["id"]: r["hit@1"] for r in F1 if r["metodo"] == m and r["variante"] == "um_por_nota"})[0]


def fase2(modelo, metodo, campo="correcao"):
    return summary(per_question(F2, modelo, metodo, campo))[0]


class Tela:
    def __init__(self, w, h):
        self.w, self.h = w, h
        self.im = Image.new("RGB", (w * ESCALA, h * ESCALA), FUNDO)
        self.d = ImageDraw.Draw(self.im)

    def fonte(self, tam, negrito):
        return ImageFont.truetype(FONTE, tam * ESCALA, index=1 if negrito and FONTE.endswith(".ttc") else 0)

    def texto(self, x, y, s, tam, cor=BRANCO, negrito=False, ancora="ls", alfa=1.0):
        f = self.fonte(tam, negrito)
        fim = x + self.d.textlength(s, font=f) / ESCALA * {"l": 1, "m": .5, "r": 0}[ancora[0]]
        assert fim <= self.w - 30, (s, fim)
        self.d.text((x * ESCALA, y * ESCALA), s, font=f, fill=mistura(cor, alfa), anchor=ancora)

    def barra(self, x, y, w, h, frac, cor):
        k = ESCALA
        self.d.rounded_rectangle([x * k, y * k, (x + w) * k, (y + h) * k], 12 * k, fill=TRILHO)
        if w * frac > 2:
            self.d.rounded_rectangle([x * k, y * k, (x + max(w * frac, 24)) * k, (y + h) * k], 12 * k, fill=cor)

    def imagem(self):
        return self.im.resize((self.w, self.h), Image.LANCZOS)


def mistura(cor, a):
    p, q = ([int(c[i:i + 2], 16) for i in (1, 3, 5)] for c in (FUNDO, cor))
    return tuple(round(x + (y - x) * max(0, min(1, a))) for x, y in zip(p, q))


def anda(t, inicio, dur):
    x = max(0, min(1, (t - inicio) / dur))
    return 1 - (1 - x) ** 3


def quadro1(t, lang):
    pt = lang == "pt"
    c = Tela(1080, 1350)
    c.texto(70, 135, "Qual busca acha" if pt else "Which search finds", 76, negrito=True)
    c.texto(70, 222, "a nota certa?" if pt else "the right note?", 76, negrito=True)
    c.texto(70, 285, "Nota certa em 1º lugar, em 73 perguntas" if pt else "Right note ranked first, over 73 questions", 34, CLARO)
    nomes = (["Por palavra (BM25)", "Por significado (vetores)", "Híbrida: as duas juntas", "Híbrida + reranker", "Tudo isso + seguir os links"] if pt else
             ["By word (BM25)", "By meaning (vectors)", "Hybrid: both together", "Hybrid + reranker", "All that + following links"])
    for i, (m, nome) in enumerate(zip(("m2", "m3", "m4", "m5", "m6"), nomes)):
        y, v, k = 375 + i * 155, hit(m), anda(t, .5 + i * 1.15, 1.0)
        cor = LARANJA if m == "m5" else AZUL
        c.texto(70, y, nome, 38, negrito=True)
        c.barra(70, y + 20, 760, 62, v / 100 * k, cor)
        if k:
            c.texto(1010, y + 72, f"{v * k:.0f}%", 68, cor, True, "rs")
    a = anda(t, 6.6, .6)
    c.texto(70, 1175, "O reranker melhorou o topo da lista." if pt else "The reranker improved the top of the list.", 38, LARANJA, True, alfa=a)
    c.texto(70, 1226, "Os links não: mesmo acerto, mais que o dobro do tempo." if pt else "Links did not: same result, over twice the time.", 34, BRANCO, alfa=anda(t, 7.3, .6))
    c.texto(70, 1300, "Números preliminares · 78 notas de um homelab" if pt else "Preliminary numbers · 78 notes from one homelab", 26, APAGADO)
    return c.imagem()


def quadro2(t, lang):
    pt = lang == "pt"
    c = Tela(1080, 1350)
    c.texto(70, 135, "Modelo pequeno com" if pt else "Small model with notes", 72, negrito=True)
    c.texto(70, 218, "notas ou grande sem?" if pt else "or big one without?", 72, negrito=True)
    c.texto(70, 280, "90 perguntas sobre as minhas notas" if pt else "90 questions about my own notes", 34, CLARO)
    nomes = ["4B local, com busca nas notas", "Claude Sonnet, sem as notas"] if pt else ["Local 4B, searching the notes", "Claude Sonnet, without the notes"]
    blocos = [("Acertou" if pt else "Got it right", "correcao", 370, .5), ("Inventou algo" if pt else "Made something up", "inventou", 745, 3.7)]
    for titulo, campo, y, ini in blocos:
        a = 1 if campo == "correcao" else .25 + .75 * anda(t, ini - .5, .5)
        c.texto(70, y, titulo, 44, LARANJA if campo == "inventou" else AZUL, True, alfa=a)
        for i, (nome, mo, me) in enumerate(((nomes[0], "4b", "best"), (nomes[1], "sonnet", "m0"))):
            yy, v, k = y + 58 + i * 138, fase2(mo, me, campo), anda(t, ini + i * 1.1, 1.0)
            cor = LARANJA if campo == "inventou" else AZUL
            c.texto(70, yy, nome, 34, CLARO, alfa=a)
            c.barra(70, yy + 18, 760, 58, v / 100 * k, cor)
            if k:
                c.texto(1010, yy + 70, f"{v * k:.0f}%", 68, cor, True, "rs")
    s, i = fase2("sonnet", "best"), fase2("sonnet", "best", "inventou")
    c.texto(70, 1135, "E o Sonnet com a mesma busca?" if pt else "And Sonnet with the same search?", 38, BRANCO, True, alfa=anda(t, 6.6, .6))
    c.texto(70, 1190, f"Acertou {s:.0f}% e inventou em {i:.0f}%." if pt else f"Right {s:.0f}% of the time, made things up in {i:.0f}%.", 38, BRANCO, alfa=anda(t, 7.3, .6))
    c.texto(70, 1300, "Números preliminares · notas dadas por um modelo juiz" if pt else "Preliminary numbers · graded by a judge model", 26, APAGADO)
    return c.imagem()


def capa(n, lang):
    pt = lang == "pt"
    c = Tela(1200, 627)
    if n == 1:
        titulo = "Qual busca acha a nota certa?" if pt else "Which search finds the right note?"
        a, b = hit("m5"), hit("m2")
        la, lb = ("com reranker", "por palavra") if pt else ("with a reranker", "by word")
        pe = "Nota certa em 1º lugar · RAG em 78 notas" if pt else "Right note ranked first · RAG over 78 notes"
    else:
        titulo = "4B com notas x Sonnet sem notas" if pt else "4B with notes vs Sonnet without"
        a, b = fase2("4b", "best"), fase2("sonnet", "m0")
        la, lb = ("4B local, com busca", "Sonnet, sem as notas") if pt else ("local 4B, with search", "Sonnet, without notes")
        i = fase2("4b", "best", "inventou")
        pe = f"Acerto. Mas o 4B inventou em {i:.0f}% das respostas" if pt else f"Correct answers. But the 4B made things up in {i:.0f}%"
    c.texto(60, 105, titulo, 58, negrito=True)
    for x, v, rot, cor in ((60, a, la, LARANJA), (640, b, lb, AZUL)):
        c.texto(x - 8, 350, f"{v:.0f}%", 220, cor, True)
        c.texto(x, 412, rot, 40, BRANCO, True)
        c.barra(x, 438, 500, 30, v / 100, cor)
    c.texto(60, 550, pe, 36, CLARO)
    c.texto(60, 598, "mariomenezes.github.io", 24, APAGADO)
    c.imagem().save(CAPAS / f"capa-post{n}-{lang}.png", optimize=True)


def video(n, lang, quadro, dur=11):
    nome = VIDEOS / f"post{n}-{lang}"
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "1080x1350", "-r", str(FPS), "-i", "-",
                          "-c:v", "libx264", "-preset", "slow", "-crf", "14", "-vf", "scale=out_color_matrix=bt709:out_range=tv", "-pix_fmt", "yuv420p",
                          "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-movflags", "+faststart", f"{nome}.mp4"], stdin=subprocess.PIPE)
    dados = None
    for f in range(dur * FPS):
        if f <= 8 * FPS:
            dados = quadro(f / FPS, lang).tobytes()
        p.stdin.write(dados)
    p.stdin.close()
    assert p.wait() == 0
    quadro(dur, lang).save(f"{nome}-miniatura.png", optimize=True)


if __name__ == "__main__":
    VIDEOS.mkdir(parents=True, exist_ok=True)
    CAPAS.mkdir(parents=True, exist_ok=True)
    for lang in ("pt", "en"):
        capa(1, lang)
        capa(2, lang)
        video(1, lang, quadro1)
        video(2, lang, quadro2)
