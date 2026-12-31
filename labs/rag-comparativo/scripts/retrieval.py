"""Recuperacao: M2 (BM25), M3 (vetorial), M4 (RRF), M5 (M4 + reranker), M6 (M5 + wikilinks).

Trechos como em producao: frontmatter removido, por secao, 1000 caracteres com 150 de sobreposicao.
"""
import array
import hashlib
import json
import math
import re
import time
import unicodedata
from collections import Counter

from common import CORPUS, ROOT, SERVERS, post

CHUNK, OVERLAP = 1000, 150
CANDIDATES, RERANK_POOL, RRF_K = 50, 30, 60
WIKI = re.compile(r"\[\[([^\]|#\n]+)(?:#[^\]|]*)?(?:\|[^\]]*)?\]\]")


def note_body(text: str) -> str:
    if text.startswith("---\n"):
        return text[4:].partition("\n---\n")[2]
    return text


def split(body: str) -> list[str]:
    sections, current = [], []
    for line in body.splitlines():
        if line.startswith("#") and current:
            sections.append("\n".join(current))
            current = []
        current.append(line)
    sections.append("\n".join(current))
    out = []
    for section in (s.strip() for s in sections):
        i = 0
        while i < len(section):
            out.append(section[i:i + CHUNK])
            if i + CHUNK >= len(section):
                break
            i += CHUNK - OVERLAP
    return out


def tokens(text: str) -> list[str]:
    plain = unicodedata.normalize("NFKD", text.lower()).encode("ascii", "ignore").decode()
    return re.findall(r"[a-z0-9]+", plain)


class Index:
    def __init__(self) -> None:
        self.notes = {str(p.relative_to(CORPUS).with_suffix("")): p.read_text() for p in sorted(CORPUS.rglob("*.md"))}
        self.chunks = [(n, c) for n, t in self.notes.items() for c in split(note_body(t))]
        started = time.time()
        self._build_bm25()
        self.prep = {"trechos": len(self.chunks), "bm25_s": round(time.time() - started, 2)}
        self._vectors = None
        self._build_links()

    def _build_bm25(self) -> None:
        self.tf = [Counter(tokens(c)) for _, c in self.chunks]
        self.length = [sum(t.values()) for t in self.tf]
        self.avg = sum(self.length) / len(self.length)
        df = Counter(w for t in self.tf for w in t)
        n = len(self.tf)
        self.idf = {w: math.log(1 + (n - d + 0.5) / (d + 0.5)) for w, d in df.items()}

    def _embed(self, texts: list[str]) -> list[list[float]]:
        data = post(SERVERS["embed"] + "/v1/embeddings", {"input": texts})["data"]
        out = []
        for item in sorted(data, key=lambda d: d["index"]):
            v = item["embedding"]
            norm = math.sqrt(sum(x * x for x in v)) or 1.0
            out.append([x / norm for x in v])
        return out

    @property
    def vectors(self) -> list:
        if self._vectors is None:
            self._load_vectors()
        return self._vectors

    def _load_vectors(self) -> None:
        digest = hashlib.sha256(json.dumps(self.chunks).encode()).hexdigest()[:16]
        cache = ROOT / "cache" / f"vectors-{digest}.bin"
        meta = cache.with_suffix(".json")
        if not cache.exists():
            started, flat = time.time(), array.array("f")
            for i in range(0, len(self.chunks), 8):
                for v in self._embed([c for _, c in self.chunks[i:i + 8]]):
                    flat.extend(v)
            cache.write_bytes(flat.tobytes())
            meta.write_text(json.dumps({"embed_s": round(time.time() - started, 1), "dim": len(flat) // len(self.chunks)}))
        flat = array.array("f", cache.read_bytes())
        self.prep.update(json.loads(meta.read_text()))
        dim = self.prep["dim"]
        self._vectors = [flat[i * dim:(i + 1) * dim] for i in range(len(self.chunks))]

    def _build_links(self) -> None:
        stems = {n.rsplit("/", 1)[-1]: n for n in self.notes}
        self.links: dict[str, set[str]] = {n: set() for n in self.notes}
        for name, text in self.notes.items():
            for target in WIKI.findall(text):
                other = stems.get(target.strip().rsplit("/", 1)[-1].removesuffix(".md"))
                if other and other != name:
                    self.links[name].add(other)
                    self.links[other].add(name)

    def bm25(self, query: str, k1: float = 1.5, b: float = 0.75) -> list[int]:
        words = set(tokens(query))
        scores = []
        for i, tf in enumerate(self.tf):
            s = sum(self.idf[w] * tf[w] * (k1 + 1) / (tf[w] + k1 * (1 - b + b * self.length[i] / self.avg))
                    for w in words if w in tf)
            if s:
                scores.append((s, i))
        return [i for _, i in sorted(scores, reverse=True)[:CANDIDATES]]

    def vector(self, query: str) -> list[int]:
        q = self._embed([query])[0]
        scores = [(math.sumprod(q, v), i) for i, v in enumerate(self.vectors)]
        return [i for _, i in sorted(scores, reverse=True)[:CANDIDATES]]

    def rrf(self, *rankings: list[int]) -> list[int]:
        score: dict[int, float] = {}
        for ranking in rankings:
            for rank, i in enumerate(ranking, 1):
                score[i] = score.get(i, 0) + 1 / (RRF_K + rank)
        return sorted(score, key=lambda i: (-score[i], i))

    def rerank(self, query: str, ids: list[int]) -> list[int]:
        docs = [self.chunks[i][1] for i in ids]
        results = post(SERVERS["rerank"] + "/v1/rerank", {"query": query, "documents": docs})["results"]
        return [ids[r["index"]] for r in sorted(results, key=lambda r: -r["relevance_score"])]

    def search(self, method: str, query: str) -> list[int]:
        if method == "m2":
            return self.bm25(query)
        if method == "m3":
            return self.vector(query)
        fused = self.rrf(self.bm25(query), self.vector(query))
        if method == "m4":
            return fused
        best = self.rerank(query, fused[:RERANK_POOL])
        if method == "m5":
            return best
        seeds = {self.chunks[i][0] for i in best[:5]}
        linked = set().union(*(self.links[n] for n in seeds)) - seeds
        extra = [i for i, (n, _) in enumerate(self.chunks) if n in linked]
        q = self._embed([query])[0]
        extra = sorted(extra, key=lambda i: -math.sumprod(q, self.vectors[i]))[:15]
        pool = list(dict.fromkeys(fused[:RERANK_POOL] + extra))
        return self.rerank(query, pool)

    def one_per_note(self, ids: list[int]) -> list[int]:
        seen: set[str] = set()
        return [i for i in ids if not (self.chunks[i][0] in seen or seen.add(self.chunks[i][0]))]

    def context(self, ids: list[int]) -> str:
        return "\n\n".join(f"[nota: {self.chunks[i][0]}]\n{self.chunks[i][1]}" for i in ids)
