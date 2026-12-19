---
title: "llama.cpp ou Strata Balanced na Radeon RX 7900 XTX? Medi os dois, e o llama.cpp ganhou aqui"
lang: pt-BR
permalink: /pt/2026/12/19/llamacpp-vs-strata-xtx/
description: "7 variações de flags do llama.cpp e o Strata Balanced, medidos na mesma RX 7900 XTX. Nenhuma flag passou de 3% de ganho consistente, e o Strata ficou atrás no decode e no prefill. Números, critério e as armadilhas."
image: /assets/img/llamacpp-vs-strata-xtx/cover-pt.png
---

*[Read in English]({{ "/en/2026/12/19/llamacpp-vs-strata-xtx/" | relative_url }})*

<p class="status"><span class="pill">Homelab · executor (XTX)</span> <span>llama.cpp (Vulkan) · Strata 0.2.34 · RX 7900 XTX · trabalho de 19 de dezembro de 2026</span></p>

<p class="lead">No executor do meu homelab (Qwen4 em IQ4_XS, 128k de contexto, Radeon RX 7900 XTX), testei 7 variações de flags do llama.cpp e comparei com o Strata Balanced. Nenhuma flag passou do meu critério de 3% de ganho consistente, e o Strata ficou atrás no decode e no prefill. Mantive o llama.cpp como estava. Os números valem para esta GPU, este modelo e um dia de medição.</p>

<div class="key" markdown="1">
**Em resumo**

- **Critério:** mediana de 3 rodadas e ganho de pelo menos 3% que se repita. O ruído entre rodadas é de uns 10%, porque os agentes em produção continuam usando a máquina.
- **Flags do llama.cpp:** nenhuma das 7 variações passou. O KV q4_0 deu +3 a 5% mas perde qualidade; o micro-batch de 2048 estoura a VRAM; o lazy-mode com mmap derruba a geração.
- **Strata Balanced:** decode ~60 tok/s (faixa de 55 a 64), contra 68 a 86 do llama.cpp; prefill frio de 830 a 940, contra ~2.550.
- **MTP:** o próprio Strata o desliga em AMD quando os experts não cabem na VRAM.
- **Convivência:** o Strata Balanced não coexiste com o planner de 125B na mesma máquina, por falta de memória.
- A causa de eu ter a máquina "limpa" para medir está no [post sobre o tuning]({{ "/pt/2026/12/19/worker04-nvme-ram-first/" | relative_url }}).
</div>

<div class="tiles">
<div class="tile"><div class="tile-value">0 de 7</div><div class="tile-label">variações de flags do llama.cpp acima do critério de 3%</div></div>
<div class="tile foco"><div class="tile-value">~3×</div><div class="tile-label">mais prefill no llama.cpp: ~2.550 contra 830–940 tok/s</div></div>
<div class="tile"><div class="tile-value">60 vs 68–86</div><div class="tile-label">tok/s de decode: Strata contra llama.cpp</div></div>
<div class="tile neutro"><div class="tile-value">~10%</div><div class="tile-label">de ruído entre rodadas de medição</div></div>
</div>

* TOC
{:toc}

## Como medi

O executor roda o Qwen4 em IQ4_XS com 128k de contexto na XTX, via Vulkan. Em cada variação medi a geração (tg) em prosa e em código e o prefill com um prompt de 5,5 mil tokens, sempre com a mediana de três rodadas. Como os agentes em produção seguem usando a máquina, uma mesma configuração chegou a dar 67,6 e 55,8 tok/s em rodadas diferentes. Por isso defini antes o critério: um ganho de pelo menos 3% e consistente.

Cada motor usa o seu próprio formato e quantização (IQ4_XS no llama.cpp, modo Balanced no Strata), então não é uma comparação bit a bit.

## O sweep de flags no executor

O executor roda o Qwen4 IQ4_XS com 128k de contexto na XTX, via Vulkan. Rodei variações de flags com mediana de três medições, mas as medições têm ruído de cerca de 10% entre rodadas, porque os agentes em produção continuam usando a máquina. Tomei 3% de ganho consistente como critério.

