# Nikon ZR C 2.00　独立 MAIN 的来源和五项机身参数实验

2026-12-24 · 本机 Apple Silicon · 分支 `zr-five-model`

**本机还没有进入尼康原生菜单。** 这次把五项机身资料从实验入口的前置条件里移开了。现在只要有获授权且完整指纹匹配的独立 MAIN，就可以单独测试默认内屏设置、公开片段和可选设备模型。本轮原厂应用实际启动 **0 次**，原生 LCD **0 帧**。五项是否足以模拟、哪一项对菜单必需，仍没有尼康程序的实测结论。

## MAIN 从哪一步开始可复现

[zr-gui 的数据来源表](https://github.com/kaconAh/zr-gui/blob/fb2815b6c8a584e8e0d8a00fe18af24964ebd915/docs/firmware-files.md#L30-L38)把程序、菜单、字体和图标都列为 MAIN 的内容。加载器和外设模型可以用自写程序独立检验，即使五项机身区都能模拟，仍要有 MAIN 才能显示和操作原生菜单。

| 证据 | 这次核对到的事实 |
|---|---|
| [尼康下载页](https://downloadcenter.nikonimglib.com/zh-cn/download/fw/611.html) | 下载目录的 `ZR__0200.bin` 为 118,069,856 字节。全文件 SHA-256 与旧项目对更新件的记录相符。显式交给原版准备程序作反例时，它在检查 MAIN 的步骤返回 2，没有创建输出。重新核对原件未变化。 |
| [ZR-XLAB 的 11 月 29 日输入清单](https://github.com/tonyxiahua/ZR-XLAB/blob/f80ad885131dbbaabd9d6292f7b83b951af68157/docs/zr-qemu-c200-inputs.md#L114-L128) | `payloads/official-2.00/eg2210_0200i0.b` 当时已经是本地存在、由 Git 忽略的独立明文 MAIN。项目给出的长度 89,067,221 字节和[完整指纹](https://github.com/tonyxiahua/ZR-XLAB/blob/f80ad885131dbbaabd9d6292f7b83b951af68157/docs/zr-qemu-c200-inputs.md#L30-L35)与 zr-gui 一致。 |
| [当时的步骤记录](https://github.com/tonyxiahua/ZR-XLAB/blob/f80ad885131dbbaabd9d6292f7b83b951af68157/notes/sessions/2026-11-29-option-a-step1-step2.md#L9-L16)和[首次启动](https://github.com/tonyxiahua/ZR-XLAB/blob/f80ad885131dbbaabd9d6292f7b83b951af68157/docs/zr-qemu-c200-boot.md#L10-L18) | 旧项目从现成 MAIN 核对配置，最初只加载 MAIN 和默认 `09`。日志记载了早期启动，未到菜单。后来的 [D2.5 版本页记录](https://github.com/tonyxiahua/ZR-XLAB/blob/f80ad885131dbbaabd9d6292f7b83b951af68157/notes/sessions/2026-11-29-d2-5-firmware-version-page.md#L13-L28)才列出八项。旧报告只能证明作者留下了这份记录。 |
| [zr-gui 的说明](https://github.com/kaconAh/zr-gui/blob/fb2815b6c8a584e8e0d8a00fe18af24964ebd915/docs/firmware-files.md#L5-L28)和[准备程序](https://github.com/kaconAh/zr-gui/blob/fb2815b6c8a584e8e0d8a00fe18af24964ebd915/tools/prepare_firmware.py#L141-L166) | 先检查独立 MAIN，再检查用户自己的机身资料。准备程序写出十份资源、测试色条和 `launch.json`。`-kernel` 指向用户提供的原路径。搬走输出目录不会连同 MAIN 一起复制。 |
| [zr-gui 的声明](https://github.com/kaconAh/zr-gui/blob/fb2815b6c8a584e8e0d8a00fe18af24964ebd915/NOTICE.md#L1-L8)和[测试清单](https://github.com/kaconAh/zr-gui/blob/fb2815b6c8a584e8e0d8a00fe18af24964ebd915/tests/launch-fixture.json) | 仓库没有附带尼康固件，测试清单的 `/main.bin` 是占位路径，资源加载器为 0 个。 |

时间上，两条记录也能分开。ZR-XLAB 的原始笔记日期为 11 月 29 日，归档笔记标明 12 月 5 日转换，三个 Git 提交日期均为 12 月 7 日。zr-gui 的固定历史有 14 个提交，10 月 23 日的公共基线之后，12 月 15 日的 [4fe4c78](https://github.com/kaconAh/zr-gui/commit/4fe4c789905744196f6d0845e966e6e23e1db326) 才首次加入 C 2.00 准备工具、说明和前端。其后的公开提交未改变这三份文件。提交日期不能确定作者私下使用什么工具。

另有两条关于作者的公开自述。11 月 27 日，[zr-qemu 的 C 2.00 讨论](https://github.com/WonderLantern/zr-qemu/issues/1#issuecomment-7230221427)里的一名参与者说，当时只能分享更新件外层的核对结果，无法提供独立主程序。12 月 13 日，[同一账号在原项目副本上的请求](https://github.com/fordevelopment6386-star/zr-opengate/pull/1)自述为原作者，称 12 月 7 日的原项目已转为私有，请求下架副本。截至本次查询，请求仍开放。两处账号相同能串起一条时间线，无法证明 11 月 29 日的文件如何制备，或 zr-gui 使用了同一份本地资料。没有取得作者的私有环境。

鉴于历史仓库的可用性会变化，已把来源核对和模拟器运行拆开。`--public` 对旧档只请求三个提交的元数据和有明确用途的 14 个文件，结果与之前相同。独立重编和五项菜单试验都能从 zr-gui 的声明复算板级配置，不需要下载历史仓库。

从空目录重新取得公开修订，核对了原版程序的读写顺序，并做了 16 组[前端设置对照](https://github.com/kaconAh/zr-gui/blob/fb2815b6c8a584e8e0d8a00fe18af24964ebd915/zrui/server.py#L357-L370)。有无启动清单、有无 `ZRUI_FIRMWARE`，各配合保留、清空、恢复和清空后恢复四种设置。缺清单的 8 组都拒绝组装命令。有清单的 8 组可以组装，哪怕路径下没有 MAIN。[指定新路径](https://github.com/kaconAh/zr-gui/blob/fb2815b6c8a584e8e0d8a00fe18af24964ebd915/zrui/server.py#L629-L638)只改变主程序引用，`ZRUI_FRESH` 和 `ZRUI_NOR_SEED` 只作用于设置记录。没有一组生成 MAIN 或机身项。这 16 组未启动进程。

查到的[项目发行页](https://github.com/tonyxiahua/ZR-XLAB/releases)、[上游发行页](https://github.com/fordevelopment6386-star/zr-opengate/releases)、[zr-gui 发行页](https://github.com/kaconAh/zr-gui/releases)、[尼康开源组件](https://imaging.nikon.com/imaging/oss/en/download/ZR_v2.00.html)和[官方 SDK](https://sdk.nikonimaging.com/information/en/)均未提供可在此加载的授权 C 2.00 MAIN。能复现的是拿到独立 MAIN 之后的准备和加载逻辑。未找到从下载件公开、获授权地产出该独立文件的完整流程。本实验没有绕过固件保护、接入相机、采集机身内存、修改原件、写实体卡或刷写。

## 五项能模拟到哪里

[Z8 的说明](https://github.com/WonderLantern/z8-qemu/blob/c24e33460ab311b8b120b19ba25f532ccef1b391/docs/firmware.md#L9-L16)要求单独的主程序。其[较早版](https://github.com/WonderLantern/z8-qemu/blob/c24e33460ab311b8b120b19ba25f532ccef1b391/tools/rom_inputs.py)和[较新版](https://github.com/WonderLantern/z8-qemu/blob/d50b07dbaeebae45b2cff936e5bfcd85251ac1fd/tools/rom_inputs.py)按已观察到的行为提供少量外部字段和结束标识。两版分别生成 11、12 份文件。按虚拟地址逐段比较，分别只有 16、18 字节落在 ZR 的 `64` 未知区，都含一个 4 字节结束标识。没有起点和长度同时相同的完整项，没有把 Z8 的内容交给 ZR。[NikonFirmwarePatch 的菜单记录](https://github.com/XinmiaoZhao/NikonFirmwarePatch/blob/ebc9790b6336cb1b9b948fa7b30b50f8516c3d1d/docs/validation-summary.json#L284-L385)可借鉴的是同一次启动后的按键和画面验证。

按 [ZR 旧资源表](https://github.com/tonyxiahua/ZR-XLAB/blob/f80ad885131dbbaabd9d6292f7b83b951af68157/tools/zr_c200_resources.py#L34-L47)与[现版准备工具](https://github.com/kaconAh/zr-gui/blob/fb2815b6c8a584e8e0d8a00fe18af24964ebd915/tools/prepare_firmware.py#L88-L112)的共同范围拆分。编号都是十六进制，数字单位为字节。未知部分不写文件，留在本次 QEMU 的复位状态。下表对应现版布局。

| 项 | 公开开头 | 固定尾部 | 未知区 | 结论 |
|---|---:|---:|---:|---|
| `13` | 4 | 4 | 131,064 | 可放参数组的首尾标识，内部参数没有公开模板。 |
| `43` | 6 | 0 | 250 | 静态姿态项只能确定开头。实时三轴响应可独立模拟。 |
| `56` | 7 | 503,812 | 282,613 | 可放快门标识、现版的 503,808 个零和结束标识。旧版曾从机身取更长的内容，两者未证明相同。 |
| `5A` | 0 | 102,400 | 815,104 | 只有尾部固定。原工具对开头的匹配串为空，无法凭此确定任何正文。 |
| `64` | 8 | 45,056 | 1,265,656 | 真正的设备参数和同名资源尾段是两段。能生成尾段不能推出前段内容。 |
| 合计 | **25** | **651,272** | **2,494,687** | 全部五项均未证明可完整替代。 |

另外两项 `50`、`62` 有固定模板。`09` 只从已核验的独立 MAIN 得到，还要符合默认内屏条件。在公开片段路线下同时核对旧记录的内容或整项摘要。全部启用时，有 10 个公开片段，合计 2,879,521 字节，另有 1 个 `09` 加载器。旧八项范围仍为 5,505,280 字节。不同的加载器数量来自拆分，未增加菜单功能。既有同机八项入口的要求保持不变。

### 从 zr-gui 独立复原八个范围

[现版启动选项](https://github.com/kaconAh/zr-gui/blob/fb2815b6c8a584e8e0d8a00fe18af24964ebd915/tools/prepare_firmware.py#L23-L80)有 176 条记录，两条重复，合计 174 个不同选项。旧菜单使用的 45 个选项全部在其中。[本机适配器](../dev/c200/d25/compat.py)先核对整张表的摘要，再按登记顺序选取这 45 个选项。另从现版的十份声明排除 `0C`、合并设备参数和 `64` 尾段，复算八个加载范围。`50` 和 `62` 取第一个结束标记作为首段边界，`56` 按旧表口径计入现版补零，真实机身内容的长度仍沿用现版声明。

本机逐项比较了旧版解析结果与现版独立推导结果，板级选项、八项编号、位置、总长及旧口径的声明长度均相同。再加入重建的控制器后，两种板级选项串的完整摘要也匹配。这只能说明可以重建加载配置。旧程序的私有修改、机身区域内容和屏幕行为没有因此获得验证。

[Z8 的姿态提案](https://github.com/WonderLantern/z8-qemu/pull/15)截至检查时仍未合并，提案作者明确称其参考了 ZR 已有的实时三轴输入。它不含能复用的 ZR 静态姿态表。

### 找到一处 256 字节的位置差异

逐项比较早期清单的八个位置，七项与代码相同。唯一差异是 `43`。[早期清单](https://github.com/tonyxiahua/ZR-XLAB/blob/f80ad885131dbbaabd9d6292f7b83b951af68157/docs/zr-qemu-c200-inputs.md#L120-L127)记下 `14` 组起点，两套加载代码都使用组内偏移 256 字节处的 256 字节小项。[对焦设备模型](https://github.com/kaconAh/zr-gui/blob/fb2815b6c8a584e8e0d8a00fe18af24964ebd915/qemu/nikon-zr-pdaf.h#L89-L108)只在外层写两个各 4 字节的标识。

在自写 ARM 对照中把公开的 6 字节标识放到组起点，打开外层模型后前 4 字节被组头覆盖。按加载表放在偏移 256 处，开关模型都能保留 6 字节。两组故意用错起点、又要求在正确位置读到标识的反例，都在目标第一个字节停下。**本机入口使用加载表的位置。** 这不能解释旧会话所有故障，也没有证据表明旧作者实际用错位置。

[取景分组模型](https://github.com/kaconAh/zr-gui/blob/fb2815b6c8a584e8e0d8a00fe18af24964ebd915/qemu/nikon-zr-nor-lv-section.h#L26-L50)另有两份不相邻的 `0D` 候选区。第一份与旧表起点和 655,360 字节总长一致。当前模型在两份都无效时，清零第一份开头的 245,926 字节并写入 8 字节尾标识。任一份已有效时保持原状。旧表登记的 150,982 字节内容长与这个清零长度不同。选择 `--level lv` 或 `both` 即使没有加载 `0D` 文件，也会启用该行为。默认 `off` 保留八项配置，不带 `0A 0B 0C 0D` 文件。没有证明 `0C` 单独阻碍启动。

## 本轮实验和判定标准

[范围拆分](../dev/c200/five/layout.py)、[自写比较程序](../dev/c200/five/scan.S)、[计数器](../dev/c200/five/touches.c)和[单项对照](../dev/c200/five/series.py)都保留在项目内。真实入口只接受身份匹配的主程序。自写 ARM 对照使用独立入口，不接受任何相机输入。

| 试验 | 观察结果 | 能回答的问题 |
|---|---|---|
| 32 种片段组合 × 4 种板级开关 | 128 组分别逐字节比较 5,374,232 字节，均符合预期 | 公开片段与复位状态会出现在预期位置。该字节数含独立的 24 个分组标识字节，未读 `09`。 |
| 固定完整对照程序，逐次去掉一组 | 7 组都在预期首个差异处停止 | 可区分五项片段以及两种设备模型的有无。不能据此推断尼康要求这七组。 |
| `43` 标识有无 × 7 个三轴输入 | 14 组均符合预期。正确测试向量读两次，逐字节改动后只读一次 | 虚拟三轴应答独立工作，测量期间未读取这五项的静态区。 |
| 空闲与跨界 | 空闲 1 组计数为零。两组跨界测试各读 115 字节，去重 40 字节 | 1、2、4、8 字节读和重复读能分开计数。同一条跨界读取可以同时计入两个区段。 |
| `43` 位置、对焦与两份取景区 | 24 组各比较 1,966,080 字节，另 2 组错误位置反例均停在首字节 | 组头与小项的位置可区分，已有有效取景副本时模型不重写第一份。 |
| 真实 zr-gui 前端，固定自写程序 | 1、3、11 个加载器分别开关计数器，共 6 次。第 7 次走完整内屏等待路径 | 前端能启停。自测只在 `09` 放了 15 字节的测试标记，未提供真实内屏默认设置。空屏等待满 130 秒，未发送按键，没有识别成菜单。 |

前四行组成 152 组。两轮记录逐字节相同。QEMU 是单线程 TCG、四核，无卡、无来宾网卡，禁用设置持久化。额外回读了强制英语、跳过待机、直接视频启动、镜头、镜头自动对焦和延长快门等选项，全部关闭。旧姿态 NACK 和电池后先等程序发送的顺序沿用上轮重建假设。`--only09` 只对照早期输入，其余仍用本机的控制器和时序。

[QEMU TCG 插件](https://www.qemu.org/docs/master/devel/tcg-plugins.html)仅计已完成的虚拟 CPU 数据读写。报告包含每个区域的读次数、相交字节数、去重字节数和写次数，不输出内存值、寄存器、地址或指令。计数不覆盖 DMA、取指或设备模型自身的内存操作。读过不能证明必须，未读不能排除后续用途。缺失的统计会标成不完整，不当零处理。

一次早期空屏复跑在正常截止前停止，当时的报错未能区分预热和控制器阶段，根因未确定。该次未计入正常对照。已把本机识字引擎首次预热上限从 60 秒调到 120 秒，实时识字上限不变。只有 QEMU 仍运行、控制连接正常并且 130 秒完整用尽，才将空屏归为 LCD 超时。独立重测和调整后的复测都确认无输入、无画面、未进入菜单。

## 本机入口

在项目根目录运行，也可以使用工作区 `outputs/ZR-五项模型.command`。不带参数只做预检。缺合格输入返回 2，程序出错或观测不完整返回 1。公开复核和自测返回 0 仅代表相应检查通过。

```sh
entry=dev/c200/five/launch.command
"$entry" --verify
"$entry" --authors
"$entry" --public
"$entry" --lab
"$entry" --boundary
"$entry" --frontend
"$entry" --blank
```

- `--verify` 离线复核本轮 17 份匿名记录。`--authors` 使用固定的本机仓库，`--public` 在新临时目录读取三个公开仓库的固定提交。两者 JSON 相同。
- `--lab` 运行 152 组，`--boundary` 运行 26 组，`--frontend` 运行 6 组。`--blank` 单独等待空屏超时，不会打开相机应用。
- `--check` 只查输入与本机构建。`--stage-only` 在私有临时目录复核默认项和加载参数后退出。`--menu` 只验证设定列表原行、相邻行、返回原行，各取两次稳定画面，并比较返回的标签区域。`--version` 另验版本页两次读数及返回。`--json` 输出匿名记录。
- `--level off|pdaf|lv|both` 独立开关对焦组和取景组。`--omit 43` 只排除该项的公开片段。`--plain` 不装计数器，可用来判断计数器对时序的影响。
- `--prepared 目录` 单独选择同一机身的现版成品，仍须五项全部通过核验。加 `--simulate 43` 只把这一个加载项换成公开片段，其余保持完整。原文件不动。

下面是独立 MAIN 已存在且已获准用于模拟器时的实验顺序。示例变量 `MAIN` 和 `PREPARED` 分别指独立主程序和准备好的同机目录。只使用原厂更新件时，下面这些入口都会在启动前停止。

```sh
"$entry" --check      --main "$MAIN"
"$entry" --stage-only --main "$MAIN"
"$entry" --menu       --main "$MAIN" --only09
"$entry" --menu       --main "$MAIN"
"$entry" --menu       --main "$MAIN" --level both
"$entry" --compare-five --main "$MAIN" --json
"$entry" --compare-five --main "$MAIN" --prepared "$PREPARED" --json
```

两种 `--compare-five` 都先等到菜单往返成功。公开片段路线每轮去掉一项的公开部分，同机路线每轮将一项成品换成公开部分。最后重新运行基线，对照首尾行号。七次各用新的模拟器进程，检查整套输入的身份不变。程序只在内存中比较同机文件指纹。单项超时只报告该次未到内屏，不能单凭这个结果判为必需。首次基线失败就停止。还没有实际应用的七次比较结果。

本机已经运行默认入口、仅 `09`、去掉五项公开片段、五项同机成品、单独替换 `64`、原厂更新件反例，以及两种批量对照的首次预检。这八种配置都在预检返回 2。单项和批量的成功路径只做了模拟状态测试。最终确认原生菜单需要真实 MAIN、同一进程的有效内屏、双向按键响应和原行恢复。版本页、地区语言、重启后保留、Log3G10、S-Log3 和 3∶2 Open Gate 都要分别验证。

## 在空目录从公开源码重编

本轮实测环境为 Apple Silicon、macOS 27.0、Python 3.12.13、Apple Clang 21、Homebrew LLVM 23、Ninja 1.13.2 和 GLib 2.90.2。需要系统命令行工具、Homebrew LLVM、pkgconf 和 [zr-gui 的构建依赖](https://github.com/kaconAh/zr-gui/blob/fb2815b6c8a584e8e0d8a00fe18af24964ebd915/README.md#L39-L48)。只验证已有 JSON 时，Python 3.12 标准库足够。运行测试还需 pytest。下列命令从解压后的复验包根目录执行，前三条可离线使用。

```sh
shasum -a 256 -c SHA256SUMS
python3.12 -I -B dev/c200/five/verify.py evidence
python3.12 -I -B -m pytest -q tests
python3.12 -I -B dev/c200/five/rebuild.py > new-board.json
python3.12 -I -B dev/c200/five/verify.py --rebuilt new-board.json
```

[重编程序](../dev/c200/five/rebuild.py)在全新临时目录中，所需相机仓库只有固定修订的 zr-gui。它还会下载并校验 [QEMU 10.2.4 官方归档](https://download.qemu.org/qemu-10.2.4.tar.xz)。本机的 QEMU 构建器还联网取得了[设备树编译器 DTC 的固定版本](https://github.com/qemu/qemu/blob/v10.2.4/subprojects/dtc.wrap#L1-L4)，编译日志与归档内的声明都指向 `b6910bec11614980a21e46fbccc35934b671bd81`。因此使用缓存归档也可能需要访问 GitLab。随后编译模拟器、核验控制器顺序、逐字节比较、检查分组边界并经前端启停。全程只运行自写程序。另做历史来源比较时，可在包内运行 `python3.12 -I -B dev/c200/five/run.py --public --json > authors.json`，并用 `cmp authors.json evidence/authors.json` 比较。历史来源比较需要旧仓库仍可访问。日志发往标准错误，标准输出只放匿名 JSON。临时构建退出后清除，不覆盖本机已登记的版本。另一个 `--cached-archive` 选项只复用原版 QEMU 源码包。

首轮重编曾同时读取 ZR-XLAB 与 zr-gui。第二轮从相机项目中只取了 zr-gui，编译工具的依赖见上。两轮与本机原构建的二进制摘要均有差异，分别保留在实验记录。每轮先独立通过 5 组收发顺序对照，再做 152 组矩阵、26 组边界、6 组前端对照，共 189 次。后面 184 组除模拟器自身指纹外，全部记录与原构建相同。130 秒空屏拒绝实验另在原构建完成。链接器报告本机 GnuTLS 动态库的目标系统 27.2 高于本机 27.0。另有上游静态库检测、数值转换、日志格式和未使用函数警告。本机完成编译和对照，未验证其他系统的兼容性。

### 独立复验包中保留本机构建

临时重编只用来自检。如果希望保留新编译的模拟器以备菜单测试，在**新建的空父目录**里把压缩包解压到一个子目录，然后在这个子目录运行下面的命令。使用 macOS 上的 `/bin/sh`，路径应无逗号和空格。它创建同级的 `zr-gui` 裸仓库，固定到已经核验的公开提交，另在解压目录中保存 QEMU 源码包、本地构建和顺序测试结果。父目录已有同名项目时不执行。最后一行缺独立 MAIN 时会返回 2。

```sh
set -eu
umask 077
rev=fb2815b6c8a584e8e0d8a00fe18af24964ebd915
mkdir ../zr-gui
git init --bare --quiet --template= ../zr-gui
git -C ../zr-gui fetch --no-tags --depth=1 https://github.com/kaconAh/zr-gui.git "${rev}:refs/tags/zr-gui-c200"
test "$(git -C ../zr-gui rev-parse refs/tags/zr-gui-c200)" = "$rev"
python3.12 -I -B dev/c200/d25/qualify.py --order
python3.12 -I -B dev/c200/five/run.py --check --json
```

在本机另建空用户目录，从 `6769b31` 的解压包逐行执行了以上命令。没有旧项目、更新件或机身输入，安装完成后检查通过了模拟器身份。七条真实入口均发现缺少 MAIN，未创建尼康进程。六次独立前端实验各自使用自写程序，除新构建摘要外与存档相同。该次临时安装完成复核后清除，工作区内的已登记构建继续保留。

之后可用 `python3.12 -I -B dev/c200/five/run.py` 代替前面命令中的 `"$entry"`。在未提供 MAIN 的环境，`--menu` 只能确认模拟器、参数和真实入口的预检状态。上述步骤不会向仓库上传资料，更不会运行实体相机。

项目主机回归 1,118 项与 52 个子测试通过，其中本轮新增 172 项。4 项依赖旧 Lima 环境的检查跳过。未向远端发布任何资料。旧版路线和构建详情见[上一轮来源复核](zr-input-origins.md)及 [D2.5 八项记录](zr-d25-boot.md)。
