---
title: "Do disco para a RAM: como zerei 36 TB por semana de leituras no worker04 (e por que o Strata não entrou)"
lang: pt-BR
permalink: /pt/2026/12/19/worker04-nvme-ram-first/
description: "Um modelo de 125B com experts na CPU lia 250 MB/s do NVMe o tempo todo. Cache duplicado em ZFS, mmap e o NVMe errado eram a causa. O que mudei, o resultado, o sweep de flags do llama.cpp e o teste do Strata Balanced."
image: /assets/img/worker04-nvme-ram-first/cover-pt.png
---

*[Read in English]({{ "/en/2026/12/19/worker04-nvme-ram-first/" | relative_url }})*

<p class="status"><span class="pill">Homelab · worker04</span> <span>llama.cpp (Vulkan) · ZFS · Proxmox/LXC · trabalho de 19 de dezembro de 2026</span></p>

<p class="lead">O planner do meu homelab, um Qwen3.8 125B em Q2_0 com parte dos experts na CPU, lia cerca de 250 MB/s do NVMe sem parar, o equivalente a 36 TB por semana. Mudei onde os modelos moram e como são carregados, e as leituras em regime estável caíram para perto de zero. O prefill do planner foi de 22 para cerca de 62 tok/s. Aproveitei para testar o llama.cpp contra o Strata Balanced no executor, e o Strata perdeu.</p>

<div class="key" markdown="1">
**Em resumo**

- **Causa:** o rootfs do CT300 é um arquivo `.raw` num ZFS, acessado via `loop0`. O mesmo dado ficava em cache duas vezes (host e guest), e o cache do guest era menor que o working set do planner. Resultado: thrash por mmap.
- **O NVMe também estava errado:** o pool antigo ficava num NVMe do chipset, que divide o uplink com a placa de vídeo. Os modelos foram para o NVMe ligado direto na CPU.
- **Correção:** zvol esparso com ext4 sem journal, bind no container, `zfs_arc_max` de 8 GiB para 2 GiB e o planner com `--load-mode mmap+mlock`.
- **Resultado:** leituras estáveis de ~250 MB/s para ~0. Prefill do planner de 22 para ~62 tok/s; geração em 12–14 tok/s.
- **Executor (XTX):** nenhuma das 7 variações de flags do llama.cpp passou do critério de 3% de forma consistente. Mantive como estava.
- **Strata Balanced:** pior que o llama.cpp na mesma placa (decode ~60 contra 68–86 tok/s; prefill ~900 contra ~2.550). Não adotei.
</div>

<div class="tiles">
<div class="tile"><div class="tile-value">250 → ~0</div><div class="tile-label">MB/s de leitura de disco do planner, em regime estável</div></div>
<div class="tile foco"><div class="tile-value">22 → 62</div><div class="tile-label">tok/s de prefill do planner (probe de 5,8k tokens)</div></div>
<div class="tile"><div class="tile-value">36 TB</div><div class="tile-label">lidos por semana do NVMe antes da mudança</div></div>
<div class="tile neutro"><div class="tile-value">0 de 7</div><div class="tile-label">variações de flags do llama.cpp adotadas no executor</div></div>
</div>

* TOC
{:toc}

## O sintoma: disco lendo sem parar

O planner é o modelo grande do laboratório: Qwen3.8 125B em Q2_0, rodando com `-ncmoe 50`, o que deixa uns 40 GB de experts na CPU e mais uma tabela lazy de 28,8 GB. Não cabe tudo na RAM do container. O que cabe, se for travado com mlock, são os experts.

O diagnóstico, feito no mesmo dia, mostrou o número: cerca de 250 MB/s de leitura constante, 36 TB por semana, só para ler um modelo que deveria estar na memória.

## A causa: dois caches para o mesmo arquivo

O rootfs do CT300 era o arquivo `vm-300-disk-0.raw`, num pool ZFS (`nvme1`) acessado pelo container via `loop0`. Isso monta uma armadilha com duas peças:

1. **Cache duplicado.** O ZFS guarda o dado no ARC do host, e o kernel do guest guarda de novo no page cache.
2. **Cache do guest pequeno demais.** O `inactive_file` ficava perto de 26 GB, contra um working set de uns 40 GB. Cada página que o mmap precisava e já tinha sido expulsa voltava do disco.

Como se não bastasse, o `nvme1` fica num NVMe do chipset, que compartilha o uplink com a XTX. Leitura constante ali compete com a placa de vídeo.

<figure class="anim" tabindex="0">
<div class="anim-palco">
{% include diagramas/nvme-ram-pt.svg %}
</div>
<ol class="anim-passos">
<li>Antes: o planner lê o modelo por mmap, passando por loop0 e ZFS, num NVMe do chipset.</li>
<li>O dado fica em cache duas vezes e o cache do guest é menor que o working set: ~250 MB/s de leitura, 36 TB por semana.</li>
<li>Depois: os modelos ficam em ext4 num zvol, no NVMe ligado direto na CPU.</li>
<li>Com mmap+mlock os experts ficam travados na RAM: leitura perto de zero e prefill de 22 para ~62 tok/s.</li>
</ol>
<figcaption>Figura 1. O caminho do modelo até o planner, antes e depois.</figcaption>
</figure>