| teste | prosa (tok/s) | código (tok/s) | prefill (tok/s) | observação |
|---|---|---|---|---|
| base (spec 2, ub 1024) | 67,6 | 84,9 | 2533 | outra rodada da base deu 55,8 / 70,2 |
| spec 1 | 72,1 | 83,2 | 2528 | dentro do ruído |
| spec 3 | 61,6 | 84,2 | 2508 | pior |
| sem spec | 63,4 | 63,2 | 2840 | a especulação (MTP) ajuda em código |
| ub 512 | 67,5 | 87,1 | 2242 | prefill pior |
| ub 2048, b 4096 | 67,9 | 85,4 | 2630 | usa 25,1 GB de VRAM: estoura, descartado |
| KV q4_0 | 70,0 | 89,2 | 2383 | +3–5%, mas perde qualidade: não apliquei |
| lazy-mode (mmap) | 26,6 | 44,9 | n/d | leitura de disco a cada token |

Nada passou do critério de forma consistente, então as flags do executor ficaram como estavam. O único resultado claro é negativo: o lazy-mode com mmap derruba a geração para menos da metade.

<figure class="anim" tabindex="0">
<div class="anim-palco">
{% include diagramas/sweep-pt.svg %}
</div>
<ol class="anim-passos">
<li>Cada variação de flag (spec, ub, KV, lazy-mode) roda três vezes, e vale a mediana.</li>
<li>O ruído entre rodadas é de ~10%, por isso o critério é um ganho de pelo menos 3% e consistente.</li>
<li>Nenhuma das 7 variações passou: o KV q4_0 perde qualidade, o ub 2048 estoura a VRAM e o lazy-mode derruba a geração.</li>
<li>O Strata Balanced também perdeu (decode ~60 contra 68–86 tok/s) e não foi adotado.</li>
</ol>
<figcaption>Figura 1. Como decidi o que mudar no executor.</figcaption>
</figure>

## O teste do Strata Balanced

Aproveitei a máquina limpa para ver se o Strata valia a troca no executor. Testei a versão 0.2.34 (engine 0.1.84/0.1.85) com o Qwen4-35B-A3B Balanced, 128k, 1 slot, na XTX, já com os modelos no ext4.

- **Decode:** ~60 tok/s (faixa de 55 a 64), contra 68–86 do llama.cpp.
- **Prefill frio:** ~830–940 tok/s, contra ~2.550.
- **Experts:** 8.421 de 10.240 pares ficam na VRAM; uns 18% vão para a RAM/CPU.
- **MTP:** o próprio Strata desliga, avisando que em AMD o draft não acelera quando os experts não cabem. `--mtp on` e `--drafting mtp` não ligam.
- `--ple-io mmap` ficou igual.

Conclusão: não adotei. Para quem for tentar na 7900 XTX, algumas coisas que a documentação do Strata diz e que me custaram tempo: use o pacote Linux `rx7900` (gfx1100, ROCm 7.10 embutido); o Control só liga os otimizadores RDNA2/3 se não houver outra Radeon na máquina, e aqui há uma 9060 XT; o guard só aceita "RX 7900 XT", não XTX; e a tabela hipBLASLt vem desligada (`STRATA_HIPBLASLT_TABLE=on`).

Além disso, o Strata Balanced e o planner não coexistem: com o planner mlockado (40 GB) sobram de 7 a 10 GB livres no container.

## Duas armadilhas que travaram os testes

1. **`HSA_OVERRIDE_GFX_VERSION=12.0.0` no `/etc/environment` do CT300.** Está lá por causa da 9060 XT. Qualquer processo HIP lançado por SSH herda a variável e trava na XTX, com a GPU a 100% sem progresso. Sempre `unset` ou `env -u`; os serviços systemd não herdam. Isso explica o antigo "build-hip-multi trava na XTX".
2. **ZFS com mmap em pedaços pequenos.** Com os dados do Strata num dataset ZFS com `recordsize=1M` e `primarycache=metadata`, o Strata leu mais de 1 TB em 7 minutos e estourou o watchdog. Mover para ext4 num zvol resolveu; a história completa está no [post sobre o tuning]({{ "/pt/2026/12/19/worker04-nvme-ram-first/" | relative_url }}).

## O que isso vale

Estes números valem para uma GPU, um modelo e um dia de medição, com a máquina em uso (ruído de ~10%). Não generalizo para outras placas, outros modelos ou outras versões do Strata, que evolui rápido. O que eu repetiria em qualquer comparação é o método: definir o critério antes, medir com mediana de várias rodadas e registrar o ruído.
