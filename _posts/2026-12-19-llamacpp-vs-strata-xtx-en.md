---
title: "llama.cpp or Strata Balanced on a Radeon RX 7900 XTX? I measured both, and llama.cpp won here"
lang: en
permalink: /en/2026/12/19/llamacpp-vs-strata-xtx/
description: "7 llama.cpp flag variations and Strata Balanced, measured on the same RX 7900 XTX. No flag cleared a consistent 3% gain, and Strata trailed on decode and prefill. Numbers, criteria and traps."
image: /assets/img/llamacpp-vs-strata-xtx/cover-en.png
---

*[Leia em português]({{ "/pt/2026/12/19/llamacpp-vs-strata-xtx/" | relative_url }})*

<p class="status"><span class="pill">Homelab · executor (XTX)</span> <span>llama.cpp (Vulkan) · Strata 0.2.34 · RX 7900 XTX · work done on 19 December 2026</span></p>

<p class="lead">On my homelab's executor (Qwen4 at IQ4_XS, 128k context, Radeon RX 7900 XTX), I tested 7 llama.cpp flag variations and compared them with Strata Balanced. No flag cleared my bar of a consistent 3% gain, and Strata trailed on decode and prefill. I kept llama.cpp as it was. The numbers hold for this GPU, this model and one day of measuring.</p>

<div class="key" markdown="1">
**In short**

- **Bar:** the median of 3 runs and a gain of at least 3% that repeats. Noise between runs is about 10%, because production agents keep using the machine.
- **llama.cpp flags:** none of the 7 variations passed. KV q4_0 gave +3 to 5% but loses quality; a micro-batch of 2048 overflows VRAM; lazy-mode with mmap tanks generation.
- **Strata Balanced:** decode ~60 tok/s (range 55 to 64), against 68 to 86 for llama.cpp; cold prefill of 830 to 940, against ~2,550.
- **MTP:** Strata turns it off by itself on AMD when the experts do not fit in VRAM.
- **Coexistence:** Strata Balanced cannot share the machine with the 125B planner, for lack of memory.
- Why I had a clean machine to measure on is in the [tuning post]({{ "/en/2026/12/19/worker04-nvme-ram-first/" | relative_url }}).
</div>

<div class="tiles">
<div class="tile"><div class="tile-value">0 of 7</div><div class="tile-label">llama.cpp flag variations above the 3% bar</div></div>
<div class="tile foco"><div class="tile-value">~3×</div><div class="tile-label">more prefill on llama.cpp: ~2,550 against 830–940 tok/s</div></div>
<div class="tile"><div class="tile-value">60 vs 68–86</div><div class="tile-label">decode tok/s: Strata against llama.cpp</div></div>
<div class="tile neutro"><div class="tile-value">~10%</div><div class="tile-label">noise between measurement runs</div></div>
</div>

* TOC
{:toc}

## How I measured

The executor runs Qwen4 at IQ4_XS with 128k context on the XTX, via Vulkan. For each variation I measured generation (tg) on prose and on code, and prefill with a 5.5k-token prompt, always as the median of three runs. Because production agents keep using the machine, the same configuration gave 67.6 and 55.8 tok/s in different rounds. So I set the bar beforehand: a gain of at least 3% that holds up.

Each engine uses its own format and quantization (IQ4_XS on llama.cpp, Balanced mode on Strata), so this is not a bit-for-bit comparison.

## The flag sweep on the executor

The executor runs Qwen4 IQ4_XS with 128k context on the XTX, via Vulkan. I ran flag variations with the median of three measurements, but runs carry about 10% noise between rounds because production agents keep using the machine. I took a consistent 3% gain as the bar.

