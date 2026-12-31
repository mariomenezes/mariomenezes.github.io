# RAG: qual busca, e modelo local ou Sonnet

Material dos posts "qual busca recupera melhor" (parte 1) e "modelo local ou Sonnet" (parte 2). Números preliminares:
a amostra humana está pendente.

## O que há aqui

| Pasta | Conteúdo |
|---|---|
| `data/fase1-metricas.jsonl` | métricas de busca por pergunta, método e variante |
| `data/fase2-notas.jsonl` | 3.780 respostas: notas do juiz, tokens e latência, sem o texto |
| `data/perguntas-metadados.jsonl` | categoria e número de notas de origem de cada pergunta |
| `data/*.md`, `data/parametros.json` | relatórios gerados, versões, piloto, concordância, incidente |
| `scripts/` | busca (M2 a M6), geração, juiz, tabelas e figuras |
| `config/agente-bench.md` | prompt de sistema usado em todos os modelos |
| `exemplo/` | três notas e três perguntas fictícias, no formato esperado |

As notas originais, as perguntas e o texto das respostas **não estão aqui**: descrevem uma casa real.

## Refazer as tabelas e figuras

```bash
python3 scripts/tabelas.py                 # sem dependências
python3 scripts/figuras.py /tmp/figuras    # precisa de matplotlib
python3 scripts/midia.py /tmp/videos /tmp/capas    # precisa de Pillow, ffmpeg e uma fonte em FONTE
```

Saída esperada: "M5 busca" com acerto de 50, 56, 77 e 82 para 4B, 9B, 35B e Sonnet.

## Rodar nas suas notas

Precisa de Python 3.12 ou mais novo e do `llama-server` (llama.cpp).

1. Copie `exemplo/` e troque `corpus/` e `questions/avaliacao.jsonl` pelos seus. Escreva as perguntas antes de ver resultados.
2. Suba embeddings e reranker com `--cache-ram 0`. Não use um servidor que já atende outra coisa.
3. Exporte `RAG_ROOT`, `EMBED_URL` e `RERANK_URL` e rode `python3 scripts/fase1.py avaliacao`.
4. Com o modelo a testar em `LLM_URL`:
   `python3 scripts/run.py --set avaliacao --models 9b --methods m0,best,m1,m7,m8 --reps 3 --out fase2-9b`.
5. Com o modelo juiz em `LLM_URL`: `python3 scripts/judge.py`. Depois, `python3 scripts/tabelas.py`.

Confira uma amostra das notas do juiz à mão. O caminho do Sonnet em `run.py` depende de uma configuração do opencode que
não está incluída.
