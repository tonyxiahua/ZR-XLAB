## [Nikon ZR C 2.00 research and tests](research/c200/)

**[接手先读 · ZR C 2.00 研究交接](research/c200/PROJECT_HANDOFF.md)** · 开发已暂停，未交付可刷写固件。文档列出 MAIN 与机身输入、原生菜单及全语言验收步骤、功能进度和源码入口。

[12 月 29 日 zr-gui 的 MAIN、菜单与主片核对](research/c200/docs/zr-gui-dec29.md) · [ZR 分享、拍摄与 MAIN 溯源](research/c200/docs/zr-airdrop-main.md) · [12 月 28 日 zr-gui 的 MAIN 与机身输入](research/c200/docs/zr-gui-c200-inputs.md) · [ZR C 2.00 的 H.265 10 位主片实验](research/c200/docs/zr-h265-record.md) · [Z8 功能移植到 ZR 的实际进度](research/c200/docs/zr-in-camera.md) · [11 月 28 日登记表与 MAIN 的时间线](research/c200/docs/zr-inventory-sources.md) · [交接前的 MAIN 记录与两份交接文档](research/c200/docs/zr-handoff-records.md) · [第 34 行之前的 MAIN 记录](research/c200/docs/zr-prefix-history.md) · [独立 MAIN 的身份与实际输入](research/c200/docs/zr-target-inputs.md) · [ZR C 2.00 分支支持到哪一步](research/c200/docs/zr-c200-branch.md) · [第 20 行与构建报告](research/c200/docs/zr-build-record.md) · [第 18 行启动计划的实际机型与两份 JSON](research/c200/docs/zr-plan-origin.md) · [C 1.10 旧名、第 18 行与 Z8 版本核对](research/c200/docs/zr-c110-records.md) · [第 188 行的对照版本](research/c200/docs/zr-main-reference.md) · [11 月 28 日验证表和 MAIN 来源](research/c200/docs/zr-main-provenance.md) · [11 月 28–29 日 MAIN、拍摄界面与版本页](research/c200/docs/zr-main-receipts.md) · [11 月 28–29 日上游记录、构建修复与原版入口复验](research/c200/docs/zr-main-upstream.md) · [zr-gui 和 MAIN 加载实测](research/c200/docs/zr-main-author.md) · [版本对照与同进程启动](research/c200/docs/zr-main-portable.md) · [MAIN 输入与 Z8 对照](research/c200/docs/zr-main-input.md) · [11 月 28 日文件来源](research/c200/docs/zr-nov28.md) · [装载实测](research/c200/docs/zr-main-source.md) · [复验方法](research/c200/README.md) · [语言与机内录像目标](research/c200/docs/zr-release-direction.md)

The [rear button comparison](research/c200/docs/zr-menu-access.md) adds a manual tap or hold on I to native PHOTO sessions. M retains the upstream menu input. The host can report elapsed guest time. Neither input has been checked against a running Nikon menu here.

The [official component comparison](research/c200/docs/zr-public-components.md) covers four ZR and two Z8 open-source releases. The public ZR driver differs from the one required for the sharing experiment. The catalogs belong to system components. No standalone MAIN was identified.

The [16:9 Main10 experiment](research/c200/docs/zr-area14.md) interpolates individual Bayer sites and averages linear light before applying S-Log3 in the Mac host. Two builds matched. No camera firmware has booted or recorded a clip in this test.

The [language menu reader](research/c200/docs/zr-language-names.md) preserves the enabled list, active selection, UTF-8 display names and per-row direction in a single observation. The public guide provided 33 sample rows for compiler checks. The camera’s actual language list remains unverified.

The [PHOTO boot check](research/c200/docs/zr-boot-registration.md) compares the MAIN and ten files in the emulator loader before reset. Two macOS host builds matched byte for byte. The required stock inputs remain unavailable. No native camera application ran.

The [MAIN filename history](research/c200/docs/zr-main-names.md) identifies three names tied to the published digest and two examples with no documented match. The [C 2.00 target study](research/c200/docs/zr-menu-continuity.md) traces the Z50II and Zf references. The offline reviewer can mark a visible language choice on the same page and checks the GUI frame sequence across restarts. No ZR native boot or firmware installation was observed.

