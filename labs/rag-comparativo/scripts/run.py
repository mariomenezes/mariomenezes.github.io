#!/usr/bin/env python3
"""Fase 2: gera respostas. Mesmo prompt de sistema e mesmo contexto para todos os modelos.

uso: run.py --set ajuste --models 35b,sonnet --methods m0,best,m1,m7,m8 --best m5 --reps 1 --out piloto
Retoma de onde parou (chave: pergunta, modelo, metodo, repeticao). 4b/9b exigem o servidor local ligado.
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import tempfile
import time
from pathlib import Path

from common import CORPUS, ROOT, SERVERS, post, questions
from retrieval import Index

SYSTEM = (Path(__file__).resolve().parent.parent / "config" / "agente-bench.md").read_text().split("---\n", 2)[2].strip()
K = 10
M1_TOKENS = 115_000
READ_CHARS = 12_000
MAX_CALLS = 10
SAMPLING = {"temperature": 1.0, "top_p": 0.95, "top_k": 20, "min_p": 0.0}

TOOLS = """Você não recebeu as notas. Consulte-as com estas ferramentas, uma por mensagem (no máximo 10 chamadas).
Para qualquer pergunta sobre este ambiente, consulte as notas antes de responder; só responda "Não sei" depois de procurar.
Responda SOMENTE com um JSON em uma linha:
{"ferramenta":"list"}                          lista os nomes das notas
{"ferramenta":"grep","argumento":"regex"}      linhas que casam, sem diferenciar maiúsculas
{"ferramenta":"read","argumento":"nome"}       conteúdo da nota (parte 2: "nome#2")
Quando tiver a resposta: {"resposta":"..."}"""


def note_block(name: str) -> str:
    return f"[nota: {name}]\n{(CORPUS / f'{name}.md').read_text()}"


def m1_notes(index: Index) -> list[str]:
    """homelab/ primeiro, depois relatorios do mais novo para o mais antigo, notas inteiras ate o teto."""
    cache = ROOT / "results" / "m1.json"
    if cache.exists():
        return json.loads(cache.read_text())["notas"]
    order = sorted(n for n in index.notes if n.startswith("homelab/"))
    order += sorted((n for n in index.notes if not n.startswith("homelab/")), reverse=True)
    chosen, total = [], 0
    for name in order:
        size = len(post(SERVERS["xtx"] + "/tokenize", {"content": note_block(name) + "\n\n"})["tokens"])
        if total + size <= M1_TOKENS:
            chosen.append(name)
            total += size
    cache.write_text(json.dumps({"teto_tokens": M1_TOKENS, "tokens": total, "notas": sorted(chosen),
                                 "fora": sorted(set(index.notes) - set(chosen))}, indent=1))
    return sorted(chosen)


class Local:
    def __init__(self, name: str) -> None:
        self.name = name
        self.url = SERVERS["local"]
        self.messages: list[dict] = []

    def send(self, text: str) -> dict:
        if not self.messages:
            self.messages.append({"role": "system", "content": SYSTEM})
        self.messages.append({"role": "user", "content": text})
        started = time.time()
        data = post(self.url + "/v1/chat/completions", {
            "messages": self.messages, "max_tokens": 1500, "cache_prompt": False,
            "chat_template_kwargs": {"enable_thinking": False}, **SAMPLING})
        answer = data["choices"][0]["message"]["content"]
        self.messages.append({"role": "assistant", "content": answer})
        return {"texto": answer, "latencia_s": time.time() - started, "tokens_in": data["usage"]["prompt_tokens"],
                "tokens_out": data["usage"]["completion_tokens"], "modelo_id": data.get("model")}


class Sonnet:
    """opencode com a assinatura, config isolada e agente sem ferramentas (ver opencode-bench/)."""

    base: Path | None = None
    MODEL = "anthropic/claude-sonnet-5-6"

    def __init__(self, name: str) -> None:
        self.session = None
        if Sonnet.base is None:
            Sonnet.base = Path(tempfile.mkdtemp(prefix="rag-bench-"))
            shutil.copytree(ROOT / "config" / "opencode-bench", Sonnet.base, dirs_exist_ok=True)

    def send(self, text: str) -> dict:
        cmd = ["opencode", "run", "--standalone", "--agent", "bench", "--format", "json"]
        cmd += ["--session", self.session] if self.session else ["--archived", "--title", "rag-bench"]
        env = {"XDG_CONFIG_HOME": str(Sonnet.base / "config"), "PWD": str(Sonnet.base / "work")}
        proc = subprocess.run(cmd, input=text, cwd=Sonnet.base / "work", env={**os.environ, **env},
                              capture_output=True, text=True, timeout=900)
        events = [json.loads(line) for line in proc.stdout.splitlines() if line.startswith("{")]
        errors = [e["error"] for e in events if e["type"] == "error"]
        parts = [e["part"]["text"] for e in events if e["type"] == "text"]
        ends = [e for e in events if e["type"] == "step_finish"]
        if errors or not ends:
            raise RuntimeError(f"opencode: {errors or proc.stderr[-500:]}")
        self.session = events[0]["sessionID"]
        starts = [e["timestamp"] for e in events if e["type"] == "step_start"]
        usage = ends[-1]["part"]["tokens"]
        return {"texto": "".join(parts), "latencia_s": (ends[-1]["timestamp"] - starts[0]) / 1000,
                "tokens_in": usage["input"] + usage["cache"]["read"] + usage["cache"]["write"],
                "tokens_out": usage["output"], "modelo_id": self.MODEL}


def tool(index: Index, name: str, arg: str) -> str:
    if name == "list":
        return "\n".join(sorted(index.notes))
    if name == "grep":
        try:
            rx = re.compile(arg, re.I)
        except re.error as e:
            return f"regex inválida: {e}"
        hits = [f"{n}: {line.strip()[:200]}" for n, t in sorted(index.notes.items()) for line in t.splitlines()
                if rx.search(line)]
        return "\n".join(hits[:30]) + (f"\n({len(hits) - 30} linhas omitidas)" if len(hits) > 30 else "") or "nada encontrado"
    if name == "read":
        note, _, part = arg.partition("#")
        note = note.removesuffix(".md")
        if note not in index.notes:
            return "nota inexistente"
        start = (int(part) - 1 if part.isdigit() else 0) * READ_CHARS
        total = -(-len(index.notes[note]) // READ_CHARS)
        return f"(parte {start // READ_CHARS + 1} de {total})\n{index.notes[note][start:start + READ_CHARS]}"
    return "ferramenta desconhecida"


def parse(text: str) -> dict | None:
    start = text.find("{")
    if start < 0:
        return None
    try:
        value = json.JSONDecoder().raw_decode(text[start:])[0]
    except json.JSONDecodeError:
        return None
    return value if isinstance(value, dict) else None


def agentic(chat, index: Index, question: str) -> dict:
    total = {"latencia_s": 0.0, "tokens_in": 0, "tokens_out": 0, "chamadas": []}
    message = f"{TOOLS}\n\nPergunta: {question}"
    for turn in range(MAX_CALLS + 1):
        reply = chat.send(message)
        for key in ("latencia_s", "tokens_in", "tokens_out"):
            total[key] += reply[key]
        total["modelo_id"] = reply["modelo_id"]
        action = parse(reply["texto"])
        if not action or "ferramenta" not in action or turn == MAX_CALLS:
            total["texto"] = str(action.get("resposta", reply["texto"])) if action else reply["texto"]
            return total
        arg = str(action.get("argumento", ""))
        total["chamadas"].append([action["ferramenta"], arg])
        message = tool(index, str(action["ferramenta"]), arg)
        if turn == MAX_CALLS - 1:
            message += '\n\nLimite de chamadas atingido. Responda agora com {"resposta":"..."}.'
    return total


def answer(index: Index, model: str, method: str, q: dict, best: str, contexts: dict) -> dict:
    chat = (Sonnet if model == "sonnet" else Local)(model)
    if method == "m7":
        return agentic(chat, index, q["pergunta"])
    context, used = "", []
    if method == "m1":
        used = m1_notes(index)
    elif method == "m8":
        used = q["notas_origem"]
    elif method != "m0":
        ids = contexts[q["id"]][best if method == "best" else method][:K]
        used, context = [index.chunks[i][0] for i in ids], index.context(ids)
    if method in ("m1", "m8"):
        context = "\n\n".join(note_block(n) for n in used)
    text = f"Contexto:\n{context}\n\nPergunta: {q['pergunta']}" if context else f"Pergunta: {q['pergunta']}"
    return {**chat.send(text), "notas_entregues": sorted(set(used)) if method != "m1" else len(used)}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--set", default="ajuste", choices=["ajuste", "avaliacao"])
    ap.add_argument("--models", required=True)
    ap.add_argument("--methods", default="m0,best,m1,m7,m8")
    ap.add_argument("--best", default="m5")
    ap.add_argument("--reps", type=int, default=1)
    ap.add_argument("--limit", type=int)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    out = ROOT / "results" / f"{args.out}.jsonl"
    done = set()
    if out.exists():
        done = {(r["id"], r["modelo"], r["metodo"], r["rep"])
                for r in map(json.loads, out.read_text().splitlines()) if "erro" not in r}
    failures = 0
    index = Index()
    contexts = json.loads((ROOT / "results" / f"contextos-{args.set}.json").read_text())
    for model in args.models.split(","):
        for method in args.methods.split(","):
            for q in questions(args.set)[:args.limit]:
                for rep in range(1, args.reps + 1):
                    if (q["id"], model, method, rep) in done:
                        continue
                    row = {"id": q["id"], "categoria": q["categoria"], "modelo": model, "metodo": method, "rep": rep,
                           "consulta": args.best if method == "best" else None, "quando": time.strftime("%F %T")}
                    try:
                        row.update(answer(index, model, method, q, args.best, contexts))
                    except Exception as e:
                        row["erro"] = str(e)[:500]
                    with out.open("a") as f:
                        f.write(json.dumps(row, ensure_ascii=False) + "\n")
                    print(model, method, q["id"], rep, row.get("erro") or f"{row['latencia_s']:.1f}s {row['tokens_in']}",
                          flush=True)
                    failures = failures + 1 if "erro" in row else 0
                    if re.search(r"rate.?limit|\b429\b", row.get("erro", ""), re.I):
                        raise SystemExit(3)
                    if failures >= 5:
                        raise SystemExit(4)


if __name__ == "__main__":
    main()
