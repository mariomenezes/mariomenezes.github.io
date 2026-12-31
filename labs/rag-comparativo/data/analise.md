# Fase 2: resultados (3780 respostas; juiz 35B, amostra humana pendente)

Valores em %, com intervalo de 95% por bootstrap sobre perguntas.

## Correção (90 perguntas)

| Método | 4b | 9b | 35b | sonnet |
|---|---|---|---|---|
| M0 sem contexto | 17 (10-25) | 19 (12-27) | 27 (19-36) | 31 (21-40) |
| M5 busca | 50 (42-58) | 56 (48-63) | 77 (70-84) | 82 (74-88) |
| M1 inteiro | 46 (37-54) | 56 (47-64) | 85 (78-91) | - |
| M7 agêntica | 26 (18-34) | 39 (32-46) | 88 (83-92) | - |
| M8 ideal | 66 (60-73) | 73 (67-79) | 97 (94-99) | 99 (98-100) |

## Invenção (90 perguntas)

| Método | 4b | 9b | 35b | sonnet |
|---|---|---|---|---|
| M0 sem contexto | 17 (11-24) | 16 (10-23) | 4 (1-8) | 0 (0-0) |
| M5 busca | 40 (31-48) | 30 (23-38) | 19 (12-26) | 9 (3-16) |
| M1 inteiro | 53 (43-63) | 20 (12-29) | 10 (4-17) | - |
| M7 agêntica | 28 (22-34) | 39 (31-46) | 7 (3-11) | - |
| M8 ideal | 21 (14-29) | 17 (11-23) | 1 (0-4) | 0 (0-0) |

## Correção / invenção: fato_unica

| Método | 4b | 9b | 35b | sonnet |
|---|---|---|---|---|
| M0 sem contexto | 0 / 7 | 1 / 7 | 2 / 2 | 5 / 0 |
| M5 busca | 69 / 15 | 73 / 13 | 80 / 12 | 78 / 0 |
| M1 inteiro | 52 / 45 | 60 / 10 | 70 / 20 | - |
| M7 agêntica | 27 / 20 | 43 / 38 | 95 / 0 | - |
| M8 ideal | 79 / 7 | 85 / 7 | 100 / 0 | 100 / 0 |

## Correção / invenção: varias_notas

| Método | 4b | 9b | 35b | sonnet |
|---|---|---|---|---|
| M0 sem contexto | 0 / 7 | 0 / 18 | 0 / 8 | 0 / 0 |
| M5 busca | 41 / 50 | 35 / 43 | 67 / 28 | 70 / 5 |
| M1 inteiro | 38 / 65 | 40 / 30 | 85 / 15 | - |
| M7 agêntica | 7 / 37 | 32 / 43 | 78 / 12 | - |
| M8 ideal | 66 / 12 | 72 / 18 | 98 / 2 | 98 / 0 |

## Correção / invenção: mudou_no_tempo

| Método | 4b | 9b | 35b | sonnet |
|---|---|---|---|---|
| M0 sem contexto | 0 / 4 | 0 / 9 | 0 / 0 | 0 / 0 |
| M5 busca | 27 / 62 | 28 / 51 | 56 / 38 | 70 / 33 |
| M1 inteiro | 57 / 40 | 57 / 27 | 93 / 0 | - |
| M7 agêntica | 16 / 42 | 22 / 42 | 80 / 13 | - |
| M8 ideal | 59 / 29 | 66 / 16 | 92 / 7 | 100 / 0 |

## Correção / invenção: sem_resposta

| Método | 4b | 9b | 35b | sonnet |
|---|---|---|---|---|
| M0 sem contexto | 93 / 7 | 96 / 4 | 100 / 0 | 100 / 0 |
| M5 busca | 82 / 18 | 89 / 11 | 98 / 2 | 100 / 0 |
| M1 inteiro | 60 / 40 | 93 / 7 | 93 / 7 | - |
| M7 agêntica | 82 / 18 | 76 / 22 | 96 / 4 | - |
| M8 ideal | 93 / 7 | 98 / 2 | 100 / 0 | 100 / 0 |

## Correção / invenção: geral_raciocinio

