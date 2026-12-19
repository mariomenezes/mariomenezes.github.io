---
title: "From disk to RAM: how I cut 36 TB a week of reads on worker04 (and why Strata did not make it)"
lang: en
permalink: /en/2026/12/19/worker04-nvme-ram-first/
description: "A 125B model with experts on the CPU was reading 250 MB/s from NVMe all day. Duplicated ZFS cache, mmap and the wrong NVMe were the cause. What I changed, the result, the llama.cpp flag sweep and the Strata Balanced test."
image: /assets/img/worker04-nvme-ram-first/cover-en.png
---

*[Leia em português]({{ "/pt/2026/12/19/worker04-nvme-ram-first/" | relative_url }})*

<p class="status"><span class="pill">Homelab · worker04</span> <span>llama.cpp (Vulkan) · ZFS · Proxmox/LXC · work done on 19 December 2026</span></p>

<p class="lead">The planner in my homelab, a Qwen3.8 125B at Q2_0 with part of the experts on the CPU, was reading about 250 MB/s from NVMe non-stop, roughly 36 TB a week. I changed where the models live and how they are loaded, and steady-state reads dropped to near zero. Planner prefill went from 22 to about 62 tok/s. While at it, I tested llama.cpp against Strata Balanced on the executor, and Strata lost.</p>

<div class="key" markdown="1">
**In short**

- **Cause:** the CT300 rootfs is a `.raw` file on ZFS, accessed through `loop0`. The same data was cached twice (host and guest), and the guest cache was smaller than the planner's working set. The result was mmap thrashing.
- **The NVMe was wrong too:** the old pool sat on a chipset NVMe that shares its uplink with the graphics card. The models moved to the NVMe attached directly to the CPU.
- **Fix:** a sparse zvol with journal-less ext4, bind-mounted into the container, `zfs_arc_max` from 8 GiB to 2 GiB, and the planner running with `--load-mode mmap+mlock`.
- **Result:** steady-state reads from ~250 MB/s to ~0. Planner prefill from 22 to ~62 tok/s; generation stays at 12–14 tok/s.
- **Executor (XTX):** none of the 7 llama.cpp flag variations beat the 3% criterion consistently. I kept it as it was.
- **Strata Balanced:** worse than llama.cpp on the same card (decode ~60 vs 68–86 tok/s; prefill ~900 vs ~2,550). Not adopted.
</div>

<div class="tiles">
<div class="tile"><div class="tile-value">250 → ~0</div><div class="tile-label">MB/s of planner disk reads, steady state</div></div>
<div class="tile foco"><div class="tile-value">22 → 62</div><div class="tile-label">tok/s planner prefill (5.8k-token probe)</div></div>
<div class="tile"><div class="tile-value">36 TB</div><div class="tile-label">read per week from the NVMe before the change</div></div>
<div class="tile neutro"><div class="tile-value">0 of 7</div><div class="tile-label">llama.cpp flag variations adopted on the executor</div></div>
</div>

* TOC
{:toc}

## The symptom: the disk never stops reading

The planner is the lab's big model: Qwen3.8 125B at Q2_0, running with `-ncmoe 50`, which leaves about 40 GB of experts on the CPU plus a 28.8 GB lazy table. It does not all fit in the container's RAM. What does fit, if locked with mlock, is the experts.

The diagnosis, done the same day, showed the number: about 250 MB/s of constant reads, 36 TB a week, just to read a model that should be sitting in memory.

## The cause: two caches for the same file

The CT300 rootfs was the file `vm-300-disk-0.raw`, on a ZFS pool (`nvme1`) that the container reaches through `loop0`. That sets a trap with two parts:

1. **Duplicated cache.** ZFS keeps the data in the host's ARC, and the guest kernel keeps it again in its page cache.
2. **Guest cache too small.** `inactive_file` hovered around 26 GB against a working set of about 40 GB. Every page mmap needed that had already been evicted came back from disk.

As if that were not enough, `nvme1` sits on a chipset NVMe, which shares its uplink with the XTX. Constant reads there compete with the graphics card.

<figure class="anim" tabindex="0">
<div class="anim-palco">
{% include diagramas/nvme-ram-en.svg %}
</div>
<ol class="anim-passos">
<li>Before: the planner reads the model through mmap, via loop0 and ZFS, on a chipset NVMe.</li>
<li>The data is cached twice and the guest cache is smaller than the working set: ~250 MB/s of reads, 36 TB a week.</li>
<li>After: the models live on ext4 inside a zvol, on the NVMe attached directly to the CPU.</li>
<li>With mmap+mlock the experts are locked in RAM: reads near zero and prefill from 22 to ~62 tok/s.</li>
</ol>
<figcaption>Figure 1. The model's path to the planner, before and after.</figcaption>
</figure>

