# Nikon ZR C 2.00 testing and research

**[项目交接与接手顺序](PROJECT_HANDOFF.md)** · 开发已暂停。先核对启动输入与原生菜单，再验证 P0 全部原厂语言。文末附公开文件校验方法与九层宿主源码复建顺序。

**Status · 2026-12-30 UTC**

No Nikon application has booted in these tests. This directory contains host-side tools, independently written ARM64 tests and anonymized observations. It contains no camera firmware, private camera data or installable update.

**没有可刷写的 ZR 改版固件。** 仍缺获授权的独立 MAIN 和同源机身输入。模拟器已编译，H.265 实验使用合成图独立完成。尼康原生菜单、全部语言、机内 S-Log3、Open Gate、双增益、无线分享、安装和恢复均未在 ZR 上验证。

## 研究记录

| 主题 | 说明与证据 |
| --- | --- |
| 原生菜单操作 | [机背菜单键与 M 对照](docs/zr-menu-access.md) · [三版按键源码和手册核对](dev/c200/menu-access/verification.json) · 原生 PHOTO 模式可分别发送 I 和 M，未启动 MAIN 或观察 LCD 响应。 |
| 尼康公开组件 | [六版开源归档对照](docs/zr-public-components.md) · [文件与摘要](dev/c200/airdrop/public-components.json) · 未发现独立 MAIN。分享驱动不符，系统翻译不能计入原生语言。 |
| 16∶9 H.265 10 位主片 | [逐点插值与线性缩小](docs/zr-area14.md) · [编译期核对](dev/c200/area14/verification.json) · 模拟器支持九种尺寸组合的可选实验。未录制主片。 |
| P0 原厂语言 | [原始名称、方向与选中项](docs/zr-language-names.md) · [指南样本摘要](dev/c200/airdrop/language-names.json) · 尚未取得机身可选语言列表。 |
| MAIN 冷启动与姿态模型 | [复位前的输入核对](docs/zr-boot-registration.md) · [构建记录](dev/c200/boot-registration/verification.json)。两套 Mac 宿主构建一致。第 5 版可核对登记、色条和姿态模型采样，原生菜单仍待验证。 |
| 原厂 Log3G10 与主片录制 | [色调回读与曲线对照](docs/zr-recorder-tone.md) · [逐帧接收记录](dev/c200/integrated/zr_record10.h) · [停录后的主片头部和时序](docs/zr-primary-headers.md)。56 对合成材料只用于核对参数与时序，机内直录 S-Log3 尚未验证。 |
| MAIN 与重启记录 | [七个仓库的文件名记录](docs/zr-main-names.md) · [Z50II、Zf 的记录和菜单复核](docs/zr-menu-continuity.md) · 在同一屏记录列表和实选标记，按服务的画面序号核对重启过程。仍缺获授权的独立 MAIN 和配套输入。 |
| P0 菜单与设置恢复 | [逐版保存和重设核对](docs/zr-menu-storage.md) · [列表副本](dev/c200/integrated/zr_native_menu.h)保留本次读到的原顺序与选中项。销售地区和实际可选语言仍未知。 |
| 机内 S-Log3 | [Z8 卡内样本与两种计算](docs/zr-record-colour.md) · 168 个区域中 58 个更接近、28 个更远。保留原计算，尚未在 ZR 录制。 |
| 高速预拍 | [ZR 与 Z8 的差别、两卡写入及回放](docs/zr-burst-storage.md) · 6 张 RAW 与 11 份 JPEG 文件头用于结构对照。尚未实拍 RAW 预拍或发送照片。 |
| 主片尺寸与读出区域 | [21 个 H.265 档与线性缩小](docs/zr-scaled-main10.md) · 14 组小图通过编译期像素对照。实际读出区、帧率和卡内码流仍待确认。 |
| 同次曝光双增益 | [两路输入到 S-Log3 打包](docs/zr-paired-rows.md) · [两档重叠的 7 个工作 ISO](docs/zr-base-iso.md) · 两套编译器逐字节核对 9 组算例。仍缺机身同步读出、标定与卡内主片。 |
| 设置与重启 | [回放核对与 MAIN 分叉追踪](docs/zr-settings-replay.md) · 第 4 版回执区分设置写入、模拟器回放和屏幕实选。四套宿主只核对了源码与构建，未启动原生菜单。 |
| 原生语言复核 | [33 份指南的插图复用](docs/zr-language-review.md) · [逐帧对照源码](dev/c200/menu-review/) · 记录同次切入、保存重启、前后各四类画面和切回。尚未取得原生会话，机内语言全集未知。 |
| H.265 和全高内容 | [等级、时钟与 346 帧合成对照](docs/zr-hevc-levels.md) · [独立检查源码](dev/c200/hevc/) · [Fenestra 的验证范围](docs/zr-language-review.md) |
| 主片的线性输入 | [有效区与 S-Log3 像素](docs/zr-bayer-main10.md) · [单路与双路接口](dev/c200/integrated/zr_bayer.h) · [色块对照](dev/c200/integrated/zr_bayer_colour_check.inc) · 仅核对到编码前，未录制主片 |
| 私有输入准备 | [缺启动记录时复用六项文件](docs/zr-six-inputs.md) · [独立入口](dev/c200/native/menu_set.py) · [资源校验](dev/c200/native/inputs.py) · 仍需经核对的原版 MAIN，未启动 |
| P0 菜单启动 | [拍照模式、镜头与 LCD 刷新](docs/zr-menu-boot.md) · [尼康、RED 与 Z8 工具范围](docs/zr-gui-dec29.md#开发工具能否提供-main) · [宿主增量](dev/c200/menu-boot/menu-boot.patch) · [三种组合的静态核对](dev/c200/menu-boot/verification.json) |
| 3∶2 全高取景 | [裁切与边缘对照](docs/zr-gate14.md) · [模拟器增量](dev/c200/gate14/grid14.patch) · [合成场景源码](dev/c200/gate14/gate14.S) · [静态核对](dev/c200/gate14/verification.json) |
| 双增益和主片精度 | [算例、限制与接口变化](docs/zr-dual-gain.md) · [融合代码](dev/c200/integrated/zr_gain.cpp) · [10 位核对](dev/c200/integrated/zr_gain_colour_check.inc) · [版本核验](dev/c200/airdrop/verification.json) |
| H.265 有效精度 | [两组灰阶与逐帧核对](docs/zr-main10-chart.md) · [增量补丁](dev/c200/chart10/chart10.patch) · [测量方法](dev/c200/chart10/chart10_evidence.py) · [构建与核对](dev/c200/chart10/verification.json) |
| MAIN 与 P0 语言 | [同名输入时间线和完整系统证据](docs/zr-language-review.md) · [原厂选择与译稿分离](dev/c200/integrated/zr_language.h) · [逐语种复核](dev/c200/menu-review/) · [核验记录](dev/c200/menu-review/verification.json) |
| 基础 ISO | [R3D NE、H.265 与基础档证据](docs/zr-base-iso.md) · [基础档接口](dev/c200/integrated/zr_iso.h) · [回读检查](dev/c200/integrated/zr_iso_contract.inc) |
| 录像菜单与 10 位图像写入 | [语言回读和画面布局](docs/zr-menu-main10.md) · [跨分块写入](dev/c200/integrated/zr_model10.inc) · [颜色核对](dev/c200/integrated/zr_colour_check.inc) |
| zr-gui 12 月 29 日更新 | [MAIN、语言与主片核对](docs/zr-gui-dec29.md) · [合并后的宿主补丁](dev/c200/gui29/zr-gui-dec29.patch) · [两次构建与静态检查](dev/c200/gui29/verification.json) |
| 分享与拍摄功能集成 | [JPEG 回执与再次发送](docs/zr-photo-share.md) · [MAIN 来源、真机边界与构建](docs/zr-airdrop-main.md) · [统一接口](dev/c200/integrated/zr_control.h) · [源码和编译核对](dev/c200/airdrop/verification.json) · [历史比对](dev/c200/airdrop/provenance.json) |
| zr-gui 12 月 28 日更新 | [MAIN、机身输入与验证顺序](docs/zr-gui-c200-inputs.md) · [上游与文件身份](dev/c200/inputs28/provenance.json) · [第二份补丁](dev/c200/inputs28/zr-gui-inputs.patch) · [静态复核](dev/c200/inputs28/verification.json) |
| ZR 主片录制 | [H.265 10 位接入与限制](docs/zr-h265-record.md) · [模拟器补丁](dev/c200/record/zr-gui-main10.patch) · [14 位场景](dev/c200/record/scene14.S) · [构建核对](dev/c200/record/build-evidence.json) |
| Z8 功能向 ZR 移植 | [实现范围与编译](docs/zr-in-camera.md) · [S-Log3](dev/c200/color/zr_log.cpp) · [裁切与反挤压](dev/c200/capture/zr_frame.cpp) · [预拍](dev/c200/capture/zr_preroll.cpp) · [监看 LUT 对照](dev/c200/color/preview-check.tsv) |
| 11 月 28 日登记表与 MAIN | [采表时间能确定什么](docs/zr-inventory-sources.md) · [14 行对照](evidence-c110/registry-dates.tsv) · [提交、时刻和核对范围](evidence-c110/registry-timeline.json) |
| 输入表第 117–120 行 | [另外三项的来历](docs/zr-inventory-sources.md#11-月-29-日输入表逐项追查) · [21 行文件名对照](evidence-c110/inventory-locations.tsv) · [核对范围和数据](evidence-c110/inventory-sources.json) |
| 交给 Antigravity 之前的准备情况 | [前七项与文件清单](docs/zr-handoff-records.md) · [27 份笔记](evidence-c110/pre-handoff.tsv) · [公开快照和渠道](evidence-c110/pre-handoff-scope.json) |
| 两份交接文档与 MAIN | [第 55、56 和 104 行](docs/zr-handoff-records.md) · [10 处路径记录](evidence-c110/handoff-pair.tsv) · [段落与历史核对](evidence-c110/handoff-pair-scope.json) |
| 交接文档第 6.1 节与项目归属 | [7 行引用](evidence-c110/handoff-citations.tsv) · [9 个仓库](evidence-c110/handoff-repos.tsv) · [核对范围](evidence-c110/handoff-scope.json) |
| 第 34 行之前的 MAIN 记录 | [历史核对](docs/zr-prefix-history.md) · [19 条逐项对照](evidence-c110/prefix-rows.tsv) · [公开历史与统计](evidence-c110/prefix-history.json) |
| C 2.00 独立 MAIN 与更新包 | [三处登记和输入要求](docs/zr-target-inputs.md) · [文件对照](evidence-c110/target-identities.tsv) · [核对数据](evidence-c110/target-inputs.json) |
| ZR C 2.00 分支的支持范围 | [结论与时间线](docs/zr-c200-branch.md) · [范围与统计](evidence-c110/c200-support.json) · [249 项提交记录](evidence-c110/c200-timeline.tsv) · [12 次自动检查](evidence-c110/c200-ci.tsv) |
| 第 20 行与 `build.json` | [生成证据和版本判断](docs/zr-build-record.md) · [静态观察](evidence-c110/build-record-observations.json) · [时间范围统计](evidence-c110/build-record-scopes.tsv) |
| 启动验证计划与两份 JSON | [来源、机型与时间](docs/zr-plan-origin.md) · [核对记录](evidence-c110/plan-origin.json) · [908 个提交的分组统计](evidence-c110/plan-history.tsv) |
| C 1.10 旧名与第 18 行 | [引文核对和 Z8 标签更正](docs/zr-c110-records.md) · [五份笔记及五库版本](evidence-c110/citations.json) · [52 个提交的 README](evidence-c110/root-readmes.tsv) |
| 版本日期和尼康公开归档 | [早期文件记录](evidence-c110/records.json) · [12 份组件清单](evidence-c110/components.tsv) |
| 第 188 行拿什么作对照 | [版本、名称和证据范围](docs/zr-main-reference.md) · [逐行核对及四份清单的最早提交](evidence-reference/references.json) |
| 11 月 28 日的验证表和 MAIN 来源 | [逐行核对与本地输入来源](docs/zr-main-provenance.md) · [三次 GitHub 目录、忽略规则与版本预检](evidence-provenance/provenance.json) |
| 11 月 28–29 日的文件与画面 | [MAIN 到版本页的证据](docs/zr-main-receipts.md) · [三次快照](evidence-receipts/history.json) · [公开附件计数](evidence-receipts/channels.json) · [复核工具](dev/c200/main_source/verify_receipts.py) |
| 原版会话与新启动检查 | [Linux](evidence-receipts/linux.json) · [macOS](evidence-receipts/macos.json) · [第一套结束复核](evidence-receipts/first-final.json) · [第二套结束复核](evidence-receipts/final.json) · [真实输入](evidence-portable/retry.json) |
| 11 月 28–29 日与 zr-qemu | [上游与原版会话实测](docs/zr-main-upstream.md) · [Git 对象](evidence-upstream/history.json) · [工作流](evidence-upstream/ci.json) · [复核工具](dev/c200/main_source/verify_upstream.py) |
| 无固件输入对照 | [旧容器](evidence-upstream/legacy.json) · [修复后的 Linux](evidence-upstream/linux.json) · [macOS 与原版入口](evidence-upstream/macos.json) · [独立主程序预检](evidence-portable/retry.json) |
| 11 月 28–29 日与 zr-gui | [署名、主机条件与完整报告](docs/zr-main-author.md) · [历史对照](evidence-author/timeline.json) · [账号与事件](evidence-author/accounts.json) · [原版服务](evidence-author/host.json) |
| 原版主机和临时虚拟卡 | [首版模拟器重编](evidence-author/pristine.json) · [独立复测](evidence-author/pristine-repeat.json) · [原版源码核对与构建](dev/c200/main_source/author_stock.py) |
| 项目时序调整版 | [第一套](evidence-author/trace.json) · [第二套](evidence-author/trace-cold.json) · [目录扫描](evidence-author/folder.json) · [公开插图对照](evidence-author/screens.json) · [复验入口](dev/c200/main_source/author.py) |
| 11 月 28 日版本对照 | [清单和证据边界](docs/zr-main-portable.md) · [六份输入文档](evidence-portable/documents.json) · [发行附件核对](evidence-portable/channels.json) |
| 同进程冷启动 | [三种装载布局](evidence-portable/cold.json) · [空屏对照](evidence-portable/blank.json) · [真实入口预检](evidence-portable/retry.json) |
| MAIN 和 Z8 验证 | [本轮结论与复验](docs/zr-main-input.md) · [两批报告去重](evidence-input/menus.json) · [公开范围](evidence-input/scope.json) · [上游输入反例](evidence-input/controls.json) |
| QEMU 独立重编 | [同机的六次重编对照](docs/zr-main-input.md#独立重编) · [构建结果与文件指纹](evidence-input/rebuild.json) |
| 双文件装载与预检 | [两种布局、八组测试](evidence-input/paired.json) · [新版与旧版对照](evidence-input/clean.json) · [九项真实入口检查](evidence-input/retry.json) |
| 11 月 28 日来源追查 | [本次结论和使用说明](docs/zr-nov28.md) · [八项输入检查](evidence-nov28/retry.json) · [空屏反例](evidence-nov28/blank.json) |
| 语言巡检 | [原厂保存表](evidence-nov28/guide-tables.json) · [混排识字实测](evidence-nov28/ordered.json) · [逐行核对](dev/c200/d25/language_cycle.py) |
| 独立 MAIN 的来源 | [完整报告](docs/zr-main-source.md) · [三套公开修订](evidence-main/history.json) · [渠道检查](evidence-main/discovery.json) |
| QEMU 和 zr-gui 装载 | [六项自写程序对照](evidence-main/span.json) · [十一项输入检查](evidence-main/retry.json) · [核对程序](dev/c200/main_source/verify.py) |
| 原生菜单准备 | [当前可核对的早期记录](docs/zr-before-nov29.md) · [文件表和发行附件](dev/c200/before/public-lineage.json) · [八项资源](docs/zr-input-origins.md) · [五项机身参数实验](docs/zr-five-model.md) · [版本页记录复查](docs/zr-d25-boot.md) |
| 语言与机内录像 | [研究范围和验收条件](docs/zr-release-direction.md) · [语言预检](checks/language-preflight.json) · [样片元数据](checks/iso.json) |

P0 目标是覆盖所有原厂支持语种。尼康[语言说明](https://onlinemanual.nikonimglib.com/zr/zh-cn/09-06-04.html)指出选项因原销售地而异。独立库编译期核对 7 个假设标识的 49 种选择组合。离线页按原名逐项记录切入、四类画面、保存重启和切回。尚无本次尼康原生菜单画面，机内可选列表、切换和重启保持仍待验证。3∶2 Open Gate、双基础 ISO 切换与锁定、同一次曝光双增益融合、机内 S-Log3 均为后续验证目标。

## Offline verification

Run from the repository root with Python 3.12. The checks below read the archived records, run no camera application and require no camera files.

```sh
cd research/c200
shasum -a 256 -c SHA256SUMS
python3.12 -I -B dev/c200/main_source/verify_receipts.py evidence-receipts
python3.12 -I -B dev/c200/main_source/verify_upstream.py evidence-upstream
python3.12 -I -B dev/c200/main_source/verify_author.py evidence-author
python3.12 -I -B dev/c200/main_source/verify_cold.py evidence-portable
python3.12 -I -B dev/c200/main_source/verify_input.py evidence-input
python3.12 -I -B dev/c200/main_source/verify.py evidence-main
python3.12 -I -B dev/c200/before/verify.py evidence-before
python3.12 -I -B dev/c200/five/verify.py evidence
python3.12 -I -B dev/c200/origins/verify.py sources-check
python3.12 -I -B dev/c200/d25/verify.py previous
```

For the test suite, use a Python 3.12 environment with pytest. If installing dependencies, the pip step needs access to the pinned packages. The tests themselves run offline. Revision `f6ba3e7` recorded 999 passing tests. Subsequent documentation updates did not rerun the suite.

```sh
python3.12 -m venv .venv
.venv/bin/python -I -m pip install --require-hashes -r requirements.txt
.venv/bin/python -I -B -m pytest -q tests
```

## Reproducing the board tests

The [November receipt study](docs/zr-main-receipts.md#如何复核) uses two clean Git checkouts and an original counter program. Its Linux and macOS tests run the archived session manager. The separate end-of-run controls check for changes to temporary files after execution begins.

The [upstream checks](docs/zr-main-upstream.md#如何复核) compare the fixed Git trees, run negative input tests on Linux and macOS and independently exercise both historical host modes with the application absent. The last ten local preflights matched the earlier portable record exactly and reuse that file.

The [GUI tests](docs/zr-main-author.md#如何复核) distinguish an HTTP status response from a running guest. The optional `--trace` control uses only an empty directory and a test pattern. It runs a locally qualified QEMU build and checks where it stops. The optional `--pristine` check uses the pinned QEMU source archive, rebuilds the original zr-gui board, and repeats the file checks with a temporary blank virtual card. The historical screenshots are a separate recognition test.

See the [cold-start notes](docs/zr-main-portable.md#复验方法) for the six-document comparison and the numeric controls. The cold-start test accepts no camera files. A separate menu attempt requires an independently authorized C 2.00 MAIN. The launcher checks file identity and defaults to preflight only.

For a fresh emulator build see the [Apple Silicon build notes](docs/zr-five-model.md#独立复验包中保留本机构建). The `--span-test` diagnostics need that build and the public simulator dependencies. They do not accept a camera file. `--load-only` is a separate opt-in check for an authorized, independently prepared application and matching inputs. It leaves CPUs paused and checks the file registrations before exit. The ordinary Nikon update package cannot satisfy the MAIN check.

The public-history audit uses three locally available complete Git object sets at the revisions in [the inventory](evidence-main/history.json). Those repositories, third-party camera files, build caches, test programs compiled at runtime and machine identifiers are excluded from this publication. Third-party notices are in [upstream/](upstream/).

**Please keep firmware, camera-specific files, recordings and private logs out of issues and pull requests.** The results apply only to the stated tests and configurations.