| test | prose (tok/s) | code (tok/s) | prefill (tok/s) | note |
|---|---|---|---|---|
| base (spec 2, ub 1024) | 67.6 | 84.9 | 2533 | another base run gave 55.8 / 70.2 |
| spec 1 | 72.1 | 83.2 | 2528 | within noise |
| spec 3 | 61.6 | 84.2 | 2508 | worse |
| no spec | 63.4 | 63.2 | 2840 | speculation (MTP) helps code |
| ub 512 | 67.5 | 87.1 | 2242 | worse prefill |
| ub 2048, b 4096 | 67.9 | 85.4 | 2630 | uses 25.1 GB of VRAM: overflows, discarded |
| KV q4_0 | 70.0 | 89.2 | 2383 | +3–5%, but loses quality: not applied |
| lazy-mode (mmap) | 26.6 | 44.9 | n/a | disk read on every token |

Nothing cleared the bar consistently, so the executor flags stayed as they were. The only clear result is a negative one: lazy-mode with mmap cuts generation to less than half.

<figure class="anim" tabindex="0">
<div class="anim-palco">
{% include diagramas/sweep-en.svg %}
</div>
<ol class="anim-passos">
<li>Each flag variation (spec, ub, KV, lazy-mode) runs three times, and the median counts.</li>
<li>Noise between runs is ~10%, so the bar is a gain of at least 3% that holds up.</li>
<li>None of the 7 variations passed: KV q4_0 loses quality, ub 2048 overflows VRAM and lazy-mode tanks generation.</li>
<li>Strata Balanced lost too (decode ~60 vs 68–86 tok/s) and was not adopted.</li>
</ol>
<figcaption>Figure 1. How I decided what to change on the executor.</figcaption>
</figure>

## The Strata Balanced test

With the machine in a clean state, I checked whether Strata was worth switching to on the executor. I tested version 0.2.34 (engine 0.1.84/0.1.85) with Qwen4-35B-A3B Balanced, 128k, 1 slot, on the XTX, with the models already on ext4.

- **Decode:** ~60 tok/s (range 55 to 64), against 68–86 for llama.cpp.
- **Cold prefill:** ~830–940 tok/s, against ~2,550.
- **Experts:** 8,421 of 10,240 pairs fit in VRAM; about 18% go to RAM/CPU.
- **MTP:** Strata turns it off by itself, saying that on AMD the draft does not speed things up when the experts do not fit. `--mtp on` and `--drafting mtp` do not enable it.
- `--ple-io mmap` made no difference.

Verdict: not adopted. For anyone trying it on the 7900 XTX, a few things from Strata's docs that cost me time: use the Linux `rx7900` package (gfx1100, bundled ROCm 7.10); the Control only enables the RDNA2/3 tuning if there is no other Radeon in the machine, and here there is a 9060 XT; the guard only accepts "RX 7900 XT", not XTX; and the hipBLASLt table ships disabled (`STRATA_HIPBLASLT_TABLE=on`).

Also, Strata Balanced and the planner cannot coexist: with the planner mlocked (40 GB), only 7 to 10 GB stay free in the container.

## Two traps that stalled the tests

1. **`HSA_OVERRIDE_GFX_VERSION=12.0.0` in CT300's `/etc/environment`.** It is there for the 9060 XT. Any HIP process launched over SSH inherits it and hangs on the XTX, with the GPU at 100% and no progress. Always `unset` it or use `env -u`; systemd services do not inherit it. This explains the old "build-hip-multi hangs on the XTX".
2. **ZFS with small-chunk mmap.** With Strata's data on a ZFS dataset with `recordsize=1M` and `primarycache=metadata`, Strata read over 1 TB in 7 minutes and tripped the watchdog. Moving to ext4 on a zvol fixed it; the full story is in the [tuning post]({{ "/en/2026/12/19/worker04-nvme-ram-first/" | relative_url }}).

## What this is worth

These numbers hold for one GPU, one model and one day of measuring, on a machine in use (~10% noise). I do not generalize to other cards, other models or other Strata versions, which moves fast. What I would repeat in any comparison is the method: set the bar beforehand, measure with the median of several runs and record the noise.
