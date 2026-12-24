# Nikon ZR C 2.00 testing and research

**Status · 2026-12-24**

No Nikon application has booted in these tests. This directory contains host-side tools, independently written ARM64 tests and anonymized observations. It contains no camera firmware, camera-specific calibration data or installable update.

**本次实测没有进入尼康原生菜单。** 六次等长程序实验验证了模拟器的输入长度和末字节对照。十一项真实输入检查均因缺少可用的独立 MAIN 而停止。尚无机内语言切换、录像模式或固件安装的验证结果。

## 研究记录

| 主题 | 说明与证据 |
| --- | --- |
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
python3.12 -I -B dev/c200/main_source/verify.py evidence-main
python3.12 -I -B dev/c200/before/verify.py evidence-before
python3.12 -I -B dev/c200/five/verify.py evidence
python3.12 -I -B dev/c200/origins/verify.py sources-check
python3.12 -I -B dev/c200/d25/verify.py previous
```

For the test suite, use a Python 3.12 environment with pytest. If installing dependencies, the pip step needs access to the pinned packages. The tests themselves run offline. The release check covered 692 tests in this directory.

```sh
python3.12 -m venv .venv
.venv/bin/python -I -m pip install --require-hashes -r requirements.txt
.venv/bin/python -I -B -m pytest -q tests
```

## Reproducing the board tests

For a fresh emulator build see the [Apple Silicon build notes](docs/zr-five-model.md#独立复验包中保留本机构建). The `--span-test` diagnostics need that build and the public simulator dependencies. They do not accept a camera file. `--load-only` is a separate opt-in check for an authorized, independently prepared application and matching inputs. It leaves CPUs paused and checks the file registrations before exit. The ordinary Nikon update package cannot satisfy the MAIN check.

The public-history audit uses three locally available complete Git object sets at the revisions in [the inventory](evidence-main/history.json). Those repositories, third-party camera files, build caches, test programs compiled at runtime and machine identifiers are excluded from this publication. Third-party notices are in [upstream/](upstream/).

**Please keep firmware, camera-specific files, recordings and private logs out of issues and pull requests.** The results apply only to the stated tests and configurations.
