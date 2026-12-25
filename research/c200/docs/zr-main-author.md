# ZR C 2.00　从 11 月记录追到 zr-gui 打开 MAIN 的位置

2026-12-25（UTC）

**原版 zr-gui 服务和原版模拟器已一起走到打开 MAIN 的位置。** 两次独立重编、两种文件名都在此处报告缺文件。十项真实输入预检也在创建客体进程前停止。尼康应用没有运行，原生菜单 0 帧，C 2.00 版本页、全部原厂语言及可刷写性均未验证。

[时间线](../evidence-author/timeline.json) · [署名与仓库事件](../evidence-author/accounts.json) · [原版前端](../evidence-author/host.json) · [第一套 QEMU](../evidence-author/trace.json) · [第二套 QEMU](../evidence-author/trace-cold.json) · [目录检查](../evidence-author/folder.json) · [十项预检](../evidence-portable/retry.json)

## 谁在什么时候留下了什么

| 来源 | 可核实的内容 | 证据范围 |
| --- | --- | --- |
| ZR-XLAB，11 月 28 日笔记 | 6 份笔记里，`eg2210_0200i0.b` 出现 3 次。见[跨版本核对](zr-main-portable.md)。 | 未见独立文件的完整指纹，无法确认与次日逐字节一致。 |
| ZR-XLAB，11 月 29 日笔记 | 20 份笔记中，该文件名出现 19 次。[一处登记](https://github.com/tonyxiahua/ZR-XLAB/blob/f80ad885131dbbaabd9d6292f7b83b951af68157/notes/sessions/2026-11-29-option-a-step1-step2.md#L34)同一行写有文件名、89,067,221 字节和 `3816aedf…`。[另一篇](https://github.com/tonyxiahua/ZR-XLAB/blob/f80ad885131dbbaabd9d6292f7b83b951af68157/notes/sessions/2026-11-29-d2-5-firmware-version-page.md#L13-L23)记录了 C 2.00 版本页。 | 无法由笔记恢复当时的目录、原始截屏或加载的文件。 |
| 12 月 5 日和 7 日 | 26 份笔记第 3 行均注明 12 月 5 日整理。当前保留的三次公开提交都在 7 日。[独立输入表](https://github.com/tonyxiahua/ZR-XLAB/blob/f80ad885131dbbaabd9d6292f7b83b951af68157/docs/zr-qemu-c200-inputs.md#L30-L35)才给出完整指纹。 | 三次提交的 GitHub 作者账号关联为空。笔记日期不能证明当日已公开或由某个账号操作。 |
| 12 月 15 日，kaconAh/zr-gui | 上游与分叉仓库返回同一条创建事件，UTC 12:40:49。[首版](https://github.com/kaconAh/zr-gui/commit/4fe4c789905744196f6d0845e966e6e23e1db326)作者字段是 12:39:28，提交字段是 12:41:16。[第二版](https://github.com/kaconAh/zr-gui/commit/fb2815b6c8a584e8e0d8a00fe18af24964ebd915)在 12:47:08 只改了 README。 | 作者字段早于建仓 81 秒。无法据此确定此前何时准备或运行了 MAIN。 |

**两套资料能对上的是完整 SHA-256。** [zr-gui 输入说明](https://github.com/kaconAh/zr-gui/blob/fb2815b6c8a584e8e0d8a00fe18af24964ebd915/docs/firmware-files.md#L5-L14)与 ZR-XLAB 表格登记的是同一目标。两版 GUI 文本使用示例名 `main-c200.bin`，均未出现 `eg2210_0200i0.b`。26 份笔记里也未出现 `kaconAh`、`zr-gui`、`zrui`、`main-c200.bin` 或 `launch.json`。这些是对固定修订的文字检索，不能确定作者是否使用同一份副本。

上游 11 月 28 日的 PR 和 UTC 11 月 27 日 23:32 的评论（北京时间 28 日）都未关联到 GUI 账号。提交搜索曾漏掉两个已知提交，因此本次直接比对 Git 对象、REST 提交列表和仓库事件。只保留与公开项目账号的比较结果。

## 作者公开了准备流程的哪一段

1. [首版说明](https://github.com/kaconAh/zr-gui/blob/4fe4c789905744196f6d0845e966e6e23e1db326/README.md#L80-L101)从**已经持有独立 MAIN 与同机配套资料**开始。两版主机准备程序相同，先校验已有 MAIN，再输出本地配套文件、测试色条和启动清单。[清单只引用原 MAIN 路径](https://github.com/kaconAh/zr-gui/blob/fb2815b6c8a584e8e0d8a00fe18af24964ebd915/docs/firmware-files.md#L22-L28)。挪走原文件后，单独保留清单不能恢复它。
2. 固定到 `fb2815b` 的可达历史有 14 次提交。前 12 次来自上游，最后一次上游提交在 10 月 23 日。507 个不同文件对象最大 6,500,384 字节，没有与目标等长的独立对象。两版工作树各有 161 个文件。核对日该仓库公开分支 1 条，发行、标签、工单、工作流运行和构建附件均为 0。范围限公开可达资料。
3. [尼康下载中心](https://downloadcenter.nikonimglib.com/zh-cn/download/fw/611.html)提供机身更新件 `ZR__0200.bin`，本机匹配 118,069,856 字节。[开源披露](https://imaging.nikon.com/imaging/oss/en/download/ZR_v2.00.html)、[开发套件](https://sdk.nikonimaging.com/information/en/)与[官方教程](https://imaging.nikon.com/imaging/support/digitutor/zr.html)中未查到供模拟器直接使用的授权下载或托管环境。[Z8 项目的 ZR 请求](https://github.com/XinmiaoZhao/NikonFirmwarePatch/issues/75)此次核对仍开放，回复 0 条。公开资料没有说明 GUI 作者最初如何取得该独立程序。

## 原版服务和原版板级代码能否一起走到 MAIN

**可以走到尝试打开文件的位置。** 在两次重新构建中，均保留 zr-gui 首版的服务和板级实现，使用它支持的虚拟 CFexpress 文件。两种文件名均得到指定文件不存在的错误。这个结果表明走到该检查点无需本项目的无卡修订或姿态、时序调整。仍然缺少 MAIN，无法由此确认后续启动。

| 临时目录里缺失的文件 | 原版构建首次观察到 stopped | 独立复编首次观察到 stopped | 合成帧数 |
| --- | --- | --- | --- |
| `main-c200.bin` | 422 ms | 301 ms | 0 |
| `eg2210_0200i0.b` | 424 ms | 298 ms | 0 |

[第一次复核](../evidence-author/pristine.json)与[第二次复核](../evidence-author/pristine-repeat.json)各有六组。`virtual_cf` 中两组使用原版服务和每次新建的 128 MiB 空白稀疏文件。测试前后内容指纹相同，未挂载、格式化或访问实体卡。`trace` 中四组重复下文的无卡对照，其中后三组应用了无卡修订。各组从原版函数生成只含路径的临时清单。提供测试色条时使用原版主机函数生成的固定输入。试验只观察进程、错误类别和帧数，没有相机程序或机身资源。

- 对两次提交各自导出的 97 个构建相关文件逐一核对。实际进入 QEMU 板级目录的 47 个尼康相关源文件和头文件与首版逐字节一致。两次构建使用同一份已核对的 QEMU 10.2.4 源码包，固定生成时间、临时路径映射和 Python 迭代顺序。两次可执行文件完整指纹相同，前 12 位为 `80514acd1d8f`。
- macOS 构建目录中的 QEMU 通过普通签名验证，严格检查报告有额外的图标资源。沿用项目的独立安装流程，原文件与安装副本的可执行文件内容一致。仅运行通过严格签名核验的副本，未重签。这里验证的是本机编译的模拟器，不能据此推断相机接受任何更新。
- 复测时发现前端直接写入 `server.json`，偶尔会在写完前被读到。诊断器现等待两次相邻观察均为同一个稳定的非空文件，再核对服务进程、路径和本机地址。

## 原版服务在哪里停下

在临时目录分别编译两版原版窗口，独立测试 Python 服务。两个窗口包各有 4 个文件，本机各计 276,382 字节。两次 `codesign --verify --strict` 均报告签名所需资源不完整，未安装、运行或重签窗口包。旧工作区 QEMU 普通签名检查通过，严格检查报告额外文件属性。下文所有实际运行的独立模拟器均通过严格检查。

[原版服务](https://github.com/kaconAh/zr-gui/blob/fb2815b6c8a584e8e0d8a00fe18af24964ebd915/zrui/server.py#L2379-L2387)先写 `server.json`，自动开机时[再检查启动清单](https://github.com/kaconAh/zr-gui/blob/fb2815b6c8a584e8e0d8a00fe18af24964ebd915/zrui/server.py#L454-L458)。两版缺清单时均先创建截图目录，随后退出码为 1。关闭自动开机时，状态接口返回 HTTP 200，状态 `off`，无客体 PID，合成帧数 0。

在研发目录与仅含公开源码的独立目录里分别重跑这四组服务检查。唯一不同的是 `qemu_on_disk_verified`。它检查相邻 zr-gui 目录下主机程序的可执行位和文件指纹，在前者为真，后者为假。`--gui` 指定的是 Git 源码库。即使本机有匹配的模拟器，服务仍会在缺清单时停下。

### 与项目的时序调整版对照

这两套构建启用本项目的时序调整，和上面重新编译的原版分开计。首版和末版后端相同。用首版主机函数按临时空目录生成标准路径清单，全程无卡、无机身程序、无机身资源。第一组使用未改动的服务。后三组沿用[本项目的无卡修订](../dev/c200/native/empty-slot.patch)，仅调整主机模拟器配置。两套独立构建各跑四组。下表列出从观察服务到首次读到相应状态的毫秒数，含轮询等待。

| 配置 | 两套遇到的相同错误 | 首次读到无 PID，依次 | 首次读到 stopped，依次 |
| --- | --- | --- | --- |
| 原版无卡，只有清单 | PCIe 参数不一致 | 482、187 | 15,181、15,210 |
| 修正无卡，只有清单 | 缺少统计模型测试输入 | 192、191 | 15,226、15,205 |
| 加入由主机生成并校验的测试色条 | 缺少 `main-c200.bin` | 357、361 | 357、361 |
| 保持上项配置，改指向历史名称 | 缺少 `eg2210_0200i0.b` | 272、354 | 272、354 |

前两组在 QEMU 消失后仍显示 `starting` 约 15 秒。判断启动要同时查客体进程、首条报错和同次运行的 LCD 帧。后两组证明前端能把两种名称送到文件打开操作，未观察到任何 MAIN 字节加载成功。缺少它时无法由此判断机身资源是否足够。

[首版 README 的菜单图](https://github.com/kaconAh/zr-gui/blob/4fe4c789905744196f6d0845e966e6e23e1db326/README.md#L56-L62)在第二次提交撤下了链接，图本身保留。两版的三张图和识别程序指纹相同。按原版识别器，每张图在横纵各偏移 −2 至 +2 像素的 25 个位置都得到相同分类。录像菜单为第 2 个标签、第 4 行高亮，另两张未被分类为菜单。[静态对照](../evidence-author/screens.json)不能证明截图日期、固件版本或本机启动。

## 如何复核

在本文所在目录的上一级使用 Python 3.12。第一行只检查已保存的 10 份记录。十项真实输入预检重新执行后，与[上轮预检](zr-main-portable.md)规范化后的 JSON 逐字节相同，公开包只保留一份。第二行运行新增的离线测试，需要 pytest。

```sh
python3.12 -I -B dev/c200/main_source/verify_author.py evidence-author
python3.12 -I -B -m pytest -q tests/test_zr_main_author.py
```

可用 [author.py](../dev/c200/main_source/author.py) 重查来源。`GUI` 指向本机含上述两次提交及父历史的完整 zr-gui Git 仓库，`XLAB` 指向含 `f80ad88` 的本项目 Git 仓库。`LOCAL` 是要检查的本机普通目录。仅 `--accounts` 访问 GitHub 固定公开接口，当前状态可能变化，旧事件可能过期。

```sh
python3.12 -I -B dev/c200/main_source/author.py --gui "$GUI" --xlab "$XLAB"
python3.12 -I -B dev/c200/main_source/author.py --accounts
python3.12 -I -B dev/c200/main_source/author.py --gui "$GUI" --inspect-gui "$LOCAL"
```

目录检查不会执行旧命令、读取服务记录正文或跟随清单中的路径。退出码 0 只表示所选目录发现完整指纹匹配的文件，2 表示未匹配。核对 `incomplete` 可知有无读取错误或云端缺项。搜索不跨卷，不跟随符号链接，跳过隐藏子目录、应用包等。有多个副本时，路径比较使用第一个匹配项。没有参考仓库时可省略 `--gui`，清单结构标为未核对。

复测主机行为需要 macOS。`--host` 使用 Swift 和原版 Python 服务，`--screens` 使用 Apple Silicon Homebrew 的 FFmpeg。`--trace` 要求[本机已完成独立编译与校验](zr-five-model.md#独立复验包中保留本机构建)，只用临时目录、自生成的测试输入和本机回环接口，不接收现成启动清单。可将记录保存到新的本机文件再核对。实际用时会随主机变化。

```sh
python3.12 -I -B dev/c200/main_source/author.py --gui "$GUI" --host
python3.12 -I -B dev/c200/main_source/author.py --gui "$GUI" --screens
trace_file=$(mktemp)
python3.12 -I -B dev/c200/main_source/author.py --gui "$GUI" --trace > "$trace_file"
python3.12 -I -B dev/c200/main_source/verify_author.py evidence-author --trace "$trace_file"
```

还可单独运行[首版原样编译和六组对照](../dev/c200/main_source/author_stock.py)。使用 Apple Silicon Mac、Xcode 命令行工具及原项目的主机构建依赖。`QEMU_ARCHIVE` 指向本机已备好的 [QEMU 10.2.4 官方源码包](https://download.qemu.org/qemu-10.2.4.tar.xz)。入口校验该源码包和原版 Git 对象，临时编译完成后按上面的条件复验，不接收外部可执行文件、固件或磁盘设备。使用下列命令不需要已安装的旧版 QEMU。

```sh
original_file=$(mktemp)
python3.12 -I -B dev/c200/main_source/author.py --gui "$GUI" --pristine "$QEMU_ARCHIVE" > "$original_file"
python3.12 -I -B dev/c200/main_source/verify_author.py evidence-author --trace "$original_file"
```

## 原生启动仍缺什么

原版流程要求获准在模拟器中使用的独立 C 2.00 MAIN 和匹配的机身资料。现有两种实验布局是否能用原厂应用启动仍未知。下载目录和工作区本次各见一份原厂更新件，均未匹配到 MAIN。原版完整配置还欠 5 项同机资料。未修改更新件，未连接机身、写卡或刷写。发布物不含固件、机身数据、截图、原始日志、已编译程序或可安装更新件。

下一项验收仍按[同进程启动](zr-main-portable.md)进行。须观察会响应按键的设定菜单、相邻行往返、两次 C 2.00 版本读数和返回，再检查 P0 所有原厂语言的地区范围、字形、切换、重启保持与切回。Open Gate、双基础 ISO 切换与锁定、同帧双增益融合、机内 S-Log3 和 Log3G10 另行验收。
