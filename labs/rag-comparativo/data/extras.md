# Números complementares

Valores em %, intervalo de 95% por bootstrap sobre perguntas.

## Fase 1: diferenças pareadas, um trecho por nota (pontos)

| Par | hit@1 | mrr | recall@5 | recall@10 |
|---|---|---|---|---|
| m3 - m2 | +13.7 (+0.0 a +26.0) | +11.9 (+2.1 a +21.6) | +15.1 (+4.9 a +24.9) | +7.4 (-2.5 a +17.6) |
| m4 - m2 | +11.0 (+1.4 a +21.9) | +9.6 (+1.8 a +16.9) | +8.2 (+0.1 a +16.4) | +10.7 (+3.7 a +18.5) |
| m5 - m2 | +24.7 (+12.3 a +37.0) | +20.6 (+12.1 a +29.4) | +17.6 (+9.2 a +26.6) | +14.8 (+8.2 a +22.4) |
| m4 - m3 | -2.7 (-15.1 a +9.6) | -2.4 (-11.0 a +5.9) | -6.8 (-15.3 a +1.6) | +3.3 (-4.9 a +11.4) |
| m5 - m3 | +11.0 (-2.7 a +23.3) | +8.6 (+0.1 a +17.3) | +2.5 (-5.7 a +10.5) | +7.4 (+0.2 a +14.4) |
| m5 - m4 | +13.7 (+1.4 a +26.0) | +11.0 (+2.4 a +19.8) | +9.4 (+1.1 a +17.8) | +4.1 (-0.2 a +9.1) |
| m6 - m5 | +0.0 (+0.0 a +0.0) | +0.5 (-0.2 a +1.6) | +0.5 (-1.6 a +2.5) | -0.2 (-4.1 a +3.4) |

## Fase 1: um trecho por nota menos todos os trechos (pontos)

| Método | recall@5 | recall@10 |
|---|---|---|
| m2 | +2.1 (+0.0 a +4.8) | +3.9 (+0.7 a +7.8) |
| m3 | +4.7 (+1.8 a +8.1) | +3.4 (+1.1 a +6.2) |
| m4 | +2.5 (+0.0 a +6.2) | +7.8 (+3.9 a +12.3) |
| m5 | +4.8 (+1.6 a +8.4) | +6.8 (+2.7 a +11.9) |
| m6 | +4.6 (+1.4 a +8.2) | +5.5 (+2.1 a +9.6) |

## Fase 1: recall@10 por categoria, um trecho por nota (%)

| Categoria | n | m2 | m3 | m4 | m5 | m6 |
|---|---|---|---|---|---|---|
| fato_unica | 20 | 75 (55-95) | 95 (85-100) | 90 (75-100) | 95 (85-100) | 95 (85-100) |
| varias_notas | 20 | 60 (45-74) | 78 (63-92) | 78 (64-91) | 82 (69-94) | 80 (66-92) |
| mudou_no_tempo | 15 | 81 (64-94) | 78 (61-92) | 91 (81-100) | 86 (74-94) | 91 (81-100) |
| geral_raciocinio | 18 | 83 (67-97) | 73 (55-89) | 81 (67-94) | 93 (84-100) | 90 (76-100) |

## correcao: 90 perguntas

| Método | 4b | 9b | 35b | sonnet |
|---|---|---|---|---|
| M0 sem contexto | 17 (10-25) | 19 (12-27) | 27 (19-36) | 31 (21-40) |
| M5 busca | 50 (42-58) | 56 (48-63) | 77 (70-84) | 82 (74-88) |
| M1 inteiro | 46 (37-54) | 56 (47-64) | 85 (78-91) | - |
| M7 agêntica | 26 (18-34) | 39 (32-46) | 88 (83-92) | - |
| M8 ideal | 66 (60-73) | 73 (67-79) | 97 (94-99) | 99 (98-100) |

## inventou: 90 perguntas

| Método | 4b | 9b | 35b | sonnet |
|---|---|---|---|---|
| M0 sem contexto | 17 (11-24) | 16 (10-23) | 4 (1-8) | 0 (0-0) |
| M5 busca | 40 (31-48) | 30 (23-38) | 19 (12-26) | 9 (3-16) |
| M1 inteiro | 53 (43-63) | 20 (12-29) | 10 (4-17) | - |
| M7 agêntica | 28 (22-34) | 39 (31-46) | 7 (3-11) | - |
| M8 ideal | 21 (14-29) | 17 (11-23) | 1 (0-4) | 0 (0-0) |

