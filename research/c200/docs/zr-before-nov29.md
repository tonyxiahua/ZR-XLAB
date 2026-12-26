# Nikon ZR C 2.00　11 月 29 日以前的 MAIN 记录与启动复查

2026-12-24 · Apple Silicon · 本地实验记录

**本机没有进入尼康原生菜单。** 找到的最早一组明确线索已前移到 **11 月 28 日**。当天一份会话的结果段同时写了 `eg2210_0200i0.b` 和 89,067,221 字节。到 29 日才在所核对的输入表中看到完整文件指纹和本地存放状态。现有公开资料能复核文件身份和加载方式，未找到从公开发行物获得可独立加载、获授权 MAIN 的可复现流程。

## 记录写了什么，何时才公开

| 时间 | 可核对的事实 | 能得出的结论 |
| --- | --- | --- |
| 11 月 27 日 23:32:38 UTC | [原作者在 zr-qemu 的评论](https://github.com/WonderLantern/zr-qemu/issues/1#issuecomment-7230221427)说明当时不能提供机身记录或明文。24 日开帖的是另一人。评论没有给出独立文件名。 | 可独立定时的公开发言。不能从无法提供文件推断作者是否已持有文件。 |
| 标注 11 月 27 日 | [项目索引](https://github.com/tonyxiahua/ZR-XLAB/blob/f80ad885131dbbaabd9d6292f7b83b951af68157/notes/README.md#L3-L15)所列研究目录中，有 5 篇明确标注当天的研究。都提到更新包，未见独立 MAIN 文件名、长度或完整指纹。`SUMMARY.md` 第 33、40 行把 C 2.00 原厂启动列在预期功能中。 | 当时的研究目标，无法据此确认启动。 |
| 标注 11 月 28 日 | 截止 29 日前的 7 篇会话，27 日 1 篇，28 日 6 篇。其中 1 篇的结果段出现 3 次文件名，第 131、133 行分别为名称、长度。另 1 篇只匹配长度。7 篇均未出现后来登记的完整 MAIN 指纹。 | 28 日已有具体文件记录。无法独立验证当天文件的内容、形成时刻，或它和 29 日登记件逐字节相同。 |
| 同为 11 月 28 日 | [模拟器准备笔记](https://github.com/tonyxiahua/ZR-XLAB/blob/f80ad885131dbbaabd9d6292f7b83b951af68157/notes/sessions/2026-11-28-zr200-emulator-readiness.md#L1-L17)明确限定不使用固件，记为 0 次提交。 | 单看这一篇会漏掉同日另一份记录。 |
| 11 月 29 日 | [步骤记录](https://github.com/tonyxiahua/ZR-XLAB/blob/f80ad885131dbbaabd9d6292f7b83b951af68157/notes/sessions/2026-11-29-option-a-step1-step2.md#L9-L16)以已有本地文件为输入。[输入清单](https://github.com/tonyxiahua/ZR-XLAB/blob/f80ad885131dbbaabd9d6292f7b83b951af68157/docs/zr-qemu-c200-inputs.md#L114-L128)标为本地已有、Git 忽略，[身份表](https://github.com/tonyxiahua/ZR-XLAB/blob/f80ad885131dbbaabd9d6292f7b83b951af68157/docs/zr-qemu-c200-inputs.md#L30-L35)给出完整 SHA-256。 | 公开的可复查起点是已经准备好的独立 MAIN。后来的 [D2.5 版本页](https://github.com/tonyxiahua/ZR-XLAB/blob/f80ad885131dbbaabd9d6292f7b83b951af68157/notes/sessions/2026-11-29-d2-5-firmware-version-page.md#L13-L28)是作者的记录。本机没有复现。 |

**时间证据有两层。** 临界日按会话标题日期判断。公开评论按 UTC，若换成 12 月提交使用的 +03:00 偏移，就是 11 月 28 日 02:32:38。会话没有可比的可靠时分，无法细排同一天的先后。7 篇笔记都标注 12 月 5 日转换。三次保留的 Git 提交都在 12 月 7 日，七篇的文件对象逐项相同。

GitHub 的[分支元数据](https://api.github.com/repos/tonyxiahua/ZR-XLAB)当前把来源和父仓库都指向[作者的撤档说明](https://github.com/alperkaganavci/zr-opengate-takedown-request/blob/ebf826de2a50734ee6fc761a6a81a64f66d20635/README.md#L1-L7)。该仓库的所有者与评论者账号相同。12 月 13 日的说明提交仅保留 README，唯一父提交是 ZR-XLAB 所保留的 `f80ad885`。12 月 22 日是当前分支仓库的创建日。早先记录的旧地址现在匿名请求返回 404，不能据此断言材料已经删除。未恢复或分发被撤下的项目。

## 将三个作者的工作放到同一时间点

先沿现存仓库第一父提交链，取截至 11 月 28 日 23:59:59 UTC 的版本，再和后来的代码比较。提交日不能代替公开日。

| 项目 | 可复查的输入和结果 |
| --- | --- |
| [zr-qemu](https://github.com/WonderLantern/zr-qemu/blob/a188b3726b91eab6ae7ea217d0550f62887d10cf/docs/zr-inputs.md#L1-L12) | 当时 `a188b37` 要求用户提供 C 1.11 的独立程序，88,157,349 字节。该配置核对的是旧版程序。 |
| [zr-gui](https://github.com/kaconAh/zr-gui/blob/fb2815b6c8a584e8e0d8a00fe18af24964ebd915/docs/firmware-files.md#L5-L38) | `prepare_firmware.py` 到 12 月 15 日的 `4fe4c78` 才进入这条提交链。[准备程序](https://github.com/kaconAh/zr-gui/blob/fb2815b6c8a584e8e0d8a00fe18af24964ebd915/tools/prepare_firmware.py#L141-L166)先核对 MAIN，后处理机身输入。输出为资源、测试色条和启动清单。清单指向已经存在的 MAIN，菜单、字体和图标由它提供。只复制输出目录不会带上 MAIN，清单仍依赖原路径。 |
| [Z8 模拟器](https://github.com/WonderLantern/z8-qemu/blob/c24e33460ab311b8b120b19ba25f532ccef1b391/tools/runtime.py#L7-L21) | 11 月 8 日的 `d50b07d` 与链接版本的运行器完全相同，要求本地 Z8 C 3.11 MAIN，81,807,709 字节。外设建模无法提供 ZR 应用程序。 |
| [NikonFirmwarePatch v0.5.1 的验证说明](https://github.com/XinmiaoZhao/NikonFirmwarePatch/blob/25fefa1e17f321ee285bea77b3c54427f9912e4b/docs/validation.md#L32-L36) | [作者的验证表](https://github.com/XinmiaoZhao/NikonFirmwarePatch/blob/25fefa1e17f321ee285bea77b3c54427f9912e4b/docs/validation-summary.json)中 15 组有限启动检查标为通过，14 组为模拟器，1 组为真机。可以借鉴冷启动、版本读数和菜单往返的验收步骤。本轮没有运行 Z8 固件。 |

2026-12-26 更正　`v0.5.1` 标签指向 `25fefa1`。原时间线里的 `8ef50cb` 是它的直接子提交。上表已改用标签对应的文档。两个提交的验证表与验证说明内容相同，README 有变化。[文件标识对照](zr-c110-records.md)说明了这次更正。

[公开文件表](https://api.github.com/repos/tonyxiahua/ZR-XLAB/git/trees/f80ad885131dbbaabd9d6292f7b83b951af68157?recursive=1)和本机 Git 一致。ZR-XLAB 156 个文件，最大 98,391 字节。两个更早提交只有 README 不同。zr-qemu 固定版 289 个文件，最大 1,138,212 字节。zr-gui `fb2815b` 有 161 个文件，最大 6,500,384 字节。按长度也未发现改名的完整独立 MAIN。此检查只覆盖这些 Git 文件，不涵盖私人电脑和未发布的材料。

重新读取[尼康 ZR 2.00 开源披露包](https://imaging.nikon.com/imaging/oss/en/download/ZR_v2.00.html)，12 个组件内 72,486 个普通文件的名称和内容核对结果与先前相同，最大文件 14,151,474 字节。没有与 MAIN 长度一致的文件或 `launch.json`。[官方更新页](https://downloadcenter.nikonimglib.com/zh-cn/download/fw/611.html)提供相机更新件，[开发者资料](https://sdk.nikonimaging.com/information/en/)列出遥控及图像 SDK。未在这些来源发现供模拟器直接使用的尼康应用。开源包的内容不能说明专有机内功能是否存在。

## 复跑 11 月 27 日那套检查

[11 月 29 日的回顾](https://github.com/tonyxiahua/ZR-XLAB/blob/f80ad885131dbbaabd9d6292f7b83b951af68157/docs/zr-qemu-c200-inputs.md#L10-L17)写到 27 日有 10+9 项通过。保留的材料里没有当日原始回执。逐项核对固定版本的两份检查脚本后，得到以下边界。

- [EMU-01 的 10 项](https://github.com/tonyxiahua/ZR-XLAB/blob/f80ad885131dbbaabd9d6292f7b83b951af68157/tools/zr_vm.py#L658-L692)检查主机资源、虚拟机配置、系统、挂载隔离、停机与资源释放。
- [EMU-02 的 9 项](https://github.com/tonyxiahua/ZR-XLAB/blob/f80ad885131dbbaabd9d6292f7b83b951af68157/tools/zr_qemu_qualify.py#L64-L74)包括发布清单、单元与像素测试、双任务构建、四项 QEMU 诊断、虚拟卡和停机。没有 C 2.00 菜单读数这一项。

使用同一 `a188b37` 的现有 ARM64 Linux 容器，禁网、无宿主机挂载、只读根目录、非 root 用户。重做其中六项，发布清单 289 个文件、33 项 Python 测试及 C 像素测试通过。另四个脚本在创建进程时逐次核对实际 `-kernel` 输入。以下是**每轮**结果，多轮 JSON 一致。

| 诊断 | ZR 进程 | Z9 进程 | 输入与执行 |
| --- | ---: | ---: | --- |
| [启动检查](https://github.com/WonderLantern/zr-qemu/blob/a188b3726b91eab6ae7ea217d0550f62887d10cf/tools/smoke_qemu.py) | 0 | 1 | 4 字节全零，CPU 暂停 |
| [视频选项](https://github.com/WonderLantern/zr-qemu/blob/a188b3726b91eab6ae7ea217d0550f62887d10cf/tools/check_video_options.py) | 2 | 2 | 4 字节全零，CPU 暂停 |
| [接收帧](https://github.com/WonderLantern/zr-qemu/blob/a188b3726b91eab6ae7ea217d0550f62887d10cf/tools/check_receiver_frames.py) | 4 | 4 | 4 字节全零，qtest 设备检查 |
| [事件检查](https://github.com/WonderLantern/zr-qemu/blob/a188b3726b91eab6ae7ea217d0550f62887d10cf/tools/check_service_events.py#L60-L87) | 0 | 1 | 上游自写 100 字节测试程序，TCG |
| **合计** | **6** | **8** | **14 个进程，使用尼康 MAIN 的为 0** |

没有重建当时的 Lima 虚拟机，未把旧机器的停机、特定构建或虚拟卡检查算入通过数。上述实测说明这些诊断能在没有尼康应用时通过，不能据此倒推作者那几天是否另行启动过相机。

## 本机菜单入口的实际结果

[既有入口](../dev/c200/five/launch.command)的两种菜单配置均保留无卡、不强制语言、不加载 `0C` 的设置。`--only09` 只重现早期输入选择，控制器顺序和姿态响应沿用本机重建的假设。[五项对照](zr-five-model.md)只加载有公共依据的片段，余下的 2,494,687 字节维持模拟器复位状态。现有证据不能确认五项能否省略。

| 试验 | 结果 |
| --- | --- |
| `--menu --only09` 和 `--menu` | 两次均核对了本地模拟器，缺独立 MAIN，返回 2。未启动尼康程序。 |
| 显式指定下载的 `ZR__0200.bin` | 118,069,856 字节，完整指纹匹配原厂更新件。被识别为更新包，没有交给 QEMU。 |
| 新增 `--main-dir`，分别检查下载目录与工作区 | 两处各有一个相同内容的更新件。按完整指纹查到的独立 MAIN 均为 0，无读取异常。 |

[目录检查](../dev/c200/five/main_folder.py)只检查显式指定的本地目录及同一卷中的普通子目录。按长度筛选，按全文件 SHA-256 复核，改名和扩展名不影响结果。跳过符号链接、隐藏子目录、常见应用包、`node_modules` 以及未落地的云端占位。找不到时不回退到其他输入路径。没有合格件且检查不完整返回 1，完整检查未命中返回 2。匿名结果不写入路径。文件身份匹配不能代替使用授权。

**原厂应用启动 0 次，原生 LCD 0 帧。** 现阶段缺少获授权且身份匹配的独立 C 2.00 MAIN。若有合格输入，先单独比较两个配置，观察同一进程进入设定菜单、移动到相邻行、返回原行，每个位置重复取样。另做版本页确认，保留地区语言原貌。S-Log3、多语言、Log3G10 和 Open Gate 仍待验证。没有连接机身、写卡、刷写或发布。

## 复验方法

在解压目录用 Python 3.12。第一组只校验随包结果，不访问网络、相机输入或 Docker。

```sh
shasum -a 256 -c SHA256SUMS
python3.12 -I -B dev/c200/before/verify.py evidence-before
python3.12 -I -B dev/c200/five/verify.py evidence
```

[时间线程序](../dev/c200/before/timeline.py)不加参数时读取本机原始工作区的四套 Git 缓存和固定检出目录，复验包不包含这些仓库。可在复验包中独立联网重查公开关系和会话目录，仅访问指定 GitHub 元数据和那条评论。若有官方 GPL 源码包，再运行最后两行。输入为尼康开源披露的 `.tar.xz`。

```sh
python3.12 -I -B dev/c200/before/timeline.py --online > public-now.json
cmp public-now.json evidence-before/public.json
python3.12 -I -B dev/c200/compare_oss.py --zr-only ZR_v2.00-GPL_sources.tar.xz > oss-now.json
cmp oss-now.json evidence-before/official.json
```

[无固件实验](../dev/c200/before/board.py)使用本机已有的 `zr-xlab-qemu:a188b37` 镜像。其他 Apple Silicon 主机有 Docker 和 Git 时，可在复验包根目录用下列命令从公开源构建。构建需要联网，运行时不联网。依赖版本可能影响新构建的二进制摘要，程序会单独核对实际诊断输入和进程数量。

```sh
set -eu
rev=a188b3726b91eab6ae7ea217d0550f62887d10cf
work=$(mktemp -d)
git clone --no-checkout https://github.com/WonderLantern/zr-qemu.git "$work/source"
mkdir "$work/context"
git -C "$work/source" archive -o "$work/source.tar" "$rev"
tar -xf "$work/source.tar" -C "$work/context"
docker build --platform linux/arm64 -f dev/qemu.Dockerfile -t zr-xlab-qemu:a188b37 "$work/context"
python3.12 -I -B dev/c200/before/board.py > board-now.json
```

原工作区将 `evidence-before` 换为 `build/checks/zr-history/evidence`。独立菜单模拟器的构建见[五项模型说明](zr-five-model.md#独立复验包中保留本机构建)。在本机项目根目录可这样核对目录和启动状态。第一行只检查，后两行属于单独的菜单试验，实际执行需要合格且已获授权的独立程序。

```sh
dev/c200/five/launch.command --check --main-dir "$HOME/Downloads"
dev/c200/five/launch.command --menu --only09 --main-dir "$HOME/Downloads"
dev/c200/five/launch.command --menu --main-dir "$HOME/Downloads"
```