## O que mudei

Tudo é reversível, e cada arquivo alterado tem backup.

<figure class="anim" tabindex="0">
<div class="anim-palco">
{% include diagramas/topologia-pt.svg %}
</div>
<ol class="anim-passos">
<li>A CPU do worker04 e a RAM, onde o planner vai travar os experts.</li>
<li>O nvme1, que tinha o pool ZFS antigo, fica atrás do chipset e divide o uplink com a XTX.</li>
<li>O nvme0 é ligado direto na CPU. É nele que mora o zvol com ext4.</li>
<li>O CT300 monta os modelos (mp0) e os dados do Strata (mp1) a partir do nvme0, e os ~40 GB de experts ficam travados na RAM.</li>
</ol>
<figcaption>Figura 2. Onde cada coisa está no worker04 depois da mudança.</figcaption>
</figure>

**No host (worker04):**

- Zvol esparso `nvme0/llmvol`, 260 GB, `volblocksize` 16K, sem compressão, `primarycache=metadata`, com ext4 sem journal montado em `/nvme0/llmext4`. Fica no pool `nvme0`, o NVMe ligado direto na CPU. A entrada no fstab usa UUID e `nofail`.
- `zfs_arc_max` de 8 GiB para 2 GiB, em `/etc/modprobe.d/zfs.conf` e também em runtime. O valor antigo era uma escolha minha, então ficou registrado.

**No container (CT300):**

- Dois pontos de montagem novos: `mp0` leva os modelos para `/root/models` e `mp1` leva os dados do Strata para `/root/strata-data`.
- `llama-qwen38.service` agora usa `--load-mode mmap+mlock`. Nesta build a flag `--mlock` não existe: o `--load-mode` aceita `none`, `mmap`, `mlock`, `mmap+mlock` e `dio`.
- O serviço `llama-qwen38-warm` foi desabilitado, porque deixou de ser necessário.
- O `llama-xtx.service` ficou intocado.

Os modelos antigos foram movidos para `models.old-chipset/`, e só apaguei as duplicatas depois de conferir os tamanhos.

## O resultado

Depois da mudança, as leituras de disco do planner em regime estável ficaram perto de zero. O prefill, medido com um probe de 5,8k tokens, subiu de 22 para ~62 tok/s. A geração (tg) ficou em 12–14 tok/s.

Um detalhe honesto: na primeira janela de requisições depois de subir o planner ainda aparecem algumas leituras, até uns 7 GB. Depois disso zera.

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
<figcaption>Figura 3. Como decidi o que mudar no executor.</figcaption>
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

## As armadilhas, para eu não repetir

1. **`HSA_OVERRIDE_GFX_VERSION=12.0.0` no `/etc/environment` do CT300.** Está lá por causa da 9060 XT. Qualquer processo HIP lançado por SSH herda a variável e trava na XTX, com a GPU a 100% sem progresso. Sempre `unset` ou `env -u`. Os serviços systemd não herdam. Isso explica o antigo "build-hip-multi trava na XTX".
2. **ZFS com `recordsize=1M`, `primarycache=metadata` e mmap em pedaços pequenos** dá amplificação enorme: o Strata leu mais de 1 TB em 7 minutos e estourou o watchdog. Com `primarycache=all` melhora, mas mmap em ZFS continua lento, com uma thread só. Para llama.cpp, que lê sequencial, ZFS grande funciona; ext4 num zvol é mais seguro para tudo.
3. **`pkill -f <padrão>` via SSH mata o próprio shell remoto** se o padrão aparece na linha de comando. Use `pgrep -x` ou `ps | grep [x]`.
4. **O host não tem chave SSH para o container.** Use `pct exec 300 --` ou rode do Mac.
5. **`pct set -mpN` exige reiniciar o CT**, o que derruba executor, planner, fim e embed por um a dois minutos mais o tempo de carga.
6. **Benchmark com agentes em produção é ruidoso**, uns 10%, e o do planner ainda compete com o tráfego real.

## O que ficou pendente

- Apagar o dataset `nvme0/llm` (166 GB, cópia intermediária) e o disco antigo `unused0` (300 GB, 137 GB usados), quando eu confirmar.
- Depois de qualquer reboot do worker04, conferir `df /nvme0/llmext4`. Se o zvol não montar, os mounts do CT ficam vazios e os serviços não sobem. É o preço do `nofail`.
- Medir de novo o volume de leitura via Prometheus daqui a 24–48 horas, com `rate(node_disk_read_bytes_total[1h])` na instância do host.
- Um possível ganho no planner que não testei: `--moe-cache-mib` e `--moe-cache-cpu-share`. As notas do projeto dizem para nunca usá-las na XTX.

A lição que levo é a mais velha de todas: antes de otimizar flags, olhar para onde o dado está. O ganho de verdade veio de tirar uma camada de cache duplicada e de pôr o modelo no disco certo. Flags não mexeram nada.
