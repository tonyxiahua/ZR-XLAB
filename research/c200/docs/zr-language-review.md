# ZR C 2.00 主程序来源与原生语言复核

2026-12-30 UTC · [Z50II 与 Zf 线索、跨启动检查](zr-menu-continuity.md) · [文件名、版本与构建核验](../dev/c200/menu-review/verification.json) · [语言接口](../dev/c200/integrated/zr_language.h) · [集成状态](zr-airdrop-main.md) · [保留原名与方向](zr-language-names.md)

**尚不能刷写。** 本轮查到一条早于 zr-airdrop 的同名记录，仍缺有明确使用许可的独立 MAIN 和同源机身资料。尚未在模拟器中进入尼康原生菜单。原厂语种总数、机内 S-Log3 录制、真机安装和恢复都未验证。

## zr-c200-main.bin 在哪里先出现

下表只比较 Git 提交时间。它能说明公开历史中各版本的先后，无法确定文件的创建时间、作者取得它的时间或仓库首次公开的时刻。

| 时间（UTC） | 公开文档 | 可核对的事实 |
| --- | --- | --- |
| 12 月 27 日 11:55:18 | [直接父提交的目录](https://github.com/WonderLantern/Fenestra/tree/b9353b91a8ca5ec8f59355f7ce930e54803f6a10) | 19 份 Markdown 均未出现该文件名。 |
| 12 月 27 日 12:00:46 | [Fenestra 的目标表](https://github.com/WonderLantern/Fenestra/blob/50c7150fdd1252d64e5e872a7103f8af2818dada/README.md#L19-L20) | ZR C 2.00 这一行声明原生菜单支持。同一提交有两份文档把同名文件当作已有输入。 |
| 12 月 28 日 09:46:37 | [zr-airdrop 初始说明](https://github.com/kaconAh/zr-airdrop/blob/a8cefaffd859432387c9d1de49768a1a6f9bb577/BUILD.md#L5-L15) | 比上述提交晚 21 小时 45 分 51 秒。使用者要另备 MAIN。不能凭同名推断两个作者之间有过文件交接。 |
| 12 月 28 日 17:31:05 | [Fenestra 目标身份](https://github.com/WonderLantern/Fenestra/blob/4e375cd96538760515b5cf560018fb4674b5008c/targets/zr-c200.json#L7-L12) | 从 12 月 26 日基线前进 88 个提交后，仍指向 [89,067,221 字节的同一摘要](zr-airdrop-main.md)。[发布范围](https://github.com/WonderLantern/Fenestra/blob/4e375cd96538760515b5cf560018fb4674b5008c/docs/publication.md#L17)要求原始相机文件留在本地。 |

以 `release/v1.0` 的 `4e375cd` 为终点，检查可达的 338 个提交（第一父链 337 个），逐树列出 21 个 Markdown 路径上的 6,298 个文件记录。按 Git 对象去重得到 329 份文档版本，忽略大小写比较三个完整文件名。15 份中共出现 35 次 `zr-c200-main.bin`，分布在 5 个路径。共有 52 个提交的目录树保留了这个名字。`eg2210_0200i0.b` 和 `main-c200.bin` 在此范围内均未命中。未将代码、历史之外的讨论或其他分支计入，也未将这些数字解释成独立启动次数。

[验证记录](https://github.com/WonderLantern/Fenestra/blob/4e375cd96538760515b5cf560018fb4674b5008c/docs/validation.md#L46-L49)在通用虚拟平台报告 5 个目标通过。完整系统只列 ZR C 1.10（81.93 秒）和 Z9 C 5.32（122.49 秒）。[同次 CI](https://github.com/WonderLantern/Fenestra/actions/runs/52348189065)的 Linux 与 Windows 两项为合成检查，查询时没有归档件。[原作者保留实机未验证标记](https://github.com/WonderLantern/Fenestra/blob/4e375cd96538760515b5cf560018fb4674b5008c/docs/validation.md#L5)。现有记录无法复核 ZR C 2.00 本次冷启动的屏幕、操作与输入身份。

## 12 月 30 日核对的 C 2.00 支持范围

从 `4e375cd` 到 [`8317805`](https://github.com/WonderLantern/Fenestra/compare/4e375cd96538760515b5cf560018fb4674b5008c...8317805cdf4547b197c20a0be3e7b9275f984319)，逐次比较九次提交，合计 57 个不同路径发生变化。十棵树的 [ZR C 2.00 目标文件](https://github.com/WonderLantern/Fenestra/blob/8317805cdf4547b197c20a0be3e7b9275f984319/targets/zr-c200.json)均为同一个 Git 对象 `c894391ce474b8c14f01adcdaa150c79c03e64d5`。[构建输入](https://github.com/WonderLantern/Fenestra/blob/8317805cdf4547b197c20a0be3e7b9275f984319/README.md#L35-L42)仍要自备 `zr-c200-main.bin`。[发布范围](https://github.com/WonderLantern/Fenestra/blob/8317805cdf4547b197c20a0be3e7b9275f984319/docs/publication.md#L17)把原厂镜像留在本地。

| 哪一层 | 能确认的范围 |
| --- | --- |
| [公开构建](https://github.com/WonderLantern/Fenestra/actions/runs/52641662981) | Windows 和 Linux 的 synthetic 作业通过。[另一次构建](https://github.com/WonderLantern/Fenestra/actions/runs/52641674428/attempts/2)的 Windows 作业通过，Linux 在代码变异测试步骤失败。12 月 30 日 01:00 UTC 查询两次运行的归档数均为 0。[任务定义](https://github.com/WonderLantern/Fenestra/blob/8317805cdf4547b197c20a0be3e7b9275f984319/.github/workflows/source-tests.yml)没有交付 ZR 主程序。 |
| [上游模拟验证](https://github.com/WonderLantern/Fenestra/blob/8317805cdf4547b197c20a0be3e7b9275f984319/docs/validation.md#L46-L49) | 作者报告通用 `virt` 机器 5 项通过，包含 ZR C 2.00。完整相机模拟列出的组合是 ZR C 1.10 和 Z9 C 5.32。该表未展示 ZR C 2.00 冷启动到原生菜单。 |
| [拍摄和菜单接口](https://github.com/WonderLantern/Fenestra/blob/8317805cdf4547b197c20a0be3e7b9275f984319/docs/api-reference.md#L15-L21) | 7 个编解码类别和[最多 64 个模式](https://github.com/WonderLantern/Fenestra/blob/8317805cdf4547b197c20a0be3e7b9275f984319/include/fenestra_video_configuration.h#L13)是通用接口容量。32 个控件选项、128 字节文本空间也无法给出机身语言总数。 |
| [可安装性](https://github.com/WonderLantern/Fenestra/blob/8317805cdf4547b197c20a0be3e7b9275f984319/docs/validation.md#L31-L34) | 产物标注 `flashable = false`。[实机验证](https://github.com/WonderLantern/Fenestra/blob/8317805cdf4547b197c20a0be3e7b9275f984319/docs/validation.md#L80)仍为 `physical_qualified: false`。 |

后续 [`560cc5b`](https://github.com/WonderLantern/Fenestra/compare/8317805cdf4547b197c20a0be3e7b9275f984319...560cc5bb86fde3d26621f9e254af46b09037b1a2) 改动测试超时、进程清理和清单，共 3 个路径。[ZR 目标](https://github.com/WonderLantern/Fenestra/blob/560cc5bb86fde3d26621f9e254af46b09037b1a2/targets/zr-c200.json)仍为同一对象。12 月 30 日 01:20 UTC 核对，[分支](https://github.com/WonderLantern/Fenestra/actions/runs/52650011357)和[合并请求](https://github.com/WonderLantern/Fenestra/actions/runs/52650021538)两次运行的 Windows 和 Linux 作业均通过。两者均无归档。公开引用中 [zr-gui](https://github.com/kaconAh/zr-gui/tree/5d6c120dba52b3dd1d20010b188c6033467cc36e)、[zr-airdrop](https://github.com/kaconAh/zr-airdrop/tree/59548f2c22db7ca12cb0c7918e92a7ac5ad0c055) 和 [Z8 项目](https://github.com/XinmiaoZhao/NikonFirmwarePatch/tree/b01d1a6ab7c4db0db5419e74cc57f4c0366f84cf)主分支未变。原 admbe/zr-qemu 在此轮匿名查询中返回 404，不能据此断言仓库已删除。

上面的模拟结果来自作者文档。本地没有从本次公开资料中取得获授权的独立 MAIN 或同源机身文件，无法复跑原生菜单。

## 全部原厂语言如何计数

[尼康说明](https://onlinemanual.nikonimglib.com/zr/zh-cn/09-06-04.html)指出原销售地影响可选语言。[通用简中指南](https://onlinemanual.nikonimglib.com/zr/zh-cn/03-06.html)首次设定包含语言选择，[中国大陆版](https://onlinemanual.nikonimglib.com/zr/zh-cn-prc/03-06.html)直接核对时区和日期，但仍有[语言章节](https://onlinemanual.nikonimglib.com/zr/zh-cn-prc/09-06-04.html)。[尼康日本 FAQ](https://nij.nikon.com/support/faq/products/article?articleNo=000060296)将当地销售的 ZR 列入日文单语机型，并说明付费多语言服务及海外机型限制。不能从界面或手册用语推定一台机器的销售地。

另查九份区域规格页，包括[日本](https://onlinemanual.nikonimglib.com/zr/ja/15-08.html)、[通用简中](https://onlinemanual.nikonimglib.com/zr/zh-cn/15-08.html)和[大陆简中](https://onlinemanual.nikonimglib.com/zr/zh-cn-prc/15-08.html)。这些页面没有提供可逐项核验的 ZR 原生语言全集。尼康日本对海外购机的原文是部分情况可能无法受理，具体取决于地区规格。机身销售地未知时不套用日本版规则。

上游 [zr-gui 早期注释](https://github.com/kaconAh/zr-gui/blob/4fe4c789905744196f6d0845e966e6e23e1db326/qemu/nikon-z9-lab.c#L13562)和[12 月 29 日版本](https://github.com/kaconAh/zr-gui/blob/5d6c120dba52b3dd1d20010b188c6033467cc36e/qemu/nikon-z9-lab.c#L14877)提到 30 项，未逐项列明语言。[zr-qemu 旧记录](https://github.com/WonderLantern/zr-qemu/blob/a188b3726b91eab6ae7ea217d0550f62887d10cf/tools/zr/zr_ui_language_input.py#L22-L27)只涉及 C 1.10 和 C 1.11。本项目的 [32 套草译](zr-menu-main10.md)覆盖新增文案。以上三处资料都无法给出 C 2.00 各销售版本原生语言的全集。

逐一记录同一机身配置实际可选的名称、顺序、选中状态、各页显示和重启保持。单列固定语言、没有看见语言项、滚动未到底、名称或文字系统不确定的情况。跨地区合并之前保留每一组的原始自称与销售版本依据。仅在能独立确认全集和完成对照后再算覆盖率。

尼康在[产品易用性说明](https://www.nikon.com/company/sustainability/society/customer-satisfaction/)中提到多语言和从右到左的排版，以 ZR 说明竖屏显示。该页没有按国家列出机身语言。[ZR 指南](https://onlinemanual.nikonimglib.com/zr/zh-cn/09-06-43.html)说明自动旋转适用于拍摄和播放显示中的指示。复核时分开看字形、标点、文字方向与竖屏显示，不能假定所有菜单都旋转。

## 33 份指南究竟有几种图

逐页检查 33 个 ZR 本地化目录的插图引用，再直接对所引 SVG 文件计算 SHA-256。相同摘要说明指南复用了同一份文件。不同摘要只能说明文件内容不同，可能仅是排版或元数据有差异。

| 指南页 | 文件 | 这批公开资料的结果 |
| --- | --- | --- |
| [设定菜单](https://onlinemanual.nikonimglib.com/zr/en/09-06.html) | [s0370.svg](https://onlinemanual.nikonimglib.com/zr/en/images/s0370.svg) | 33 份引用，10 种摘要。最大的一组 23 份完全相同。 |
| [首次设定](https://onlinemanual.nikonimglib.com/zr/en/03-06.html) | [s1600.svg](https://onlinemanual.nikonimglib.com/zr/en/images/s1600.svg) | 31 份引用，31 份字节完全相同。其余[日本](https://onlinemanual.nikonimglib.com/zr/ja/03-06.html)和中国大陆简中页均用 `s0616.svg`，这两份文件彼此不同。 |

外部控制软件也不能补齐原厂清单。[libgphoto2 的相机表](https://github.com/gphoto/libgphoto2/blob/4d60d91405612e1889f4dc57e178bf0b6306cd2c/camlibs/ptp2/library.c#L1850-L1875)没有专列 Nikon ZR。其 [Language 定义](https://github.com/gphoto/libgphoto2/blob/4d60d91405612e1889f4dc57e178bf0b6306cd2c/camlibs/ptp2/ptp.h#L2870)标的是 Nikon 1 系列。另一款 Android 监看软件 solo-zr 声明的 [EN 和 RU](https://github.com/ilushahelp-oss/solo-zr/blob/efd7da6d9379abe3ac9b46efc9eba27611249b95/solo-zr/app/src/main/java/app/solozr/locale/AppLanguage.kt#L14-L17)属于应用界面。它的[视频属性表](https://github.com/ilushahelp-oss/solo-zr/blob/efd7da6d9379abe3ac9b46efc9eba27611249b95/solo-zr/core/model/src/main/kotlin/app/solozr/model/UsbDocMoviePropertyInventory.kt#L3-L16)也明确区分文档中的编号与实时机身观测。以上均未提供可加载的 C 2.00 主程序或机身语言选项表。

## 回读和切换

[保存设置与原生列表副本](zr-menu-storage.md)记录了 33 版指南的差异。新增 `zr_language_read_native` 在一次回读中保留实选项和完整列表。载入设置结果不确定时，先用 `zr_language_forget` 使旧选择失效，再重新确认。

[语言逻辑](../dev/c200/integrated/zr_language.inc)已编入独立 ARM64 库。尚无机身驱动绑定，未改地区、字库或原有语言项。

1. 每个控制器每次冷启动新建清零的 `zr_language_session`。调用方串行操作。在空闲或回放时，以空目标调用 `zr_language_follow` 读取实际选中项。每次读取都要提供更新的序号。启动偏好、焦点、缺失或矛盾的选中项不可用。固定语言可以只读，不要求有列表。
2. [旧接口](../dev/c200/integrated/zr_language.h)以标签选择时，仍要求当前语言和目标都有草译。发现原厂语言缺少对应译文会返回 `UNMAPPED`，保留实际观察并清空新增功能的文案指针。没有发出选择请求。这个返回值不代表相机不支持该语言。
3. 要选择刚看到的原厂选项或从缺少草译的语言切回，适配器需保留上一步的完整只读视图。用户明确选择后，在空闲时向 `zr_language_select_native` 传入该视图和从 1 开始的位置。只使用本次已启用的条目。每项必须有经适配器核实的完整标识，长度 1 到 63 个 ASCII 字节。大小写、连字符和下划线允许等价，草译别名不参与匹配。两个地区即使共用文案也要分开选。预览草译或进入、退出回放后都需重读。
4. 对照开机、控制器、上次序号、目录和当前位置，再读现场的权限、列表顺序和当前语言。若目标已选中，直接报告现状。否则 `choose_if_current` 须先原子核对现场，只能请求一次。成功后再读，确认序号递增、列表未变且位置和实选相符。缺译时分别返回 `NATIVE_CURRENT` 或 `NATIVE_CHANGED`，保留空文案。结果不明则清除先前文案和选择依据，重新观察，不自动重试或回滚。
5. 例如，若有两个地区的英语选项和一个尚无草译的选项，先选后者，再切回原来的地区选项。每次都要重新确认列表。上一次的位置不能反复套用，也不能通过选择英语文案代替实选。这里不推测任何地区的实际选项。

[编译期检查](../dev/c200/integrated/zr_language_contract.inc)覆盖 32 套草译的读取，另用 7 个假设标识穷举 49 对起点与目标，含 7 次保持原选项、两种共用译稿的英语标识、无译稿和超过 15 字节的标识。另核对 22 种过期或拒绝条件和 6 种结果不明的情况。两套编译器各拒绝 35 个单独改动语言判断的副本。最初有 4 项只核对最终状态，加查读取次数后才能区分提前停止与多读一次。[记录](../dev/c200/airdrop/verification.json)列出改动、工具链和源码摘要。未运行任何客体。

## 离线核对原生菜单

[拍照启动增量](zr-menu-boot.md)把菜单模式固定为色条，默认使用手动镜头。第 3 至 5 版回执同时检查虚拟时间、LCD 合成与主机刷新进度。第 2 版仅检查取样前后 9 项模型配置。不同版本、镜头或刷新路径不能混用。旧版仍可查看。第 4、5 版额外核对[设置回放](zr-settings-replay.md)，保留模拟器计数与关机时完整写入的设置区数量。第 5 版新增[复位前的登记核对](zr-boot-registration.md)，单独记录姿态模型的活动。

[上阶段的 GUI29](https://github.com/tonyxiahua/ZR-XLAB/blob/f63317b9497fa8ce58cd740c4468cf858392ee02/research/c200/docs/zr-gui-dec29.md)负责在原生菜单模式下采集画面。复核页只读取该版、[主片测量版](zr-main10-chart.md)、[全高采样版](zr-gate14.md)、[HEVC 版](zr-hevc-levels.md)和[登记核对版](zr-boot-registration.md)的原生模式截图与回执。每次切换与重启复核都要求使用同一构建。复核页不连接相机、启动模拟器或生成菜单。用 TypeScript 5.9.3、Node.js 26.15.1、Make 和 OpenSSL 在含有 `dev/c200` 的研究根目录构建。

```sh
out=$(mktemp -d)
make -C dev/c200/menu-review -f build.mk OUT="$out"
```

在支持 Web Crypto、Canvas 与 `createImageBitmap` 的本地浏览器中使用输出的 `review.html`。仅选 `screenshots` 中同名的 PNG 和 JSON，可分批追加。不要选设置、身份文件、机身输入或固件。

- [文件检查](../dev/c200/menu-review/capture.ts)核对指定主机与 MAIN 摘要、10 项输入记录、无英语覆盖、无预设、PNG 及解码后的 RGB。对照使用原始纳秒时间。输入组摘要相同仍不能确认机身来源。回执未经第三方签证，需要保留原始来源和操作者记录。
- [人工判读](../dev/c200/menu-review/review.ts)按同一次启动的帧序、合成计数和像素变化核对七步。依次标记版本行、相邻行、版本行、版本页、版本行、版本页、版本行。版本页分两行照抄标题和 C 2.00。重复画面、计数停滞或两次标题不符时保留疑点。
- 从顶部逐页向下抄录语言，每行一个原名。相邻页保留至少一行连续重叠，并且要有新行。标清两端。若同屏有实选标记，可从本页抄录中选出原名。切换后另录实际选中标记。分别查设置、拍摄、回放和提示画面，标明缺字、方向或截断。光标停留不能证明已选中。
- 保存后重启，在新进程重复七步。先读实选，再做更改。每次单独抄录完整列表。对照相邻两次记录时，两次回执须同为第 4 版或同为第 5 版，且需要同一服务、相同模拟器构建和输入组、不同进程及身份记录、时间有序、相同的有序列表及唯一的 `save_link`。上次末项与本次首次实选也要相同。`boot_id` 由[服务进程生成](https://github.com/kaconAh/zr-gui/blob/5d6c120dba52b3dd1d20010b188c6033467cc36e/zrui/server.py)，不能代替客体冷启动或实机重启证据。
- 复核页要求模拟器已报告处理完整输入，前次启动设置与本次日志开头相同。若抄录显示有切换，但关机保存时没有新完成的设置区，仍保留各次屏幕判读，不把时钟或关机头算作语言写入。
- 表格按屏幕原名逐项显示实选、切入、四类画面、重启实选、切回及同次重启前后的对照。点击帧号或问题标记可回看原图。不同尝试的分项均可保留，任何一次显示问题都优先于正常标记。没有完整列表时只看单次记录。
- “重启前四类”要求同次从甲切到乙，在乙完成四类检查并保存。紧邻的重启须先见乙并直接切回甲。“同次前后”还要求重启后在切回甲之前，以乙再次检查全部四类。点击展开可逐项回看原语言、切入、重启、切回及前后八张图。任一侧的画面、实选或切回记录都不能跨尝试拼接。
- 有些页面只显示图标。相同像素在不同语言或不同用途下出现时会标为“共用图”，不据此认定文字显示正常。同一实选期间若有另一张有文字、未共用并标为正常的画面，可以采用该帧。问题帧仍优先。相同实选、版本或列表画面出现相互矛盾的抄录时，整组仅保留各次独立结果，提示冲突帧号。不同像素本身也不能证明翻译正确。
- [页面](../dev/c200/menu-review/screen.ts)可按回执摘要保存单独标注。原图、回执、抄录与备注均留本地。标注可含私人信息。重开页面时先载入原始配对文件，再载入标注。 有同屏实选时，保存第 2 版人工标注。

复核页只做 TypeScript 严格编译、脚本语法检查、HTML 与 CSS 检查、33 个元素引用和嵌入内容摘要复核。未运行页面、客体或真实截图导入。页面记录人工观察，不自动判定原生启动成功、语言全部可用或可刷写。