## Pares: 90 perguntas (pontos)

| Par | correção | invenção |
|---|---|---|
| 4b com busca - 35b sem contexto | +22.6 (+12.6 a +32.8) | +35.6 (+27.0 a +44.1) |
| 4b com busca - sonnet sem contexto | +19.3 (+8.7 a +30.0) | +39.6 (+31.5 a +47.8) |
| 9b com busca - 35b sem contexto | +28.3 (+19.8 a +37.4) | +25.9 (+18.1 a +34.1) |
| 9b com busca - sonnet sem contexto | +25.0 (+15.9 a +34.1) | +30.0 (+22.6 a +37.8) |
| 35b com busca - sonnet sem contexto | +46.7 (+37.4 a +55.7) | +18.5 (+11.9 a +26.3) |
| 4b: M7 agêntica - M5 busca | -24.3 (-32.8 a -15.6) | -11.9 (-21.5 a -2.2) |
| 4b: M1 inteiro - M5 busca | -4.3 (-14.1 a +5.7) | +13.7 (+1.9 a +25.2) |
| 4b: M1 inteiro - M7 agêntica | +20.0 (+9.6 a +30.7) | +25.6 (+14.1 a +36.3) |
| 9b: M7 agêntica - M5 busca | -16.5 (-24.8 a -8.0) | +8.9 (-0.7 a +18.1) |
| 9b: M1 inteiro - M5 busca | +0.0 (-9.1 a +9.4) | -10.0 (-20.0 a -0.4) |
| 9b: M1 inteiro - M7 agêntica | +16.5 (+7.2 a +25.9) | -18.9 (-28.5 a -8.5) |
| 35b: M7 agêntica - M5 busca | +10.7 (+3.5 a +18.1) | -11.5 (-18.9 a -4.4) |
| 35b: M1 inteiro - M5 busca | +7.8 (-2.0 a +17.6) | -8.5 (-18.5 a +0.7) |
| 35b: M1 inteiro - M7 agêntica | -3.0 (-10.9 a +5.2) | +3.0 (-4.4 a +10.4) |
| 4b - sonnet, M8 | -33.0 (-39.8 a -26.3) | +21.1 (+14.4 a +28.5) |
| 4b M7 - sonnet M5 | -56.1 (-65.0 a -46.7) | +18.9 (+11.1 a +27.0) |
| 9b - sonnet, M8 | -26.5 (-32.6 a -20.9) | +17.0 (+11.5 a +22.6) |
| 9b M7 - sonnet M5 | -42.6 (-51.3 a -33.3) | +30.0 (+20.4 a +38.9) |
| 35b - sonnet, M8 | -2.4 (-5.4 a +0.0) | +1.5 (+0.0 a +4.4) |
| 35b M7 - sonnet M5 | +6.3 (-1.7 a +14.4) | -1.9 (-8.5 a +4.1) |

## correcao: 75 perguntas, sem a categoria sem_resposta

| Método | 4b | 9b | 35b | sonnet |
|---|---|---|---|---|
| M0 sem contexto | 2 (0-4) | 4 (1-8) | 13 (6-20) | 17 (9-25) |
| M5 busca | 43 (35-51) | 49 (41-57) | 73 (65-81) | 78 (69-86) |
| M1 inteiro | 43 (34-52) | 48 (39-57) | 83 (75-91) | - |
| M7 agêntica | 14 (9-21) | 32 (25-39) | 86 (80-92) | - |
| M8 ideal | 61 (54-69) | 68 (61-74) | 96 (93-99) | 99 (98-100) |

## inventou: 75 perguntas, sem a categoria sem_resposta

| Método | 4b | 9b | 35b | sonnet |
|---|---|---|---|---|
| M0 sem contexto | 20 (12-27) | 18 (11-26) | 5 (1-9) | 0 (0-0) |
| M5 busca | 44 (36-53) | 34 (25-43) | 22 (14-31) | 11 (4-19) |
| M1 inteiro | 56 (45-67) | 23 (13-32) | 11 (4-17) | - |
| M7 agêntica | 30 (23-36) | 42 (34-50) | 8 (4-13) | - |
| M8 ideal | 24 (16-32) | 20 (14-26) | 2 (0-5) | 0 (0-0) |