## What I changed

Everything is reversible, and every changed file has a backup.

<figure class="anim" tabindex="0">
<div class="anim-palco">
{% include diagramas/topologia-en.svg %}
</div>
<ol class="anim-passos">
<li>The worker04 CPU and the RAM, where the planner will lock its experts.</li>
<li>nvme1, which held the old ZFS pool, sits behind the chipset and shares its uplink with the XTX.</li>
<li>nvme0 is attached directly to the CPU. That is where the zvol with ext4 lives.</li>
<li>CT300 mounts the models (mp0) and the Strata data (mp1) from nvme0, and the ~40 GB of experts stay locked in RAM.</li>
</ol>
<figcaption>Figure 2. Where everything sits on worker04 after the change.</figcaption>
</figure>

**On the host (worker04):**

- Sparse zvol `nvme0/llmvol`, 260 GB, `volblocksize` 16K, no compression, `primarycache=metadata`, with journal-less ext4 mounted at `/nvme0/llmext4`. It lives in the `nvme0` pool, the NVMe attached directly to the CPU. The fstab entry uses a UUID and `nofail`.
- `zfs_arc_max` from 8 GiB to 2 GiB, in `/etc/modprobe.d/zfs.conf` and at runtime. The old value was my own choice, so it is on record.

**In the container (CT300):**

- Two new mount points: `mp0` maps the models to `/root/models` and `mp1` maps the Strata data to `/root/strata-data`.
- `llama-qwen38.service` now uses `--load-mode mmap+mlock`. This build has no `--mlock` flag: `--load-mode` accepts `none`, `mmap`, `mlock`, `mmap+mlock` and `dio`.
- The `llama-qwen38-warm` service was disabled, since it is no longer needed.
- `llama-xtx.service` was left untouched.

The old models went to `models.old-chipset/`, and I only deleted the duplicates after checking sizes.

## The result

After the change, steady-state planner disk reads sit near zero. Prefill, measured with a 5.8k-token probe, went from 22 to ~62 tok/s. Generation (tg) stayed at 12–14 tok/s.

One honest caveat: in the first window of requests after the planner starts there are still some reads, up to about 7 GB. After that it drops to zero.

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
<figcaption>Figure 3. How I decided what to change on the executor.</figcaption>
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

## The traps, so I do not repeat them

1. **`HSA_OVERRIDE_GFX_VERSION=12.0.0` in CT300's `/etc/environment`.** It is there for the 9060 XT. Any HIP process launched over SSH inherits it and hangs on the XTX, with the GPU at 100% and no progress. Always `unset` it or use `env -u`. systemd services do not inherit it. This explains the old "build-hip-multi hangs on the XTX".
2. **ZFS with `recordsize=1M`, `primarycache=metadata` and small-chunk mmap** causes huge read amplification: Strata read over 1 TB in 7 minutes and tripped the watchdog. `primarycache=all` helps, but mmap on ZFS is still slow, single-threaded. For llama.cpp, which reads sequentially, big ZFS works; ext4 on a zvol is safer for everything.
3. **`pkill -f <pattern>` over SSH kills your own remote shell** if the pattern appears in the command line. Use `pgrep -x` or `ps | grep [x]`.
4. **The host has no SSH key for the container.** Use `pct exec 300 --` or run from the Mac.
5. **`pct set -mpN` requires restarting the CT**, which takes down executor, planner, fim and embed for one to two minutes plus load time.
6. **Benchmarking with production agents running is noisy**, about 10%, and the planner benchmark also competes with real traffic.

## What is still open

- Delete the `nvme0/llm` dataset (166 GB, intermediate copy) and the old `unused0` disk (300 GB, 137 GB used), once I confirm.
- After any worker04 reboot, check `df /nvme0/llmext4`. If the zvol does not mount, the CT mounts are empty and the services do not start. That is the price of `nofail`.
- Measure the read volume again through Prometheus in 24–48 hours, using `rate(node_disk_read_bytes_total[1h])` on the host instance.
- One possible planner gain I did not test: `--moe-cache-mib` and `--moe-cache-cpu-share`. The project notes say never to use them on the XTX.

The lesson I take away is the oldest one: before tuning flags, look at where the data lives. The real gain came from removing a duplicated cache layer and putting the model on the right disk. Flags moved nothing.