The [primary recorder study](research/c200/docs/zr-recorder-tone.md) compares Log3G10 and S-Log3. The [closed MOV checks](research/c200/docs/zr-primary-headers.md) compare encoder parameter sets and video sample timing using 56 synthetic pairs. Camera recording, native boot and safe installation remain unverified.

The [native language menu study](research/c200/docs/zr-menu-storage.md) separates settings restored from a card from the active language after a cold start. The new library calls copy one observation and discard stale choices. No camera menu has been read.

The [recording colour study](research/c200/docs/zr-record-colour.md) compares two S-Log3 calculations with 168 published Z8 regions. The new option improves the pooled result but loses ground on held-out objects. It stays opt-in. No ZR recording or firmware installation has been verified.

The [burst study](research/c200/docs/zr-burst-storage.md) compares ZR and Z8 capture modes and checks pre-release timing, write receipts on two cards and the selected JPEG at playback. The public photos are older single shots. Camera capture, sharing and installation remain unverified.

The [linear area reduction study](research/c200/docs/zr-scaled-main10.md) compares single and dual input against full-image references at compile time. It also lists the 21 H.265 modes in the ZR manual. No camera has recorded S-Log3 in these tests.

The [dual gain study](research/c200/docs/zr-paired-rows.md) follows one simulated exposure from its two input streams to a packed S-Log3 surface. The comparison uses synthetic signals at compile time. Camera readout, recording, native boot and installation remain unverified.

The [settings replay check](research/c200/docs/zr-settings-replay.md) links an emulator restart to a specific save before comparing language selections. A successful shutdown alone can record just the clock. No Nikon application or menu has been observed here.

The [language review](research/c200/docs/zr-language-review.md) now pairs four LCD checks before and after a saved restart. Shared pictures and conflicting transcriptions stay visible. The reviewed guides reuse illustrations and do not establish the factory language count. No native session was available.

The [HEVC study](research/c200/docs/zr-hevc-levels.md) checks sample limits, timing and image content in 346 synthetic frames. The [latest upstream validation](research/c200/docs/zr-language-review.md) still requires a separate MAIN. Native C 2.00 operation and camera installation remain unverified.

The [linear Bayer input study](research/c200/docs/zr-bayer-main10.md) checks four public ZR still-image layouts and traces synthetic single and paired readouts to packed 10-bit S-Log3 pixels. The inputs are compile-time examples. Camera calibration, native recording and safe installation remain unverified.

The [private input guide](research/c200/docs/zr-six-inputs.md) covers a missing launch record when an authorized standalone MAIN and six prepared files from one camera already exist. No Nikon program was booted.

The [PHOTO menu setup](research/c200/docs/zr-menu-boot.md) checks the lens, scene, virtual clock and LCD refresh around each sample so a held image alone cannot pass. The source changes apply to the three earlier hosts and the HEVC build. Native C 2.00 boot, language coverage and installation remain unverified.

The [photo sharing controller](research/c200/docs/zr-photo-share.md) can require a matching JPEG digest and confirmation that the camera has released the file, connection and radio. This depends on an authenticated file receipt. AirDrop support and a second transfer on hardware remain unverified.

The [language study](research/c200/docs/zr-language-review.md) separates factory choices from add-on translations. It covers 49 compile-time selection pairs and adds a per-language screenshot review. No Nikon menu has been observed in this work.

The [3:2 field-of-view study](research/c200/docs/zr-gate14.md) compares two original full-height scenes with identical 16:9 centres. The new host can inspect their edge markers if a matching 6048×4032 main recording becomes available. Native Open Gate recording remains unverified.

The [dual-gain check](research/c200/docs/zr-dual-gain.md) compares integer and fractional fusion through 10-bit S-Log3 packing. The camera's simultaneous readout capability remains unverified. Rebuild controller clients against version 3.