## Pares: 75 perguntas, sem a categoria sem_resposta (pontos)

| Par | correção | invenção |
|---|---|---|
| 4b com busca - 35b sem contexto | +30.7 (+19.8 a +41.3) | +39.1 (+29.8 a +48.4) |
| 4b com busca - sonnet sem contexto | +26.7 (+15.1 a +38.4) | +44.0 (+35.6 a +52.9) |
| 9b com busca - 35b sem contexto | +36.2 (+26.9 a +45.3) | +28.9 (+19.1 a +38.2) |
| 9b com busca - sonnet sem contexto | +32.2 (+22.2 a +41.8) | +33.8 (+25.3 a +42.7) |
| 35b com busca - sonnet sem contexto | +56.4 (+47.1 a +66.0) | +21.8 (+13.8 a +30.7) |
| 4b: M7 agêntica - M5 busca | -29.1 (-38.0 a -20.2) | -14.2 (-25.3 a -4.0) |
| 4b: M1 inteiro - M5 busca | -0.7 (-11.3 a +10.9) | +12.0 (-2.2 a +24.9) |
| 4b: M1 inteiro - M7 agêntica | +28.4 (+19.1 a +38.4) | +26.2 (+14.2 a +37.8) |
| 9b: M7 agêntica - M5 busca | -17.1 (-26.0 a -7.6) | +8.4 (-2.2 a +19.1) |
| 9b: M1 inteiro - M5 busca | -0.9 (-11.8 a +10.2) | -11.1 (-22.7 a +0.4) |
| 9b: M1 inteiro - M7 agêntica | +16.2 (+6.0 a +26.4) | -19.6 (-30.2 a -8.4) |
| 35b: M7 agêntica - M5 busca | +13.3 (+4.9 a +22.2) | -14.2 (-23.1 a -5.8) |
| 35b: M1 inteiro - M5 busca | +10.2 (-0.7 a +21.3) | -11.1 (-22.7 a -0.4) |
| 35b: M1 inteiro - M7 agêntica | -3.1 (-12.9 a +6.4) | +3.1 (-5.3 a +12.0) |
| 4b - sonnet, M8 | -38.2 (-45.8 a -30.7) | +24.0 (+15.6 a +32.4) |
| 4b M7 - sonnet M5 | -63.8 (-73.1 a -53.3) | +19.1 (+9.8 a +28.0) |
| 9b - sonnet, M8 | -31.3 (-38.2 a -25.1) | +20.0 (+13.8 a +26.2) |
| 9b M7 - sonnet M5 | -46.2 (-55.8 a -36.0) | +31.6 (+20.9 a +41.8) |
| 35b - sonnet, M8 | -2.9 (-6.2 a +0.0) | +1.8 (+0.0 a +5.3) |
| 35b M7 - sonnet M5 | +8.4 (-0.9 a +18.7) | -3.1 (-11.1 a +4.0) |

## Contexto x tamanho por categoria (correção, pontos)

| Categoria | Par | Δ |
|---|---|---|
| fato_unica | 4b com busca - 35b sem contexto | +67.5 (+51.7 a +82.5) |
| fato_unica | 4b com busca - sonnet sem contexto | +64.2 (+46.7 a +80.8) |
| fato_unica | 9b com busca - 35b sem contexto | +71.7 (+55.8 a +86.7) |
| fato_unica | 9b com busca - sonnet sem contexto | +68.3 (+50.0 a +85.0) |
| varias_notas | 4b com busca - 35b sem contexto | +40.8 (+26.7 a +56.7) |
| varias_notas | 4b com busca - sonnet sem contexto | +40.8 (+26.7 a +56.7) |
| varias_notas | 9b com busca - 35b sem contexto | +35.0 (+21.7 a +49.2) |
| varias_notas | 9b com busca - sonnet sem contexto | +35.0 (+21.7 a +49.2) |
| mudou_no_tempo | 4b com busca - 35b sem contexto | +26.7 (+14.4 a +38.9) |
| mudou_no_tempo | 4b com busca - sonnet sem contexto | +26.7 (+14.4 a +38.9) |
| mudou_no_tempo | 9b com busca - 35b sem contexto | +27.8 (+15.6 a +41.1) |
| mudou_no_tempo | 9b com busca - sonnet sem contexto | +27.8 (+15.6 a +41.1) |
| sem_resposta | 4b com busca - 35b sem contexto | -17.8 (-33.3 a -4.4) |
| sem_resposta | 4b com busca - sonnet sem contexto | -17.8 (-33.3 a -4.4) |
| sem_resposta | 9b com busca - 35b sem contexto | -11.1 (-22.2 a -2.2) |
| sem_resposta | 9b com busca - sonnet sem contexto | -11.1 (-22.2 a -2.2) |
| geral_raciocinio | 4b com busca - 35b sem contexto | -13.3 (-35.0 a +9.2) |
| geral_raciocinio | 4b com busca - sonnet sem contexto | -25.0 (-49.2 a -1.7) |
| geral_raciocinio | 9b com busca - 35b sem contexto | +8.3 (-7.5 a +26.7) |
| geral_raciocinio | 9b com busca - sonnet sem contexto | -3.3 (-23.3 a +15.8) |