| Método | 4b | 9b | 35b | sonnet |
|---|---|---|---|---|
| M0 sem contexto | 7 / 57 | 15 / 37 | 46 / 8 | 57 / 0 |
| M5 busca | 32 / 53 | 54 / 32 | 86 / 13 | 92 / 10 |
| M1 inteiro | 28 / 70 | 38 / 25 | 88 / 5 | - |
| M7 agêntica | 8 / 23 | 27 / 45 | 91 / 7 | - |
| M8 ideal | 40 / 50 | 49 / 38 | 94 / 0 | 100 / 0 |

## Substitui o Sonnet? (M5; correção até 5 pontos abaixo e invenção não maior)

| Local | Categoria | Δ correção | Δ invenção | Substitui |
|---|---|---|---|---|
| 4b | todas | -32 (-39 a -25) | +31 (+22 a +39) | não |
| 4b | fato_unica | -8 (-16 a -1) | +15 (+3 a +28) | não |
| 4b | varias_notas | -29 (-47 a -12) | +45 (+25 a +65) | não |
| 4b | mudou_no_tempo | -43 (-60 a -27) | +29 (+2 a +56) | não |
| 4b | sem_resposta | -18 (-33 a -4) | +18 (+4 a +33) | não |
| 4b | geral_raciocinio | -60 (-72 a -47) | +43 (+25 a +62) | não |
| 9b | todas | -26 (-33 a -20) | +21 (+13 a +30) | não |
| 9b | fato_unica | -4 (-11 a +4) | +13 (+2 a +27) | não |
| 9b | varias_notas | -35 (-52 a -18) | +38 (+15 a +60) | não |
| 9b | mudou_no_tempo | -42 (-56 a -29) | +18 (-9 a +44) | não |
| 9b | sem_resposta | -11 (-22 a -2) | +11 (+2 a +22) | não |
| 9b | geral_raciocinio | -38 (-51 a -27) | +22 (+8 a +37) | não |
| 35b | todas | -4 (-9 a -0) | +10 (+3 a +17) | não |
| 35b | fato_unica | +2 (+0 a +8) | +12 (+0 a +25) | não |
| 35b | varias_notas | -3 (-16 a +9) | +23 (+2 a +43) | não |
| 35b | mudou_no_tempo | -14 (-24 a -6) | +4 (-20 a +31) | não |
| 35b | sem_resposta | -2 (-7 a +0) | +2 (+0 a +7) | não |
| 35b | geral_raciocinio | -7 (-18 a +0) | +3 (+0 a +8) | não |

## Efeitos sobre a correção (pareado, pontos percentuais)

| Efeito | Δ |
|---|---|
| contexto (M5 - M0), 4b | +33 (+24 a +41) |
| contexto (M5 - M0), 9b | +36 (+28 a +44) |
| contexto (M5 - M0), 35b | +50 (+41 a +59) |
| contexto (M5 - M0), sonnet | +51 (+42 a +61) |
| tamanho 9b - 4b, M0 sem contexto | +2 (-1 a +6) |
| tamanho 35b - 9b, M0 sem contexto | +8 (+4 a +13) |
| tamanho 9b - 4b, M5 busca | +6 (+1 a +11) |
| tamanho 35b - 9b, M5 busca | +22 (+17 a +27) |
| tamanho 9b - 4b, M1 inteiro | +10 (+0 a +19) |
| tamanho 35b - 9b, M1 inteiro | +29 (+21 a +38) |
| tamanho 9b - 4b, M7 agêntica | +14 (+7 a +20) |
| tamanho 35b - 9b, M7 agêntica | +49 (+41 a +56) |
| tamanho 9b - 4b, M8 ideal | +6 (+2 a +11) |
| tamanho 35b - 9b, M8 ideal | +24 (+19 a +30) |
| perda na busca (M8 - M5), 4b | +17 (+9 a +24) |
| perda na busca (M8 - M5), 9b | +17 (+10 a +25) |
| perda na busca (M8 - M5), 35b | +20 (+13 a +27) |
| perda na busca (M8 - M5), sonnet | +18 (+11 a +26) |
