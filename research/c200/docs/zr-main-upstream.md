# ZR C 2.00 · 追到 11 月 29 日使用的 zr-qemu

2026-12-25 UTC

**本机尚未进入尼康原生菜单。** 在 11 月 29 日的早期启动记录中，`a188b372…` 指 zr-qemu 源码，`2a575f28…` 指当时编出的模拟器，`3816aedf…` 才是 C 2.00 主程序的摘要前缀。前两项可以解释作者如何运行实验，不能据此取得第三项。

本次重新构建了 Linux 和 macOS 模拟器，修复了容器中的构建路径和归档缺项，并在临时副本里修正上游预览配置。用项目保留的原版拍摄页和版本页入口复验时，能重现一个关键现象。**主机回执说控制连接没建好，QEMU 同一次运行的错误行才指出缺少 MAIN。** 这可以解释本次失败，不代表旧环境也曾失败。

## 哪些记录可以对到一起

[Git 对象核对](../evidence-upstream/history.json) · [GitHub 公开运行记录](../evidence-upstream/ci.json) · [前一轮的署名与 GUI 核对](zr-main-author.md)

| 记录 | 本次查到的证据 | 能支持的判断 |
| --- | --- | --- |
| 10 月 13–23 日，WonderLantern/zr-qemu | 12 次主线提交，`run_zr.py` 有 6 个不同版本，预览配置只有 1 个版本。每次都沿[入口](https://github.com/WonderLantern/zr-qemu/blob/a188b3726b91eab6ae7ea217d0550f62887d10cf/tools/run_zr.py#L32-L53)、[文件身份声明](https://github.com/WonderLantern/zr-qemu/blob/a188b3726b91eab6ae7ea217d0550f62887d10cf/tools/zr/probe.py#L9-L11)及[身份检查](https://github.com/WonderLantern/zr-qemu/blob/a188b3726b91eab6ae7ea217d0550f62887d10cf/tools/zr/contract_guest.py#L30-L40)核对。 | [上游说明](https://github.com/WonderLantern/zr-qemu/blob/a188b3726b91eab6ae7ea217d0550f62887d10cf/docs/zr-inputs.md#L3-L12)和运行程序都要求用户已有 C 1.11 的独立 MAIN。声明长度为 88,157,349 字节，运行时核对 SHA-256。没有找到切换到 C 2.00 的历史版本。 |
| 11 月 27 日 23:32:38 UTC，即北京时间 28 日 07:32:38 | [上游问题的唯一回复](https://github.com/WonderLantern/zr-qemu/issues/1#issuecomment-7230221427)与 GitHub 当时标注的原项目上级仓库同属一个公开账号。[12 月 29 日复核](zr-before-nov29.md)已无法凭当前仓库信息重证账号关系。 | 能确认一次公开交流。回复没有给出授权的独立程序，无法据此确定当时是否持有 MAIN。 |
| 11 月 28 日 06:28:18 UTC | 另一个账号的 [PR #2](https://github.com/WonderLantern/zr-qemu/pull/2/files) 在 `a188b37` 上增加一次提交。原先 289 个路径中 286 个文件对象完全相同，3 个改动，另增 1 个测试。变动只涉及 RAW 索引、测试和发布检查。 | 模拟器源码目录、启动程序和输入说明保持原样。PR 未合并。[06:28:22 UTC 的运行](https://github.com/WonderLantern/zr-qemu/actions/runs/46116752882)显示 `action_required`，[任务数](https://api.github.com/repos/WonderLantern/zr-qemu/actions/runs/46116752882/jobs)和附件数均为 0。 |
| 标为 11 月 28 日的 6 份 ZR-XLAB 笔记 | [此前复核](zr-nov28.md)在一次验证记录里对上了 `ZR__0200.bin` 与 `eg2210_0200i0.b` 两个名称。这批笔记中，旧入口 `probe_zr_boot.py` 出现 1 次，目标文件名出现 3 次。没有命中 12 次提交的八位前缀、当时模拟器的八位摘要或 C 2.00 MAIN 完整摘要。 | 有文件关系的文字记录。尚无法证明当天使用的文件与次日登记件逐字节一致。 |
| 标为 11 月 29 日的 20 份笔记 | [步骤一、二第 28 行](https://github.com/tonyxiahua/ZR-XLAB/blob/f80ad885131dbbaabd9d6292f7b83b951af68157/notes/sessions/2026-11-29-option-a-step1-step2.md#L28-L34)和[步骤三第 25 行](https://github.com/tonyxiahua/ZR-XLAB/blob/f80ad885131dbbaabd9d6292f7b83b951af68157/notes/sessions/2026-11-29-option-a-step3-boot.md#L24-L26)在同一行提及 `a188b372` 和 `2a575f28`。两者的完整值出现在[早期启动报告第 13–14 行](https://github.com/tonyxiahua/ZR-XLAB/blob/f80ad885131dbbaabd9d6292f7b83b951af68157/docs/zr-qemu-c200-boot.md#L11-L17)。 | 这两篇在记录同一组早期主机标识。报告写的是 MAIN 加默认 `09` 的早期启动，未把它计为版本页成功的证据。 |
| 同日后续的拍摄页和版本页 | [D2.5 第 13–22 行](https://github.com/tonyxiahua/ZR-XLAB/blob/f80ad885131dbbaabd9d6292f7b83b951af68157/notes/sessions/2026-11-29-d2-5-firmware-version-page.md#L13-L22)点名 `zr_mcu_peer.py`、机身清单、回执和版本页画面。三次公开快照中的 26 篇笔记和两份报告逐项相同。8 个待核对的清单、回执和图像文件名在固定树里都没有相应文件。 | 脚本有公开留存，原始运行证据缺失。没有依据把早期模拟器的摘要直接归给后续版本页。 |
| 12 月 15 日，zr-gui | [GUI 说明](https://github.com/kaconAh/zr-gui/blob/fb2815b6c8a584e8e0d8a00fe18af24964ebd915/docs/firmware-files.md#L5-L14)与 [ZR-XLAB 独立输入表](https://github.com/tonyxiahua/ZR-XLAB/blob/f80ad885131dbbaabd9d6292f7b83b951af68157/docs/zr-qemu-c200-inputs.md#L30-L35)记录同一个目标，89,067,221 字节，摘要以 `3816aedf` 开头。 | 这两套资料能识别一份已有的 MAIN。无法由此确认作者首次取得它的过程。 |

日期按原始字段区分。11 月的笔记注明 12 月 5 日整理，三个保留的 Git 提交都在 12 月 7 日。笔记标题无法确定当日的时分。对历史的检索仅统计指定名称和公开标识，未把无命中解释成文件从未在作者电脑上存在。

截至复核时，zr-qemu 主线的 12 次推送各有一次成功的工作流记录。[最后一次主线检查](https://github.com/WonderLantern/zr-qemu/actions/runs/39888464225)与[公开工作流](https://github.com/WonderLantern/zr-qemu/blob/a188b3726b91eab6ae7ea217d0550f62887d10cf/.github/workflows/ci.yml#L23-L34)对应，包含构建、合成测试和无固件设备检查。公开标签、发行和当前可见的构建附件均为 0。附件可能过期，不能由当前列表还原过去的全部内容。

## 实跑旧拍摄页和版本页时，为什么会先报控制连接错误

[macOS 原始对照结果](../evidence-upstream/macos.json)中的 `historical_peer` 来自固定快照的四个主机脚本。每次在新建目录中启动原版入口，故意不提供 MAIN、机身文件或已有运行记录。运行前核对脚本和模拟器的身份。下表的例数按两种模式合计。

| 对照条件 | 例数 | 回执或日志中实际见到的现象 |
| --- | ---: | --- |
| 无清单 | 2 | 先报找不到清单，未出现 QEMU 日志。 |
| 清单只列一项，但它对应的文件不存在 | 16 | 每种模式逐个测试 `09 13 43 50 56 5A 62 64`。在检查相应文件时停止。 |
| 清单只列未提供的 `0C` | 2 | 默认 UI 选择忽略该项。QEMU 日志报告 MAIN 不存在。 |
| 空清单分别配两个不存在的 MAIN 文件名 | 4 | `eg2210_0200i0.b` 与 `main-c200.bin` 都得到指向对应文件名的缺文件错误。 |

[旧入口](https://github.com/tonyxiahua/ZR-XLAB/blob/f80ad885131dbbaabd9d6292f7b83b951af68157/tools/zr_mcu_peer.py#L1906-L1948)在会话开始前就把默认选择写入 `rom_ids`。**24 次失败中这个字段都列出八个编号**，即使清单不存在也一样。[会话代码](https://github.com/tonyxiahua/ZR-XLAB/blob/f80ad885131dbbaabd9d6292f7b83b951af68157/tools/zr_qemu_session.py#L309-L368)先遍历清单中的条目，随后等待控制连接。最后六次回执都只有连接错误，配对的 QEMU 日志才给出具体缺失的 MAIN 路径。新检查要求核对同次运行的最后一行及确切文件名。缺日志、错路径、权限错误或其他失败不能按缺 MAIN 统计。

这说明默认选择排除了 `0C`，也说明八个编号只代表申请加载的范围。实际装入了哪些数据、应用是否需要全部八项、哪几项可由模型替代，都须在获准的真实程序上单独验证。

## 原版 zr-qemu 的四个模式实测

[旧 Linux 镜像](../evidence-upstream/legacy.json) · [新 Linux 镜像](../evidence-upstream/linux.json) · [macOS 重编](../evidence-upstream/macos.json) · [输入检查源码](../dev/c200/main_source/upstream_host.py)

旧镜像在构建时把临时目录写进清单，打包后可执行文件移到了别处。四种模式的空文件试验均在寻找模拟器本身时停止。修订后的 [Dockerfile](../dev/qemu.Dockerfile) 让构建和运行目录一致，保留归档所需的板级源文件。构建阶段调用原版校验和归档程序，重新核对 29 个板级文件、40 个编码器源码文件与 1 份清单。先前只测可执行文件的启动检查发现不了这个问题。

新 Linux 和 macOS 环境各跑 32 次。只用上游生成的色条、空资源目录及缺失或全零的测试文件。六种条件为缺文件、空文件、按 C 1.11 长度填零、按 C 2.00 长度填零、同长度换用 GUI 示例名、按更新包长度填零。未将相机文件交给这些测试。未改动任何固件身份检查。

| 条件 | 每个平台 | 第一次停止的位置 |
| --- | ---: | --- |
| 四种原版模式与临时预览配置，均缺主程序 | 5 | 外层入口检查输入是否存在。 |
| 原版预览，五种已有测试文件 | 5 | 预览以半按结束，没有全按事件，却要求连拍。 |
| 只修正半按与连拍的冲突 | 1 | 设置了 10 秒拍后实时取景期限，却没有拍后或视频等待条件。 |
| 再移除不适用的期限 | 1 | 26 个按键只有 52 个状态，配置仍引用第 58、62、66、76、80 个状态。 |
| 临时预览修完三项，另加原版拍照、Main 10、R3D | 20 | 每次只打开测试文件一次，均被原版身份检查拒绝。 |

[预览配置](https://github.com/WonderLantern/zr-qemu/blob/a188b3726b91eab6ae7ea217d0550f62887d10cf/tools/zr/profiles/zr-native-preview.json#L19-L27)与[主机参数检查](https://github.com/WonderLantern/zr-qemu/blob/a188b3726b91eab6ae7ea217d0550f62887d10cf/tools/zr/probe_zr_mcu.py#L1802-L1841)逐项对照。试验在临时副本中保留 26 个原按键、12 个可达的行检查、页签检查和画面标识。每轮前后核对上游的 98 个文件。父子进程观察器只统计测试文件打开和进程创建，确认身份错误发生在打开测试文件之后。原版检查拒绝的全是反例，未测试任何真机程序能否通过。

另用固定版本的模拟器单独复核历史主机设置。两种系统列出的 260 个选项均包含原会话要求的 45 项。仅用于对照的两次省略虚拟时钟测试先报时钟条件不满足。加入原会话的时钟条件后，两个文件名都停在打开缺失的 MAIN。全程要求 CPU 暂停，未提供任何机身文件。这一步只观察主机错误顺序。

macOS 编译时针对 Python 解释器、显示后端及 C++ 链接做了移植，板级源文件与上游版本保持一致。构建原件一般签名校验通过，严格校验提示资源分支属性。安装副本逐字节相同且严格校验通过，使用该副本进行板级测试。两次独立编译的可执行文件完全相同。两个平台此次的可执行文件都与早期记录的 `2a575f28…` 不同。

## 本机实际输入和验收边界

[十项预检](../evidence-portable/retry.json)与上述无固件试验分开执行。下载目录和工作区各识别到一份 [Nikon 原厂更新件](https://downloadcenter.nikonimglib.com/zh-cn/download/fw/611.html)，长 118,069,856 字节。检查前后身份相同。另一项对照把下载件明确识别为 `official_update`。其余七项确认了模拟器的身份，随后均因缺独立 MAIN 停在预检。没有创建相机进程。

在核对的上游历史、发行页、公开运行记录、[官方开源披露](https://imaging.nikon.com/imaging/oss/en/download/ZR_v2.00.html)、[开发套件说明](https://sdk.nikonimaging.com/information/en/)与[官方教程](https://imaging.nikon.com/imaging/support/digitutor/zr.html)中，未找到允许直接加载该独立程序的公开渠道、制备流程或同版托管环境。本次未对更新件做转换，未接机、写卡或刷写。

**原生菜单 0 帧，P0 语言巡检未启动。** 待有获许可的独立程序或厂商提供的同版环境后，须在同一会话核对菜单相邻行往返、两次 C 2.00 版本读数和返回原行，再观察全部可见语言。完整历史布局另缺 `13 43 56 5A 64` 的同机资料。现有结果不能确认机内语言覆盖、Open Gate、双增益或 S-Log3，不能据此刷写。

## 如何复核

归档核对只需 Python 3.12。从研究包根目录运行以下命令。新测记录可用 `--compare` 复核，允许重编后的模拟器指纹不同，要求观察结果保持一致。

```sh
python3.12 -I -B dev/c200/main_source/verify_upstream.py evidence-upstream
```

如需重新对照历史，准备包含指定提交的三个本地 Git 仓库。`XLAB` 是包含原项目 `f80ad88` 的完整仓库，`UPSTREAM` 对应 WonderLantern/zr-qemu，`PR_TREE` 对应 admbe/zr-qemu 且包含 PR 提交 `657f22f`。只检查分支的 Git 树，不执行分支代码。最后一行会读取 GitHub 当前公开元数据，时间和列表可能变化。

```sh
python3.12 -I -B dev/c200/main_source/upstream_history.py "$UPSTREAM" "$PR_TREE" "$XLAB" > history-now.json
cmp history-now.json evidence-upstream/history.json
python3.12 -I -B dev/c200/main_source/upstream_ci.py > ci-now.json
```

在装有 Docker 的 Apple Silicon 主机上，复跑 Linux 检查只需干净的公开模拟器源码。构建需要联网。运行阶段禁网、不挂载宿主目录、只读根文件系统。镜像标签与本项目早期构建分开。

```sh
set -eu
work=$(mktemp -d)
rev=a188b3726b91eab6ae7ea217d0550f62887d10cf
mkdir "$work/context"
git -C "$UPSTREAM" archive --format=tar --output="$work/upstream.tar" "$rev"
tar -xf "$work/upstream.tar" -C "$work/context"
docker build --platform linux/arm64 -t zr-xlab-qemu:a188b37-receipt -f dev/qemu.Dockerfile "$work/context"
python3.12 -I -B dev/c200/main_source/upstream.py --xlab "$XLAB" --linux > "$work/linux.json"
python3.12 -I -B dev/c200/main_source/verify_upstream.py evidence-upstream --compare "$work/linux.json"
```

macOS 重编使用与[同项目原版重编](zr-main-author.md#如何复核)相同的开发工具。`../zr-qemu` 应包含固定的上游提交。`QEMU_TAR` 指向 [QEMU 10.2.4 原始源码归档](https://download.qemu.org/qemu-10.2.4.tar.xz)，启动前会核对长度及 SHA-256。下面的命令在独立虚拟环境中增加合成色条所需的依赖。历史入口使用自身创建的空目录，只做缺文件对照。

```sh
set -eu
work=$(mktemp -d)
python3.12 -m venv "$work/py"
"$work/py/bin/python" -I -m pip install --only-binary=:all: numpy==2.3.5 Pillow==12.0.0
"$work/py/bin/python" -I -B dev/c200/main_source/upstream.py --xlab "$XLAB" --macos "$QEMU_TAR" > "$work/macos.json"
python3.12 -I -B dev/c200/main_source/verify_upstream.py evidence-upstream --compare "$work/macos.json"
```
