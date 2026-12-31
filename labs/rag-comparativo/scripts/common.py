"""Configuracao e chamadas HTTP. Os enderecos vem de variaveis de ambiente; RAG_ROOT aponta para a pasta com
corpus/, questions/ e results/."""
import json
import os
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(os.environ.get("RAG_ROOT", Path(__file__).resolve().parent.parent))
CORPUS = ROOT / "corpus"
SERVERS = {"embed": os.environ.get("EMBED_URL", "http://127.0.0.1:8084"),
           "rerank": os.environ.get("RERANK_URL", "http://127.0.0.1:8085"),
           "local": os.environ.get("LLM_URL", "http://127.0.0.1:8099"),
           "xtx": os.environ.get("LLM_URL", "http://127.0.0.1:8099")}
(ROOT / "cache").mkdir(exist_ok=True)
(ROOT / "results").mkdir(exist_ok=True)


def post(url: str, body: dict, key: str | None = None, timeout: int = 900, tries: int = 3) -> dict:
    headers = {"Content-Type": "application/json"}
    if key:
        headers["Authorization"] = f"Bearer {key}"
    req = urllib.request.Request(url, json.dumps(body).encode(), headers)
    for attempt in range(tries):
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return json.load(r)
        except (urllib.error.URLError, TimeoutError, ConnectionError):
            if attempt == tries - 1:
                raise
            time.sleep(5 * (attempt + 1))


def questions(name: str) -> list[dict]:
    return [json.loads(x) for x in (ROOT / "questions" / f"{name}.jsonl").read_text().splitlines() if x]
