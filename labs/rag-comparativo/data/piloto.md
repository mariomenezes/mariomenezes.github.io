# Piloto (10 perguntas de ajuste; M1 só em 2)

Chamadas: 168, erros: 0.

| Modelo | Método | n | latência média (s) | entrada média | saída média | h para 90x1 | entrada 90x1 (mi) |
|---|---|---|---|---|---|---|---|
| 4b | m0 | 10 | 0.6 | 112 | 44 | 0.02 | 0.01 |
| 4b | best | 10 | 1.8 | 2946 | 104 | 0.04 | 0.27 |
| 4b | m1 | 2 | 57.5 | 115003 | 264 | 1.44 | 10.35 |
| 4b | m7 | 10 | 4.9 | 13972 | 100 | 0.12 | 1.26 |
| 4b | m8 | 10 | 2.7 | 6610 | 112 | 0.07 | 0.59 |
| 9b | m0 | 10 | 0.6 | 112 | 33 | 0.02 | 0.01 |
| 9b | best | 10 | 2.3 | 2946 | 94 | 0.06 | 0.27 |
| 9b | m1 | 2 | 77.8 | 115003 | 485 | 1.95 | 10.35 |
| 9b | m7 | 10 | 8.4 | 15721 | 139 | 0.21 | 1.41 |
| 9b | m8 | 10 | 3.7 | 6610 | 94 | 0.09 | 0.59 |
| 35b | m0 | 10 | 1.6 | 123 | 89 | 0.04 | 0.01 |
| 35b | best | 10 | 4.1 | 2957 | 199 | 0.10 | 0.27 |
| 35b | m1 | 2 | 81.6 | 115014 | 290 | 2.04 | 10.35 |
| 35b | m7 | 10 | 13.5 | 19927 | 257 | 0.34 | 1.79 |
| 35b | m8 | 10 | 5.6 | 6621 | 178 | 0.14 | 0.60 |
| sonnet | m0 | 10 | 1.1 | 498 | 155 | 0.03 | 0.04 |
| sonnet | best | 10 | 2.4 | 4547 | 357 | 0.06 | 0.41 |
| sonnet | m1 | 2 | 2.3 | 165636 | 392 | 0.06 | 14.91 |
| sonnet | m7 | 10 | 3.5 | 18506 | 517 | 0.09 | 1.67 |
| sonnet | m8 | 10 | 2.3 | 9849 | 352 | 0.06 | 0.89 |

## Projeção por modelo

| Modelo | 1 repetição: h / entrada (mi) / saída (mi) | 3 repetições |
|---|---|---|
| 4b | 1.7 h / 12.5 / 0.06 | 5.1 h / 37.4 / 0.17 |
| 9b | 2.3 h / 12.6 / 0.08 | 7.0 h / 37.9 / 0.23 |
| 35b | 2.7 h / 13.0 / 0.09 | 8.0 h / 39.1 / 0.27 |
| sonnet | 0.3 h / 17.9 / 0.16 | 0.9 h / 53.7 / 0.48 |

M1: 55 notas, 114885 tokens (tokenizador do 35B); 23 notas fora. 22 de 73 perguntas com nota de origem têm ao menos uma nota fora do M1.
Latência local sem cache de prompt. A do Sonnet é o tempo de geração informado pelo opencode, sem a partida do processo: não comparar com a local.
