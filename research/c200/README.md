# Nikon ZR C 2.00 testing and research

**Status · 2026-12-24**

No Nikon application has booted in these tests. This directory contains host-side tools, independently written ARM64 tests and anonymized observations. It contains no camera firmware, camera-specific calibration data or installable update.

**本机仍缺获授权的 ZR C 2.00 独立 MAIN，尚未启动尼康应用。** 已对照 11 月 28 日的记录、zr-gui 和两批 Z8 菜单报告。新入口在检查模拟器前识别显式指定的更新件和不匹配的主程序。自写 ARM64 程序在两种布局中均读到第二个测试文件的末字节，原生菜单及机内全语言仍待实测。

## 研究记录

| 主题 | 说明与证据 |
| --- | --- |
| MAIN 和 Z8 验证 | [本轮结论与复验](docs/zr-main-input.md) · [两批报告去重](evidence-input/menus.json) · [公开范围](evidence-input/scope.json) · [上游输入反例](evidence-input/controls.json) |
| QEMU 独立重编 | [同机的六次重编对照](docs/zr-main-input.md#独立重编) · [构建结果与文件指纹](evidence-input/rebuild.json) |
| 双文件装载与预检 | [两种布局、八组测试](evidence-input/paired.json) · [新版与旧版对照](evidence-input/clean.json) · [九项真实入口检查](evidence-input/retry.json) |
| 11 月 28 日来源追查 | [本次结论和使用说明](docs/zr-nov28.md) · [八项输入检查](evidence-nov28/retry.json) · [空屏反例](evidence-nov28/blank.json) |
| 语言巡检 | [原厂保存表](evidence-nov28/guide-tables.json) · [混排识字实测](evidence-nov28/ordered.json) · [逐行核对](dev/c200/d25/language_cycle.py) |
| 独立 MAIN 的来源 | [完整报告](docs/zr-main-source.md) · [三套公开修订](evidence-main/history.json) · [渠道检查](evidence-main/discovery.json) |
| QEMU 和 zr-gui 装载 | [六项自写程序对照](evidence-main/span.json) · [十一项输入检查](evidence-main/retry.json) · [核对程序](dev/c200/main_source/verify.py) |
| 原生菜单准备 | [历史时间线](docs/zr-before-nov29.md) · [八项资源](docs/zr-input-origins.md) · [五项机身参数实验](docs/zr-five-model.md) · [版本页记录复查](docs/zr-d25-boot.md) |
| 语言与机内录像 | [研究范围和验收条件](docs/zr-release-direction.md) · [语言预检](checks/language-preflight.json) · [样片元数据](checks/iso.json) |

多语言 P0 覆盖所有原厂支持语种。尼康[语言说明](https://onlinemanual.nikonimglib.com/zr/zh-cn/09-06-04.html)指出选项因原销售地而异。现有复验涵盖指南文本和图片的判读，机内可选列表、切换和重启保持仍待验证。3∶2 Open Gate、双基础 ISO 切换与锁定、同一次曝光双增益融合、机内 S-Log3 均为后续验证目标。

## Offline verification

Run from the repository root with Python 3.12. The checks below read the archived records, run no camera application and require no camera files.

```sh
cd research/c200
shasum -a 256 -c SHA256SUMS
python3.12 -I -B dev/c200/main_source/verify_input.py evidence-input
python3.12 -I -B dev/c200/main_source/verify.py evidence-main
python3.12 -I -B dev/c200/before/verify.py evidence-before
python3.12 -I -B dev/c200/five/verify.py evidence
python3.12 -I -B dev/c200/origins/verify.py sources-check
python3.12 -I -B dev/c200/d25/verify.py previous
```

For the test suite, use a Python 3.12 environment with pytest. If installing dependencies, the pip step needs access to the pinned packages. The tests themselves run offline. The release check covered 806 tests in this directory.

```sh
python3.12 -m venv .venv
.venv/bin/python -I -m pip install --require-hashes -r requirements.txt
.venv/bin/python -I -B -m pytest -q tests
```

## Reproducing the board tests

For a fresh emulator build see the [Apple Silicon build notes](docs/zr-five-model.md#独立复验包中保留本机构建). The `--span-test` diagnostics need that build and the public simulator dependencies. They do not accept a camera file. `--load-only` is a separate opt-in check for an authorized, independently prepared application and matching inputs. It leaves CPUs paused and checks the file registrations before exit. The ordinary Nikon update package cannot satisfy the MAIN check.

The public-history audit uses three locally available complete Git object sets at the revisions in [the inventory](evidence-main/history.json). Those repositories, third-party camera files, build caches, test programs compiled at runtime and machine identifiers are excluded from this publication. Third-party notices are in [upstream/](upstream/).

**Please keep firmware, camera-specific files, recordings and private logs out of issues and pull requests.** The results apply only to the stated tests and configurations.
