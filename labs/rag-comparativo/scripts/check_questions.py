#!/usr/bin/env python3
"""Junta questions/grupo-*.jsonl em avaliacao.jsonl e ajuste.jsonl e valida o gabarito."""
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EXPECTED = {"fato_unica": 20, "varias_notas": 20, "mudou_no_tempo": 15, "sem_resposta": 15, "geral_raciocinio": 20}
FIELDS = {"id", "conjunto", "categoria", "pergunta", "resposta_esperada", "fatos_obrigatorios", "notas_origem"}


def main() -> int:
    notes = {str(p.relative_to(ROOT / "corpus").with_suffix("")) for p in (ROOT / "corpus").rglob("*.md")}
    sources = sorted((ROOT / "questions").glob("grupo-*.jsonl"))
    files = sources or [ROOT / "questions" / f"{n}.jsonl" for n in ("avaliacao", "ajuste")]
    rows = [json.loads(line) for f in files for line in f.read_text().splitlines() if line.strip()]
    errors = []
    for r in rows:
        i = r.get("id", "?")
        if set(r) != FIELDS:
            errors.append(f"{i}: campos {sorted(set(r) ^ FIELDS)}")
            continue
        errors += [f"{i}: nota inexistente {n}" for n in r["notas_origem"] if n not in notes]
        cat, src, facts = r["categoria"], r["notas_origem"], r["fatos_obrigatorios"]
        if cat == "sem_resposta" and (src or facts):
            errors.append(f"{i}: sem_resposta com notas ou fatos")
        if cat != "sem_resposta" and not facts:
            errors.append(f"{i}: sem fatos obrigatorios")
        if cat == "fato_unica" and len(src) != 1:
            errors.append(f"{i}: fato_unica com {len(src)} notas")
        if cat in ("varias_notas", "mudou_no_tempo") and len(src) < 2:
            errors.append(f"{i}: {cat} com menos de 2 notas")
    for key in ("id", "pergunta"):
        errors += [f"{key} repetido: {v}" for v, n in Counter(r.get(key) for r in rows).items() if n > 1]
    final = [r for r in rows if r.get("conjunto") == "avaliacao"]
    tune = [r for r in rows if r.get("conjunto") == "ajuste"]
    counts = Counter(r["categoria"] for r in final)
    if dict(counts) != EXPECTED:
        errors.append(f"contagem avaliacao {dict(counts)}")
    if len(tune) != 10:
        errors.append(f"ajuste tem {len(tune)}")
    for e in errors:
        print(e)
    print(f"avaliacao={len(final)} ajuste={len(tune)} erros={len(errors)}", dict(counts))
    if not errors and sources:
        for name, subset in (("avaliacao", final), ("ajuste", tune)):
            text = "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in subset)
            (ROOT / "questions" / f"{name}.jsonl").write_text(text)
        for f in sources:
            f.unlink()
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
