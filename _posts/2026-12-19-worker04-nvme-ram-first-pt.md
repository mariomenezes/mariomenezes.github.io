---
title: "36 TB por semana de leituras que ninguém viu: o tuning de Proxmox, LXC e ZFS que zerou o disco do meu homelab"
lang: pt-BR
permalink: /pt/2026/12/19/worker04-nvme-ram-first/
description: "Um modelo de 125B com experts na CPU lia 250 MB/s do NVMe sem nenhum alerta. Cache duplicado em ZFS, mmap e o NVMe errado eram a causa. O que mudei no Proxmox/LXC, o resultado e como vou monitorar para não repetir."
image: /assets/img/worker04-nvme-ram-first/cover-pt.png
---

*[Read in English]({{ "/en/2026/12/19/worker04-nvme-ram-first/" | relative_url }})*

<p class="status"><span class="pill">Homelab · worker04</span> <span>Proxmox/LXC · ZFS · NVMe · trabalho de 19 de dezembro de 2026</span></p>

<p class="lead">O planner do meu homelab, um Qwen3.8 125B em Q2_0 com parte dos experts na CPU, lia cerca de 250 MB/s do NVMe sem parar, o equivalente a 36 TB por semana, e nada alertou. O serviço respondia normalmente; só o disco trabalhava a mais. Mudei onde os modelos moram, como são carregados e quanto cache o ZFS usa, e as leituras em regime estável caíram para perto de zero. O prefill foi de 22 para ~62 tok/s.</p>

<div class="key" markdown="1">
**Em resumo**

- **Silencioso:** nenhum serviço falhou. O único sintoma era consumo de disco, 36 TB por semana lidos de um NVMe.
- **Causa:** o rootfs do CT300 é um `.raw` em ZFS, acessado via `loop0`. O mesmo dado ficava em cache duas vezes (host e guest), e o cache do guest era menor que o working set do planner. O resultado foi thrash por mmap, num NVMe que ainda divide o uplink com a placa de vídeo.
- **Correção:** zvol esparso com ext4 no NVMe ligado direto na CPU, `zfs_arc_max` de 8 GiB para 2 GiB e o planner com `--load-mode mmap+mlock`.
- **Resultado:** leituras estáveis de ~250 MB/s para ~0. Prefill de 22 para ~62 tok/s; geração em 12–14 tok/s.
- **Para não repetir:** quatro sinais de monitoramento, ainda não implementados. O próximo post os implementa e reproduz o problema para testar o alerta.
- A comparação entre llama.cpp e Strata Balanced que fiz no caminho virou [um post próprio]({{ "/pt/2026/12/19/llamacpp-vs-strata-xtx/" | relative_url }}).
</div>

<div class="tiles">
<div class="tile"><div class="tile-value">250 → ~0</div><div class="tile-label">MB/s de leitura de disco do planner, em regime estável</div></div>
<div class="tile foco"><div class="tile-value">22 → 62</div><div class="tile-label">tok/s de prefill do planner (probe de 5,8k tokens)</div></div>
<div class="tile"><div class="tile-value">36 TB</div><div class="tile-label">lidos por semana do NVMe antes da mudança</div></div>
<div class="tile neutro"><div class="tile-value">2 caches</div><div class="tile-label">para o mesmo arquivo: o do host e o do guest</div></div>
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

## Por que ninguém viu, e o que vou monitorar

Nada falhou. O planner respondia, o container subia e nenhum serviço caiu. O que existia era um consumo de disco que ninguém estava olhando: 36 TB por semana, num NVMe, para ler um arquivo que deveria estar na memória. Alerta de "está fora do ar" não pega isso. Alerta de comportamento pega.

O que pretendo monitorar, **ainda não implementado**:

<figure class="anim" tabindex="0">
<div class="anim-palco">
{% include diagramas/monitoramento-pt.svg %}
</div>
<ol class="anim-passos">
<li>Leitura sustentada do NVMe: a taxa de bytes lidos, olhada ao longo de uma hora.</li>
<li>Sinais de cache em thrash: faltas de página que vão ao disco, o cache inativo do guest e o tamanho do ARC.</li>
<li>Desgaste acumulado: bytes lidos por semana nos contadores do SMART, pela tendência.</li>
<li>Checagem após mudança: depois de um reboot, o zvol montou?</li>
<li>Tudo vai para o Prometheus, e o alerta dispara sobre comportamento, não sobre falha.</li>
</ol>
<figcaption>Figura 3. Os quatro sinais que teriam mostrado o problema no primeiro dia.</figcaption>
</figure>

1. **Leitura sustentada do NVMe.** `rate(node_disk_read_bytes_total[1h])` do host, com alerta quando passa de um limiar por mais de 30 minutos. É a consulta que a medição pendente já usa, e teria mostrado os 250 MB/s no primeiro dia.
2. **Sinais de cache em thrash.** `node_vmstat_pgmajfault` (faltas de página que vão ao disco), `node_memory_Inactive_file_bytes` do guest comparado ao working set do planner, e o tamanho do ARC.
3. **Desgaste acumulado.** Bytes lidos e escritos por semana a partir dos contadores do SMART do NVMe, olhando a tendência e não um limite fixo.
4. **Checagem após mudança.** Depois de qualquer reboot do worker04, verificar que `/nvme0/llmext4` montou. Se o zvol não montar, os mounts do CT ficam vazios e os serviços não sobem.

Os limiares eu ainda não defini. Vou calibrá-los com as medições de 24 a 48 horas que estão pendentes, porque um limite chutado hoje seria só mais um número sem validação.

## As armadilhas, para eu não repetir

1. **ZFS com `recordsize=1M`, `primarycache=metadata` e mmap em pedaços pequenos** causa amplificação enorme: num teste, um processo leu mais de 1 TB em 7 minutos e estourou o watchdog. Com `primarycache=all` melhora, mas mmap em ZFS continua lento, com uma thread só. Ext4 num zvol é mais seguro para tudo.
2. **`pkill -f <padrão>` via SSH mata o próprio shell remoto** se o padrão aparece na linha de comando. Use `pgrep -x` ou `ps | grep [x]`.
3. **O host não tem chave SSH para o container.** Use `pct exec 300 --` ou rode do Mac.
4. **`pct set -mpN` exige reiniciar o CT**, o que derruba executor, planner, fim e embed por um a dois minutos mais o tempo de carga.
5. **Benchmark com agentes em produção é ruidoso**, uns 10%, e o do planner ainda compete com o tráfego real.
6. **Memória apertada.** Com o planner travado em RAM (40 GB), sobram de 7 a 10 GB livres no container.

## O que ficou pendente

- Apagar o dataset `nvme0/llm` (166 GB, cópia intermediária) e o disco antigo `unused0` (300 GB, 137 GB usados), quando eu confirmar.
- Depois de qualquer reboot do worker04, conferir `df /nvme0/llmext4`.
- Medir de novo o volume de leitura no Prometheus em 24 a 48 horas, com `rate(node_disk_read_bytes_total[1h])` na instância do host.
- Um possível ganho no planner que não testei: `--moe-cache-mib` e `--moe-cache-cpu-share`. As notas do projeto dizem para nunca usá-las na XTX.

## Próximo post

A lição que levo é a mais velha de todas: antes de mexer em flags, olhe onde o dado está. No próximo post vou implementar esses alertas no Prometheus, montar o painel de antes e depois e reproduzir o problema de forma controlada, para confirmar que o alerta dispara antes de eu perceber.
