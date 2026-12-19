---
title: "36 TB a week of reads nobody saw: the Proxmox, LXC and ZFS tuning that zeroed my homelab's disk"
lang: en
permalink: /en/2026/12/19/worker04-nvme-ram-first/
description: "A 125B model with experts on the CPU was reading 250 MB/s from NVMe with no alert. Duplicated ZFS cache, mmap and the wrong NVMe were the cause. What I changed in Proxmox/LXC, the result and how I plan to monitor it."
image: /assets/img/worker04-nvme-ram-first/cover-en.png
---

*[Leia em português]({{ "/pt/2026/12/19/worker04-nvme-ram-first/" | relative_url }})*

<p class="status"><span class="pill">Homelab · worker04</span> <span>Proxmox/LXC · ZFS · NVMe · work done on 19 December 2026</span></p>

<p class="lead">The planner in my homelab, a Qwen3.8 125B at Q2_0 with part of the experts on the CPU, was reading about 250 MB/s from NVMe non-stop, roughly 36 TB a week, and nothing alerted. The service answered normally; only the disk was working overtime. I changed where the models live, how they are loaded and how much cache ZFS uses, and steady-state reads dropped to near zero. Prefill went from 22 to ~62 tok/s.</p>

<div class="key" markdown="1">
**In short**

- **Silent:** no service failed. The only symptom was disk consumption, 36 TB a week read from an NVMe.
- **Cause:** the CT300 rootfs is a `.raw` file on ZFS, accessed through `loop0`. The same data was cached twice (host and guest), and the guest cache was smaller than the planner's working set. The result was mmap thrashing, on an NVMe that also shares its uplink with the graphics card.
- **Fix:** a sparse zvol with ext4 on the CPU-attached NVMe, `zfs_arc_max` from 8 GiB to 2 GiB and the planner with `--load-mode mmap+mlock`.
- **Result:** steady-state reads from ~250 MB/s to ~0. Prefill from 22 to ~62 tok/s; generation at 12–14 tok/s.
- **So it does not happen again:** four monitoring signals, not implemented yet. The next post implements them and reproduces the problem to test the alert.
- The llama.cpp versus Strata Balanced comparison I ran along the way became [its own post]({{ "/en/2026/12/19/llamacpp-vs-strata-xtx/" | relative_url }}).
</div>

<div class="tiles">
<div class="tile"><div class="tile-value">250 → ~0</div><div class="tile-label">MB/s of planner disk reads, steady state</div></div>
<div class="tile foco"><div class="tile-value">22 → 62</div><div class="tile-label">tok/s planner prefill (5.8k-token probe)</div></div>
<div class="tile"><div class="tile-value">36 TB</div><div class="tile-label">read per week from the NVMe before the change</div></div>
<div class="tile neutro"><div class="tile-value">2 caches</div><div class="tile-label">for the same file: the host's and the guest's</div></div>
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

## Why nobody saw it, and what I will monitor

Nothing failed. The planner answered, the container came up and no service went down. What existed was disk consumption nobody was looking at: 36 TB a week, on an NVMe, to read a file that should have been in memory. A "is it down?" alert does not catch that. A behavior alert does.

What I plan to monitor, **not implemented yet**:

<figure class="anim" tabindex="0">
<div class="anim-palco">
{% include diagramas/monitoramento-en.svg %}
</div>
<ol class="anim-passos">
<li>Sustained NVMe reads: the rate of bytes read, watched over an hour.</li>
<li>Cache thrash signals: page faults that go to disk, the guest's inactive cache and the ARC size.</li>
<li>Accumulated wear: bytes read per week from the SMART counters, by trend.</li>
<li>Post-change check: after a reboot, did the zvol mount?</li>
<li>Everything goes to Prometheus, and the alert fires on behavior, not on failure.</li>
</ol>
<figcaption>Figure 3. The four signals that would have shown the problem on day one.</figcaption>
</figure>

1. **Sustained NVMe reads.** `rate(node_disk_read_bytes_total[1h])` on the host, alerting when it stays above a threshold for more than 30 minutes. It is the query the pending measurement already uses, and it would have shown the 250 MB/s on day one.
2. **Cache thrash signals.** `node_vmstat_pgmajfault` (page faults that go to disk), the guest's `node_memory_Inactive_file_bytes` compared to the planner's working set, and the ARC size.
3. **Accumulated wear.** Bytes read and written per week from the NVMe's SMART counters, watching the trend rather than a fixed limit.
4. **Post-change check.** After any worker04 reboot, verify that `/nvme0/llmext4` mounted. If the zvol does not mount, the CT mounts are empty and the services do not start.

I have not set the thresholds yet. I will calibrate them with the 24–48 hour measurements that are still pending, because a limit guessed today would just be one more unvalidated number.

## The traps, so I do not repeat them

1. **ZFS with `recordsize=1M`, `primarycache=metadata` and small-chunk mmap** causes huge read amplification: in one test a process read over 1 TB in 7 minutes and tripped the watchdog. `primarycache=all` helps, but mmap on ZFS is still slow, single-threaded. ext4 on a zvol is safer for everything.
2. **`pkill -f <pattern>` over SSH kills your own remote shell** if the pattern appears in the command line. Use `pgrep -x` or `ps | grep [x]`.
3. **The host has no SSH key for the container.** Use `pct exec 300 --` or run from the Mac.
4. **`pct set -mpN` requires restarting the CT**, which takes down executor, planner, fim and embed for one to two minutes plus load time.
5. **Benchmarking with production agents running is noisy**, about 10%, and the planner benchmark also competes with real traffic.
6. **Tight memory.** With the planner locked in RAM (40 GB), only 7 to 10 GB stay free in the container.

## What is still open

- Delete the `nvme0/llm` dataset (166 GB, intermediate copy) and the old `unused0` disk (300 GB, 137 GB used), once I confirm.
- After any worker04 reboot, check `df /nvme0/llmext4`.
- Measure the read volume again in Prometheus in 24–48 hours, using `rate(node_disk_read_bytes_total[1h])` on the host instance.
- One possible planner gain I did not test: `--moe-cache-mib` and `--moe-cache-cpu-share`. The project notes say never to use them on the XTX.

## Next post

The lesson I take away is the oldest one: before tuning flags, look at where the data lives. In the next post I will implement these alerts in Prometheus, build the before-and-after dashboard and reproduce the problem in a controlled way, to confirm the alert fires before I notice.
