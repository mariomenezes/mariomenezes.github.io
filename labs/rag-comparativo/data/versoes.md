# Versões e requisitos (verificado em 2026-12-30)

## Build
- llama.cpp `7a7142b` (build 50), Vulkan, o mesmo do servidor em uso. Arquitetura `qwen35` presente no código.
- Validado em carga em 2026-12-30 (ver abaixo).

## Modelos (IQ4_XS, `unsloth/*-GGUF`)
| Modelo | Arquivo | Tamanho | Contexto nativo | SHA-256 |
|---|---|---|---|---|
| Qwen3.5-4B | Qwen3.5-4B-IQ4_XS.gguf | 2,48 GB | 262144 | `658a9e7e406deb06d0179755e3c14f6a82915a4be4962a2f92a64d948d2e572f` |
| Qwen3.5-9B | Qwen3.5-9B-IQ4_XS.gguf | 5,17 GB | 262144 | `7e918aeca06c52bcb528ea6b04b4ec957e75ee8c0a73138854c0dfcf371ea429` |
| Qwen4-35B-A3B | UD-IQ4_XS (em produção) | 2 partes | 131072 configurado | |

## GPU
| GPU | VRAM total | Em uso pela produção |
|---|---|---|
| 0 (RX 9060 XT) | 17,1 GB | 15,0 GB (planejador, FIM, embeddings) |
| 1 (RX 7900 XTX) | 25,8 GB | 24,0 GB (executor) |

4B e 9B precisam de janela (`scripts/validate_models.py`: para o executor, carrega um por vez na GPU 1 e religa).

## Validação (2026-12-30, janela de 243 s)
Flags de 4B e 9B: `-ngl 99 -c 172032 -np 1 -fa on -ctk q8_0 -ctv q8_0 -b 2048 -ub 1024 --no-mmproj --jinja --chat-template-kwargs '{"enable_thinking":false}'`.

| Modelo | Entrada (tokens) | Carga | Prefill tok/s | Geração tok/s | VRAM pico | Thinking |
|---|---|---|---|---|---|---|
| 4B | 158.028 (corpus inteiro) | 4 s | 1764 | 60,1 | 6,73 GB | desligado |
| 9B | 158.028 (corpus inteiro) | 6 s | 1428 | 51,8 | 8,92 GB | desligado |
| 35B (produção, `-c 131072`, MTP2) | 121.146 (corpus cortado) | já carregado | 1505 | 66,0 | 24,5 GB | desligado por requisição |

Geração medida em uma única resposta curta: não usar como benchmark. O teto do M1 é o do 35B: o corte vale para os quatro modelos.