The [Main 10 chart measurements](research/c200/docs/zr-main10-chart.md) compare source samples, x265 reconstruction and decoded MOV pictures. A compile-time control demonstrates how 128 levels can still have nonzero low bits. The [MAIN timeline and language review](research/c200/docs/zr-language-review.md) track a December 27 filename reference and distinguish source support from a ZR C 2.00 full-system boot. The [offline reviewer](research/c200/dev/c200/menu-review) pairs screenshots with capture receipts. [Base ISO selection and lock](research/c200/docs/zr-base-iso.md) now require independent mode and lock readback in the standalone controller. The [recording labels and packed 10-bit writer](research/c200/docs/zr-menu-main10.md) cover 32 draft translations and six row widths in compile-time checks. The [December 29 host build](research/c200/docs/zr-gui-dec29.md) can be built reproducibly. Both zr-gui and zr-airdrop still require an external MAIN. The [standalone ARM64 library](research/c200/dev/c200/integrated/zr_control.h) has no camera driver or AirDrop transport. **Native boot, in-camera languages and direct S-Log3 recording are unverified. No flashable update is provided.**

---

<div align="center">

# 🎬 zr-opengate

### 3:2 open-gate video research for the Nikon ZR — by RAM injection, never flashing

![target](https://img.shields.io/badge/camera-Nikon%20ZR-blue)
![firmware](https://img.shields.io/badge/firmware-C%202.00-blueviolet)
![safety](https://img.shields.io/badge/RAM--only-never%20flashes-success)
![status](https://img.shields.io/badge/status-research-orange)
![docs](https://img.shields.io/badge/start%20here-GETTING--STARTED.md-2ea44f)

**Tall 3:2 live view achieved on hardware · freeze cause found · the fix awaits one camera test**

[Getting started](docs/GETTING-STARTED.md) · [Status](#-status) · [How it works](#-how-it-works) · [References](docs/REFERENCES.md) · [Legal note](#-legal-note)

</div>

---

Research toward a **3:2 open-gate movie mode** on the Nikon ZR (firmware C 2.00) using
**RAM-only injection** over the camera's stock USB service mode. This repository documents
the whole road: the USB service protocol, the memory-mapping injector, the hook sites in
the firmware, the emulator that models the video pipeline, the camera rounds, the failure
analysis that found the cause of the live-view freeze, the package-format research with
the key recovery method, and the recovery-mode research.

> ### ⚠️ Read this first — the safety model
>
> - 🔒 **Nothing is written to flash.** Every patch lives in RAM. Firmware, settings and
>   files on the camera are never modified on disk.
> - ♻️ **A power cycle clears everything.** Switch off and on → 100 % stock again.
>   If the power switch ever hangs while a patch is active, battery out and back in
>   does the same.
> - 🧊 The patch can **freeze the live view while active** — the known failure mode of
>   this research, always recoverable as above, never damaging the camera.
> - 🖥️ The injection rides the stock USB service interface (PTP/MTP), the same channel
>   Nikon's own updater uses. Nothing happens without the operator at the camera.

This is the same class of work as the Sony homebrew and Magic Lantern communities:
research on hardware the community owns, RAM patches, no flashing.

## 📊 Status (2026-12-07)

| ✅ / 🧪 / ❌ | Item | State |
| :---: | --- | --- |
| ✅ | USB service protocol (`F033` RAM writes, `F032` reads) | working, proven on hardware |
| ✅ | RAM injector (page remap stub + MMU) | working, proven on hardware |
| ✅ | 21 hook sites mapped and unit-tested | Unicorn runs the real firmware code |
| ✅ | Emulator: full video pipeline with the hooks | boots C 2.00, records clips |
| 🧪 | 13 pipeline hooks on camera | **tall 3:2 live view achieved**, then a freeze |
| 🔍 | **Cause of the freeze** | **found**: the AF area is still converted with the 16:9 geometry, so the focus rectangle leaves the coordinate range — the exact failure the proven Z 8 patch fixed (their issue #57) |
| 🧪 | AF geometry fix (5 sites) | built, unit-tested, emulator-proven; **camera test pending** |
| ❌ | Sensor-mode record swap (2 earlier designs) | fails on the camera (instant stop); abandoned |
| ✅ | Package-key recovery (read-only, no flash) | working; method and tools published, the key file withheld |
| 🗺️ | Playback + remaining AF sites | mapped on the reference patches, not yet ported |

## 🧭 Getting started

**Three tracks**, no camera required for the first one:

| Track | You need | You get |
| --- | --- | --- |
| **A. Code & tests** | Python 3.12 | the patch builder, Unicorn tests on real firmware code, the twin finder |
| **B. Camera rounds** | a ZR on C 2.00 + the key | service-mode reads/writes, live experiments |
| **C. Emulator** | a Linux host | the full video pipeline with patch plans, zero camera risk |

Everything else — the rules, the first two steps (get the package, get the key), the
reading order and the open tasks — is in **[docs/GETTING-STARTED.md](docs/GETTING-STARTED.md)**.

## 🔬 How it works

```text
Nikon ZR (USB, stock service mode)
   │  F033: RAM writes through a page-remap stub (MMU)
   ▼
21 hook sites in the firmware (a code cave + gate word)
   │  plan · clusters · size · AF geometry · file words
   ▼
the sensor already scans the full height in movie mode
   │  the window words only decide which rows are "the image"
   ▼
6048 × 4032 open gate — the AF must follow in 3:2 (the fix)
```

The emulator (`tools/zr_video_record.py` on the [zr-qemu](https://github.com/WonderLantern/zr-qemu)
fork) boots C 2.00 and records clips with the patch plans active — the pre-camera test
bench. It has a stock sensor input and no lens data, so the camera decides the rest.

## 📁 Repository layout

```
tools/            USB session/sender · RAM injector · patch builder · emulator driver ·
                  thread-table reader · AF twin finder · package key search and decryptor
patches/          the ARM64 hook assembly (the code cave)
tests/            unit tests (Unicorn executes real firmware code; no camera needed)
notes/            research notes and dated session logs (the working diary)
docs/             protocols · procedures · recovery research · key recovery ·
                  REFERENCES.md (the community projects) · GETTING-STARTED.md
research_notes/   recovery boot-path research
```

## 🚧 Limitations

**One AI agent did this work.** The whole repository — the tools, the analysis, the
camera procedures, the notes — was produced with a single assistant: **GLM 5.4** running
in the ZCode agent harness.

- Early planning phases used a Gemini-based coding agent (Google Antigravity). Once the
  work moved to firmware reverse engineering, memory injection and key recovery, that
  agent stopped being usable for these steps.
- Claude was not usable for this work either. ChatGPT was not tried.
- The cause is the task itself. Reverse engineering camera firmware sits in a zone that
  most commercial assistant policies decline (license restrictions, dual-use concerns).
  Expect the same friction if you repeat this work with other assistants.
- Practical consequence: progress ran at the speed of one model and one operator. The
  heavy lifting that does not depend on an assistant — Ghidra, Unicorn, capstone, the
  QEMU emulator — is all open and local, and it is where most of the certainty in this
  repository comes from.

## 🙏 Credits

This research stands on the community's shoulders — every project and what it taught us
is in **[docs/REFERENCES.md](docs/REFERENCES.md)**:

[WonderLantern](https://github.com/WonderLantern) (zr-qemu · Fenestra) ·
[RdWing/z63patch](https://github.com/RdWing/z63patch) ·
[XinmiaoZhao/NikonFirmwarePatch](https://github.com/XinmiaoZhao/NikonFirmwarePatch) ·
[ArcaneLantern](https://github.com/ArcaneLantern) ·
[nightglasses/z7ii-qemu](https://github.com/nightglasses/z7ii-qemu) ·
[Ran-ying/Z63](https://github.com/Ran-ying/Z63) · Nikon's own GPL Linux sources ·
and the CHDK / Magic Lantern tradition. No code is copied from any of them.

## ⚖️ Legal note

The Nikon firmware is distributed under a license agreement that restricts reverse
engineering and modification. This project publishes research and host-side tools only;
it does not distribute any Nikon file. Everything documented here was done on the
author's own camera. This is not legal advice.

## 🔒 Withheld on purpose

The recovered key **file** (48 bytes) is not published. The method that recovers it is
documented and the tools are here ([`docs/key-recovery-r5.md`](docs/key-recovery-r5.md));
anyone with a camera can re-derive the key from that read. Distributing the key bytes is
a different act than describing the method, so the file stays out of Git.