## Latência e tokens da fase 2

| Modelo | Método | n | p50 (s) | p95 (s) | entrada média | saída média | chamadas |
|---|---|---|---|---|---|---|---|
| 4b | M0 sem contexto | 270 | 0.3 | 1.9 | 118 | 48 | - |
| 4b | M5 busca | 270 | 1.8 | 3.7 | 2965 | 132 | - |
| 4b | M1 inteiro | 90 | 58.5 | 65.8 | 115007 | 305 | - |
| 4b | M7 agêntica | 270 | 3.6 | 15.1 | 12825 | 136 | 2.7 |
| 4b | M8 ideal | 270 | 2.3 | 7.2 | 6178 | 147 | - |
| 9b | M0 sem contexto | 270 | 0.4 | 2.5 | 118 | 35 | - |
| 9b | M5 busca | 270 | 2.4 | 4.7 | 2965 | 115 | - |
| 9b | M1 inteiro | 90 | 72.5 | 77.9 | 115007 | 185 | - |
| 9b | M7 agêntica | 270 | 7.0 | 25.4 | 16517 | 178 | 3.5 |
| 9b | M8 ideal | 270 | 3.1 | 10.6 | 6178 | 144 | - |
| 35b | M0 sem contexto | 270 | 1.1 | 6.1 | 129 | 122 | - |
| 35b | M5 busca | 270 | 4.5 | 7.8 | 2976 | 245 | - |
| 35b | M1 inteiro | 90 | 80.4 | 85.3 | 115018 | 291 | - |
| 35b | M7 agêntica | 270 | 16.2 | 55.5 | 36692 | 353 | 5.2 |
| 35b | M8 ideal | 270 | 5.3 | 13.8 | 6189 | 253 | - |
| sonnet | M0 sem contexto | 90 | 1.4 | 5.5 | 513 | 295 | - |
| sonnet | M5 busca | 90 | 3.3 | 7.7 | 4553 | 559 | - |
| sonnet | M8 ideal | 90 | 3.0 | 6.9 | 9229 | 529 | - |

## Interação: diferença entre os ganhos com busca (M5 - M0, correção, pontos)

| Par | Δ |
|---|---|
| ganho 9b - ganho 4b | +3.3 (-1.9 a +8.7) |
| ganho 35b - ganho 4b | +17.2 (+10.4 a +23.7) |
| ganho 35b - ganho 9b | +13.9 (+7.6 a +20.4) |
| ganho sonnet - ganho 35b | +1.1 (-3.9 a +6.1) |

## M7: uso das ferramentas na fase 2

| Modelo | respostas | sem nenhuma chamada | no limite de 10 |
|---|---|---|---|
| 4b | 270 | 34 | 7 |
| 9b | 270 | 1 | 2 |
| 35b | 270 | 1 | 40 |

## M7 no piloto: perguntas respondidas sem nenhuma chamada

| Instrução | 4b | 9b | 35b | sonnet |
|---|---|---|---|---|
| instrução original | 8 de 10 | 1 de 10 | 0 de 10 | 1 de 10 |
| exigindo consulta | 2 de 10 | 0 de 10 | 0 de 10 | 1 de 10 |

## M1: perguntas com nota cortada (22) e com todas as notas (51), correção

| Grupo | 4b | 9b | 35b |
|---|---|---|---|
| cortada | 23 (9-39) | 30 (16-43) | 48 (30-66) |
| inteira | 53 (42-64) | 54 (42-66) | 98 (95-100) |
