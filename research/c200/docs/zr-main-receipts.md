# ZR C 2.00　11 月的 MAIN 和版本页能否对应到同一次运行

2026-12-25 UTC

**尚未在本机启动尼康主程序。** 11 月 28 日的记录可以把更新包和独立程序的文件名联系起来。29 日的输入表给出了独立程序的完整 SHA-256。原作者另有一篇笔记称进入了日文 C 2.00 版本页。公开记录缺少能把这三步串在一起的原始文件和会话证据，也未查到公开获准的 MAIN 制备流程。当前没有可验证的刷写件。

[三次 Git 快照及行号](../evidence-receipts/history.json) · [公开运行及附件计数](../evidence-receipts/channels.json) · [十项真实输入预检](../evidence-portable/retry.json) · [离线复核程序](../dev/c200/main_source/verify_receipts.py)

## 文件名、摘要和运行证据

| 记录 | 能复核的内容 | 缺口 |
| --- | --- | --- |
| 11 月 28 日，6 篇会话记录 | [核对结果](../evidence-receipts/history.json)中 `nov28_validation` 的第 131、133 行分别写有独立文件名和长度。第 187 行同时出现 `ZR__0200.bin` 与 `eg2210_0200i0.b`，第 188 行再次出现独立文件名。 | 6 篇中没有后来登记的 MAIN 指纹前八位或完整值。无法由此确认当天具体字节、获取时间和可重复的授权来源。 |
| 11 月 29 日，早期输入 | [步骤一、二第 34 行](https://github.com/tonyxiahua/ZR-XLAB/blob/f80ad885131dbbaabd9d6292f7b83b951af68157/notes/sessions/2026-11-29-option-a-step1-step2.md#L27-L35)将名称、89,067,221 字节和 `3816aedf…` 写在同一行。[独立输入表](https://github.com/tonyxiahua/ZR-XLAB/blob/f80ad885131dbbaabd9d6292f7b83b951af68157/docs/zr-qemu-c200-inputs.md#L30-L35)列出完整值，并[记录了当时已有本地文件](https://github.com/tonyxiahua/ZR-XLAB/blob/f80ad885131dbbaabd9d6292f7b83b951af68157/docs/zr-qemu-c200-inputs.md#L114-L128)。 | 在这里能够复核的是使用现成 MAIN 的起点。[早期启动报告](https://github.com/tonyxiahua/ZR-XLAB/blob/f80ad885131dbbaabd9d6292f7b83b951af68157/docs/zr-qemu-c200-boot.md#L11-L17)的 `2a575f28…` 属于模拟器可执行文件。 |
| D2.4 拍摄界面 | [第 9 行](https://github.com/tonyxiahua/ZR-XLAB/blob/f80ad885131dbbaabd9d6292f7b83b951af68157/notes/sessions/2026-11-29-d2-4-shooting-ui.md#L9)把 `eg2210_0200i0.b` 写在实验目标里。[第 27–42 行](https://github.com/tonyxiahua/ZR-XLAB/blob/f80ad885131dbbaabd9d6292f7b83b951af68157/notes/sessions/2026-11-29-d2-4-shooting-ui.md#L27-L42)报告 315 帧、318 个周期和 `screen-006-final.ppm` 的摘要。 | 未在该笔记中找到 MAIN 的八位前缀或完整指纹。 |
| D2.5 固件版本页 | [第 13–23 行](https://github.com/tonyxiahua/ZR-XLAB/blob/f80ad885131dbbaabd9d6292f7b83b951af68157/notes/sessions/2026-11-29-d2-5-firmware-version-page.md#L13-L23)报告了 12 步按键、550 帧、553 个周期和日文版本页。第 22 行的 `6b50b047…` 指 `screen-019-firmware_version_final.ppm`，文字另述人工查看 PNG。 | 未在本篇找到 MAIN 文件名或其指纹。保留的三次快照均未跟踪该 PPM、PNG、D2.4/D2.5 原始 JSON 及资源清单的相应文件名。 |

从[最早保留快照](https://github.com/tonyxiahua/ZR-XLAB/commit/ce45e335d2e764b6600d47bb0d9824ee7511c560)到 [`f80ad88`](https://github.com/tonyxiahua/ZR-XLAB/commit/f80ad885131dbbaabd9d6292f7b83b951af68157)的三个提交均在 12 月 7 日。每棵树为 156 个文件，只有 README 的对象随版本变化。对各树分别做固定字符串、不区分大小写的文本搜索，以下数字按**单个快照**计算，没有把三份重复计入。

- MAIN 完整摘要只出现 1 次，位置为输入表第 35 行。八位前缀出现 2 次，包含这 1 次完整值。
- 版本页 PPM 全摘要在 5 个文件中共出现 6 次，其中一处是[主机脚本常量](https://github.com/tonyxiahua/ZR-XLAB/blob/f80ad885131dbbaabd9d6292f7b83b951af68157/tools/zr_mcu_peer.py#L79)。将范围放宽到八位前缀后也没有一个文本文件同时命中 MAIN 文件名、别名、MAIN 摘要前缀三者中的任意一项。这个结果仅说明固定字符串在这三棵树里的分布。
- 在 ZR-XLAB、GitHub 标注的上级说明仓库及 zr-gui 上，匿名 API 返回的公开 Actions 运行、附件、发行版和标签数均为零。查询时间见[计数记录](../evidence-receipts/channels.json)。这是当时可见的范围，不能排除从前的私有或已过期记录。[zr-qemu 自身的构建记录](zr-main-upstream.md)另行核对。

## 为什么单看旧回执不能验收

旧版 [QemuSession](https://github.com/tonyxiahua/ZR-XLAB/blob/f80ad885131dbbaabd9d6292f7b83b951af68157/tools/zr_qemu_session.py#L303-L349) 接收调用方给出的程序路径。它遍历清单实际列出的条目，筛选后再逐个确认文件存在。所选条目在清单里**缺一行**和已列出但**磁盘缺文件**是两种情况。前者可以走到执行，后者会提前失败。旧脚本的 [`rom_ids`](https://github.com/tonyxiahua/ZR-XLAB/blob/f80ad885131dbbaabd9d6292f7b83b951af68157/tools/zr_mcu_peer.py#L1905-L1929) 是请求集合。

[版本页的通过条件](https://github.com/tonyxiahua/ZR-XLAB/blob/f80ad885131dbbaabd9d6292f7b83b951af68157/tools/zr_mcu_peer.py#L2120-L2131)有 9 项，检查界面启动、页面命中、异常等。对最终画面直接检查的是有记录且字节数大于 1,000。该表达式不读取画面文字，也不核对 MAIN 指纹。[截图函数](https://github.com/tonyxiahua/ZR-XLAB/blob/f80ad885131dbbaabd9d6292f7b83b951af68157/tools/zr_mcu_peer.py#L762-L782)另行计算 PPM 摘要。[导航里的画面摘要比较](https://github.com/tonyxiahua/ZR-XLAB/blob/f80ad885131dbbaabd9d6292f7b83b951af68157/tools/zr_mcu_peer.py#L2088-L2097)有条件才启用。上述源码是后续公开版，不能据此断言作者没有看过画面。

两次记录的 PPM 长度均为 3,072,016 字节，符合 1280×800 RGB 加 16 字节头。版本页记录里，从目标事件到最后记录，虚拟时钟相差 675,290,933 纳秒。若沿用[固定上游的周期模型](https://github.com/WonderLantern/zr-qemu/blob/a188b3726b91eab6ae7ea217d0550f62887d10cf/qemu/nikon-z9-lab.c#L5275-L5305)，这个间隔最多容纳 21 次周期事件。每次事件可能取帧失败。命中当刻缺帧计数，[脚本等待 15 帧或更早超时](https://github.com/tonyxiahua/ZR-XLAB/blob/f80ad885131dbbaabd9d6292f7b83b951af68157/tools/zr_mcu_peer.py#L1619-L1627)也不能证明实际刷新了 15 帧。两次记录来自不同会话，不能拿 550 减 315 计算翻页耗时。

## 原版启动器实际接受哪些输入

[Linux 实测](../evidence-receipts/linux.json) · [macOS 实测](../evidence-receipts/macos.json) · [实验程序](../dev/c200/main_source/receipt_probe.py)

用固定版 `QemuSession`、原始上游板级代码和项目自写的 ARM64 计数程序，在 Linux 和 macOS 各运行 15 次。每次独立启动一个 QEMU，暂停时读文件登记，执行后停止并复读同一进程的登记及虚拟外设计数。两套逐项一致。**这 30 次运行没有相机文件。** 自写程序只检查自身数字序列和 `09` 对应位置的第二段数字。完成信号来自虚拟设备。

| 每个平台的对照 | 实际登记的其他文件 | 计数程序发出完成信号 |
| --- | ---: | ---: |
| 清单为空 | 0 | 0/1 |
| 仅列 `09` | 1 | 1/1 |
| 八项全列 | 8 | 1/1 |
| 八项外另列一个不存在的 `0C` 文件 | 8 | 1/1 |
| 八项分别漏列一项 | 7 | 7/8，漏 `09` 的一次未完成 |
| 自写程序尾字节或第二段首、尾字节有误 | 8 | 0/3 |

同名、同长度的三个错误输入与正常八项用例，QEMU 报告的登记表相同。两端截图都是 1×1 空白图，扫描帧数为 0。由此能排除“登记成功就等于程序内容正确”和“取得截图就等于有原生画面”。不能据此判定尼康应用可省去任一机身文件。

## 给实际启动器的修订

- [同进程校验](../dev/c200/main_source/cold.py)在放行前和观察后各复核一次临时文件内容，确认仍是同一个 QEMU 进程、控制连接、回执及登记表。校验失败即撤销本次菜单与语言结论。两次检查不构成执行期间持续的内存校验。
- [启动入口](../dev/c200/five/live.py)只在完成结束复核后记入公开 MAIN 的完整 SHA-256。[版本页读取](../dev/c200/native/menu.py)在实际返回设定行后才保存两次读屏的扫描和合成计数。回执不包含截图、识别原文、机身摘要或本机进程编号。
- 用[第一套](../evidence-receipts/first-final.json)与[第二套](../evidence-receipts/final.json)独立编译的模拟器，分别实跑三种布局。每套都在程序已读完 131,072 字节后检出 8 次同长度改动，3 次无改动通过。这是另两组自写程序实验。
- [真实入口](../evidence-portable/retry.json)重查下载目录和工作区，独立 MAIN 命中 0。原厂更新件在前后两次整文件核对中一致。十项预检全部在创建进程前停止。**尼康程序启动 0 次，原生菜单 0 帧。**

## 还缺什么

[原厂更新页](https://downloadcenter.nikonimglib.com/zh-cn/download/fw/611.html)提供的是 118,069,856 字节的 `ZR__0200.bin`。[尼康的开源披露](https://imaging.nikon.com/imaging/oss/en/download/ZR_v2.00.html)提供 GPL 等开源组件。[SDK 说明](https://sdk.nikonimaging.com/information/en/)列有远程控制和图像开发套件。[上游启动入口](https://github.com/WonderLantern/zr-qemu/blob/a188b3726b91eab6ae7ea217d0550f62887d10cf/docs/zr-inputs.md#L3-L12)使用 C 1.11 身份，[zr-gui](https://github.com/kaconAh/zr-gui/blob/fb2815b6c8a584e8e0d8a00fe18af24964ebd915/docs/firmware-files.md#L5-L14)从现成的 C 2.00 独立输入开始。在这些来源中未找到厂商许可直接运行的 C 2.00 主程序或托管模拟环境。

本机复现仍需要获授权、与登记值一致的独立 MAIN。要按完整八项布局复测，还缺同机 `13 43 56 5A 64` 五份资料，详见[八项对照](zr-d25-boot.md#不装-0x0c-的两种输入)。这些是复现完整布局的条件，各项对原厂程序是否必需仍未知。验收顺序为设定菜单相邻行往返、两次同屏识别版本标题和 C 2.00、返回同一行，然后核对全部原厂语言。即使菜单通过，也要另验拍摄、刷写和恢复。

## 如何复核

以下命令从研究包的 `research/c200` 目录运行。第一组只依赖 Python 3.12 和归档，无需 Git、网络、模拟器或相机文件。

```sh
shasum -a 256 -c SHA256SUMS
python3.12 -I -B dev/c200/main_source/verify_receipts.py evidence-receipts
```

要从 Git 对象重查日期和标记，`XLAB` 指向含 `f80ad88` 及其两次父提交的项目仓库，`../zr-qemu` 含 `a188b37`。下列命令只读取这两个本地仓库。可选的 `receipt_history.py --channels` 会另向 GitHub 发出固定公开 GET 请求，更新的可见计数和时间可能不同。

```sh
set -eu
work=$(mktemp -d)
src=dev/c200/main_source
python3.12 -I -B "$src/receipt_history.py" "$XLAB" ../zr-qemu > "$work/history.json"
python3.12 -I -B "$src/verify_receipts.py" evidence-receipts --compare "$work/history.json"
```

实跑使用 Apple Silicon、Homebrew LLVM 和 Python 3.12。先按[构建说明](zr-main-upstream.md#如何复核)准备 Linux ARM64 镜像或设置 `QEMU_TAR`。Linux 启动时需要与归档指纹相符的本地镜像，容器断网、只读且没有宿主目录挂载。macOS 运行时从固定源码重编。两条命令都只接收主机代码或开源构建材料，不能传入相机镜像。

```sh
python3.12 -I -B "$src/receipt_run.py" --xlab "$XLAB" --linux > "$work/linux.json"
python3.12 -I -B "$src/verify_receipts.py" evidence-receipts --compare "$work/linux.json"
python3.12 -I -B "$src/receipt_run.py" --xlab "$XLAB" --macos "$QEMU_TAR" > "$work/mac.json"
python3.12 -I -B "$src/verify_receipts.py" evidence-receipts --compare "$work/mac.json"
```

另有已通过[旧时序板型资格检查](zr-main-portable.md#复验方法)的本地目录时，可运行结束核对的对照。测试只改动自身临时数字文件。

```sh
python3.12 -I -B "$src/cold_controls.py" --late > "$work/late.json"
python3.12 -I -B "$src/verify_receipts.py" evidence-receipts --compare "$work/late.json"
```
