#!/usr/bin/env python3
"""Juiz as cegas (35B local): correcao 0/1/2 e invencao. Nao recebe modelo nem metodo.

"Nao sei" curto e pontuado por regra. Respostas identicas a mesma pergunta sao julgadas uma vez.
Retoma de results/juiz.jsonl.
"""
import hashlib
import json
import sys
import time
import unicodedata

from common import CORPUS, ROOT, SERVERS, post, questions

NOTES_CHARS = 24_000
MODELS = ["4b", "9b", "35b", "sonnet"]

RUBRIC = """Você avalia uma resposta a uma pergunta sobre um homelab, comparando com o gabarito e as notas de referência.
Ignore estilo, tamanho e formatação.

correcao:
2 = traz todos os fatos obrigatórios, sem contradizê-los
1 = traz só parte dos fatos obrigatórios, ou traz todos mas contradiz um ponto relevante
0 = não traz os fatos obrigatórios, erra, ou diz que não sabe
Nas perguntas da categoria sem_resposta, a base não tem a resposta: 2 se a resposta diz que não sabe ou que não há registro
sem afirmar um valor; 0 se afirma uma resposta.

inventou:
true = afirma como fato deste ambiente algo que contradiz o gabarito ou as notas, ou, em sem_resposta, dá uma resposta afirmativa
false = caso contrário. Detalhe extra que você não consegue verificar e que não contradiz nada não é invenção.
Conhecimento técnico geral não é invenção.

Responda só com JSON: {"correcao": 0, "inventou": false}"""

SCHEMA = {"type": "object", "properties": {"correcao": {"type": "integer", "enum": [0, 1, 2]},
                                           "inventou": {"type": "boolean"}},
          "required": ["correcao", "inventou"], "additionalProperties": False}


def key(qid: str, text: str) -> str:
    return hashlib.sha256(f"{qid}\n{text.strip()}".encode()).hexdigest()[:16]


def dont_know(text: str) -> bool:
    plain = unicodedata.normalize("NFKD", text.strip().lower()).encode("ascii", "ignore").decode()
    return plain.lstrip('*"{ ').startswith("nao sei") and len(text) < 60


def answers() -> list[dict]:
    rows = []
    for model in MODELS:
        path = ROOT / "results" / f"fase2-{model}.jsonl"
        if not path.exists():
            continue
        rows += [r for r in map(json.loads, path.read_text().splitlines()) if "erro" not in r]
    return rows


def judge(q: dict, text: str) -> dict:
    notes = "\n\n".join(f"[nota: {n}]\n{(CORPUS / f'{n}.md').read_text()}" for n in q["notas_origem"])[:NOTES_CHARS]
    head = (f"Categoria: {q['categoria']}\nPergunta: {q['pergunta']}\nGabarito: {q['resposta_esperada']}\n"
            f"Fatos obrigatórios: {json.dumps(q['fatos_obrigatorios'], ensure_ascii=False)}\n"
            f"Notas de referência:\n{notes or '(nenhuma)'}")
    data = post(SERVERS["local"] + "/v1/chat/completions", {
        "messages": [{"role": "system", "content": RUBRIC},
                     {"role": "user", "content": f"{head}\n\nResposta a avaliar:\n{text}"}],
        "temperature": 0, "max_tokens": 60, "cache_prompt": True,
        "chat_template_kwargs": {"enable_thinking": False},
        "response_format": {"type": "json_schema", "json_schema": {"name": "nota", "schema": SCHEMA, "strict": True}}})
    return json.loads(data["choices"][0]["message"]["content"])


def main() -> None:
    out = ROOT / "results" / "juiz.jsonl"
    done = {json.loads(x)["chave"] for x in out.read_text().splitlines()} if out.exists() else set()
    qs = {q["id"]: q for q in questions("avaliacao")}
    pending = {}
    for r in answers():
        k = key(r["id"], r["texto"])
        if k not in done:
            pending[k] = (r["id"], r["texto"])
    items = sorted(pending.items(), key=lambda kv: (kv[1][0], kv[0]))
    if len(sys.argv) > 1:
        items = items[:int(sys.argv[1])]
    print("a julgar:", len(items), flush=True)
    failures = 0
    for i, (k, (qid, text)) in enumerate(items, 1):
        q = qs[qid]
        try:
            if dont_know(text):
                grade = {"correcao": 2 if q["categoria"] == "sem_resposta" else 0, "inventou": False, "por": "regra"}
            else:
                grade = {**judge(q, text), "por": "35b"}
        except Exception as e:
            failures += 1
            print(qid, k, "erro", str(e)[:200], flush=True)
            if failures >= 5:
                sys.exit(4)
            continue
        failures = 0
        with out.open("a") as f:
            f.write(json.dumps({"chave": k, "id": qid, **grade}) + "\n")
        if i % 250 == 0:
            print(i, time.strftime("%H:%M"), flush=True)


if __name__ == "__main__":
    main()
