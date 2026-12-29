# 12 月 28 日的 zr-gui 如何启动 ZR C 2.00

2026-12-29 UTC · [输入与历史核对](../dev/c200/inputs28/provenance.json) · [第二份补丁](../dev/c200/inputs28/zr-gui-inputs.patch) · [本次静态检查](../dev/c200/inputs28/verification.json)

**仍缺可以直接加载的原厂 MAIN 和配套机身资料。没有进入尼康菜单，没有录出 H.265 10 位 S-Log3，也没有可刷写的改版固件。** 本次实际运行的是作者未经修改的输入准备工具。它对本机两份同摘要的 `ZR__0200.bin` 都在检查 MAIN 时退出，返回码 2。两份文件各 118,069,856 字节，测试前后摘要相同。指定的机身路径不存在，程序没有读到这一步，也没有生成输出。未执行改版程序或模拟器。

## 12 月 28 日更新了什么

对比 [12 月 15 日末版到 28 日末版](https://github.com/kaconAh/zr-gui/compare/fb2815b6c8a584e8e0d8a00fe18af24964ebd915...56e7c5a0b096b564a0b7d879b56b4cd3edfa1dda)，共 116 个文件有变化。实质变更在 [4d9670e](https://github.com/kaconAh/zr-gui/commit/4d9670e4ef159a30d440fd141247d6d85c0040f8)，[56e7c5a](https://github.com/kaconAh/zr-gui/commit/56e7c5a0b096b564a0b7d879b56b4cd3edfa1dda) 只改了 README。逐一对比四个提交，准备工具、固件说明、预设、两份录像脚本和测试启动样例的 Git 对象及 SHA-256 都没变。

| 线索 | 可以确认 | 尚未确认 |
| --- | --- | --- |
| [ZR-XLAB 的 C 2.00 输入表](https://github.com/tonyxiahua/ZR-XLAB/blob/f80ad885131dbbaabd9d6292f7b83b951af68157/docs/zr-qemu-c200-inputs.md#L32-L35) | `eg2210_0200i0.b` 的长度与完整摘要 | 最早由谁、通过什么渠道交付 |
| [zr-gui 首版说明](https://github.com/kaconAh/zr-gui/commit/4fe4c789905744196f6d0845e966e6e23e1db326)与[文件要求](https://github.com/kaconAh/zr-gui/blob/56e7c5a0b096b564a0b7d879b56b4cd3edfa1dda/docs/firmware-files.md#L3-L26) | `main-c200.bin` 为示例名。作者要求用户已经持有独立 MAIN 和自己机身的资料 | 无从原厂更新包准备这两项输入的公开流程 |
| 同一作者的 zr-airdrop [首版](https://github.com/kaconAh/zr-airdrop/blob/a8cefaffd859432387c9d1de49768a1a6f9bb577/BUILD.md#L5-L15)与[当日末版](https://github.com/kaconAh/zr-airdrop/blob/59548f2c22db7ca12cb0c7918e92a7ac5ad0c055/BUILD.md#L5-L15) | 12 月 28 日 09:46 和 11:19 UTC 已给出相同的原版摘要，示例名 `zr-c200-main.bin` | 同一目标的另一处登记，无法证明 GUI 当时用了同一份本地文件 |
| [录像启动脚本](https://github.com/kaconAh/zr-gui/blob/56e7c5a0b096b564a0b7d879b56b4cd3edfa1dda/tests/live_rec_start.py#L4-L6) | `main_en.bin` 配合 `result.json` 仅出现在命令示例中 | 未附该样本或摘要，无法推断语言、版本和原版身份 |

支持的 MAIN 长度为 **89,067,221 字节**，SHA-256 为 `3816aedfb282d43a789621a7ace741ef3c2696ea318c35a29f2fdac214682978`。在本次可见的 16 个提交、623 个不同文件对象中，没有 `eg2210` 字样。最大文件为 6,500,384 字节的模拟场景。未发现对应长度的主程序、机身镜像或指向它们的 Git LFS 条目。[发布页](https://github.com/kaconAh/zr-gui/releases)未列出版本。文件大小检索无法排除未公开材料或其他封装。

作者的[菜单图](https://github.com/kaconAh/zr-gui/blob/56e7c5a0b096b564a0b7d879b56b4cd3edfa1dda/docs/images/menu.png)显示英文视频拍摄菜单，选中帧尺寸和帧率。[录制图](https://github.com/kaconAh/zr-gui/blob/56e7c5a0b096b564a0b7d879b56b4cd3edfa1dda/docs/images/recording.png)显示 R3D NE、6K 59.94、Log3G10。两图从 12 月 15 日起未变。图中没有固件版本页，也没有 H.265 或 S-Log3 主片证据。

本地另查项目与下载目录的名称、精确长度、已连接云盘的相关文件名，以及 43 份相关 ZIP 的 5,706 个目录项。ZIP 计入副本，未递归解包。未找到匹配的授权输入。[尼康下载中心](https://downloadcenter.nikonimglib.com/zh-cn/download/fw/611.html)提供原厂更新，[开源组件页](https://imaging.nikon.com/imaging/oss/en/download/ZR_v2.00.html)提供组件源码。核查范围内，没有找到可公开复现、获准取得独立启动套件的途径。

## 机身数据何时需要

[准备工具](https://github.com/kaconAh/zr-gui/blob/56e7c5a0b096b564a0b7d879b56b4cd3edfa1dda/tools/prepare_firmware.py#L88-L112)使用两个已有输入。主程序通过长度和摘要核对后，工具再读 268,435,456 字节的机身镜像中的部分数据。下表按输出文件分类。十项合计 7,995,648 字节，含填充和结束标记。[逐项长度和检查方式](../dev/c200/inputs28/provenance.json)列出原始行号。

| 来源 | 准备工具写出的文件 | 检查范围 |
| --- | --- | --- |
| 同机身资料 | `device-parameters.bin`、`resource-13.bin`、`resource-56.bin`、`resource-43.bin` | 对应读取段的长度和开头标志 |
| 同机身资料 | `resource-5a.bin`、`resource-0c.bin` | 只校验读取长度，空前缀不能判定内容 |
| 原版 MAIN | `resource-09.bin` | 默认设置及标志 |
| 模型生成 | `resource-64.bin`、`resource-62.bin`、`resource-50.bin` | 按模型生成固定数据 |

[启动配置](https://github.com/kaconAh/zr-gui/blob/56e7c5a0b096b564a0b7d879b56b4cd3edfa1dda/tools/prepare_firmware.py#L129-L166)只引用 MAIN、这十项输出和工具生成的 `bars.raw`。因此有两种可以继续的输入组合。

- 已持有获授权的独立 MAIN 和同机身的完整资料，可由原有工具准备私有目录。
- 已持有同一套经过确认的 `launch.json`、十项资源、`bars.raw` 和原版 MAIN，可复用该目录。正常启动命令不再引用 256 MiB 原件。只有 `launch.json` 不够，它只保存参数。

这十项是该版准备工具的完整配置。六项来自机身，不能由此推定每项都决定最早的菜单显示。也不能据此把早期八项方案、缺 `0c` 的方案或其他机身的文件直接混用。没有进行删项启动实验。

## 从记录追到实际启动参数

| 文件或功能 | 源码能证明什么 |
| --- | --- |
| `launch.json` | [命令读取器](https://github.com/kaconAh/zr-gui/blob/56e7c5a0b096b564a0b7d879b56b4cd3edfa1dda/zrui/startup_inputs.py#L61-L69)要求字符串数组 `command`。[服务入口](https://github.com/kaconAh/zr-gui/blob/56e7c5a0b096b564a0b7d879b56b4cd3edfa1dda/zrui/server.py#L651-L666)采用 `ZRUI_RUN_RECORD` 指定的记录，`ZRUI_FIRMWARE` 能覆盖其中的 `-kernel`。原版的 `self.c200` 只比较长度。 |
| 上游 `result.json` | [ZRGuest](https://github.com/WonderLantern/zr-qemu/blob/a188b3726b91eab6ae7ea217d0550f62887d10cf/tools/zr/probe_zr_mcu.py#L25)继承的 [ContractGuest](https://github.com/WonderLantern/zr-qemu/blob/a188b3726b91eab6ae7ea217d0550f62887d10cf/tools/zr/contract_guest.py#L60-L65)保存命令和摘要。[失败也可写出报告](https://github.com/WonderLantern/zr-qemu/blob/a188b3726b91eab6ae7ea217d0550f62887d10cf/tools/zr/contract_guest.py#L239-L249)。[这个版本](https://github.com/WonderLantern/zr-qemu/blob/a188b3726b91eab6ae7ea217d0550f62887d10cf/docs/zr-inputs.md#L8-L22)只说明 C 1.11，还提到同名的采集凭据。格式相似不足以确认 2.00 的记录来源。 |
| 短录像的 `result.json` | [live_short_rec.py](https://github.com/kaconAh/zr-gui/blob/56e7c5a0b096b564a0b7d879b56b4cd3edfa1dda/tests/live_short_rec.py#L246-L271)保存循环、影片、错误和主程序路径。它没有启动所需的 `command`。旧版用空白分词，带空格的路径可能被截短。 |
| `identity.json` | [新增身份报告](https://github.com/kaconAh/zr-gui/blob/56e7c5a0b096b564a0b7d879b56b4cd3edfa1dda/zrui/identity.py#L197-L240)保存进程、主程序、库和实际选项。`argv` 与准备阶段的 `command` 不同。[原版身份表](https://github.com/kaconAh/zr-gui/blob/56e7c5a0b096b564a0b7d879b56b4cd3edfa1dda/zrui/identity.py#L127-L154)可直接识别原厂 SHA-256。`.rec.json` 和 `.osd.json` 是可选的附加说明。 |
| 快照、预设和样例 | [快照](https://github.com/kaconAh/zr-gui/blob/56e7c5a0b096b564a0b7d879b56b4cd3edfa1dda/zrui/snapshot.py#L174-L233)依赖已有输入。[启动样例](https://github.com/kaconAh/zr-gui/blob/56e7c5a0b096b564a0b7d879b56b4cd3edfa1dda/tests/launch-fixture.json)只有占位的 `/main.bin`，没有上述十项加载器。更早的 [z63ui](https://github.com/WonderLantern/z63-qemu/blob/25871258722c5cc4888e1c15bc51d98869ba30fc/z63ui/main.go#L50-L76)从另一机型的本地目录读取固件组件。 |

## 当前交付和复验顺序

在 [zr-gui 56e7c5a](https://github.com/kaconAh/zr-gui/tree/56e7c5a0b096b564a0b7d879b56b4cd3edfa1dda) 上先按[第一份补丁的说明](zr-h265-record.md)准备模拟器。再在同一源码树应用[本次补丁](../dev/c200/inputs28/zr-gui-inputs.patch)。第二份补丁只改 Python。以下是有授权输入后使用的命令。本次未运行这些命令中的新增程序。

```sh
# ROOT 指向本研究目录，GUI 指向已应用第一份补丁的 zr-gui
git -C "$GUI" apply --check "$ROOT/dev/c200/inputs28/zr-gui-inputs.patch"
git -C "$GUI" apply "$ROOT/dev/c200/inputs28/zr-gui-inputs.patch"

# MAIN 指向独立主程序，BUNDLE 指向准备好的私有目录
python3.12 -I -B "$GUI/zrui/c200_inputs.py" --main "$MAIN"
python3.12 -I -B "$GUI/zrui/c200_inputs.py" --main "$MAIN" \
    --record "$BUNDLE/launch.json" --directory "$BUNDLE"
```

**第一步，核对有效输入。** 新版准备工具在本地 `launch.json` 附带十一份输出的摘要。移过目录时，校验器先检查原始命令是否符合此版完整布局，再按新路径在内存中生成命令，不改旧记录。`matches-local-receipt` 表示与本地准备时一致，不能证明合法来源或机身归属。旧记录显示 `legacy-unbound`。实验模式在创建虚拟卡前检查最终主程序，更换主程序时也先核对再重启。普通模式仍按上游启动。

**第二步，冷启动验菜单。** 在全新、私有的运行目录中操作。`RUNS` 是新的短路径，留足虚拟卡空间。清除其他实验选项。[原程序](https://github.com/kaconAh/zr-gui/blob/56e7c5a0b096b564a0b7d879b56b4cd3edfa1dda/zrui/server.py#L1054-L1057)默认可能在 PHOTO 下自动调整待机，也可能主动切换 VIDEO。首次只观察原厂响应。

```sh
unset ZR_XLAB_MAIN10 ZRUI_EXTRA_ARGS ZRUI_PRESET ZRUI_DIRECT_VIDEO
export ZRUI_RUN_RECORD="$BUNDLE/launch.json" ZRUI_FIRMWARE="$MAIN"
export ZR_XLAB_C200_CHECK=1 ZR_XLAB_C200_DIR="$BUNDLE" ZRUI_SNAPSHOT=0
ZRUI_PHOTO_NO_STANDBY=0 "$GUI/zrui/run.sh" --mode photo --open --port 0 --runs-dir "$RUNS"
```

在同一进程内用 [M 键](https://github.com/kaconAh/zr-gui/blob/56e7c5a0b096b564a0b7d879b56b4cd3edfa1dda/zrui/web/app.js#L1166)进入菜单，等待 LCD 变化，选择设定菜单中的固件版本，返回、移动光标并再进一次。记录相同会话的 PID、递增帧号、可见焦点变化、两次 C 2.00 版本页和本地身份报告。另核对 P0 各原厂语言的列表、字形、切换和重启保持。所有菜单帧、设备文件、卡和日志留在本地。

**第三步，验主片。** 只有原生菜单响应得到确认后才做。上游 [H.265 预设](https://github.com/kaconAh/zr-gui/blob/56e7c5a0b096b564a0b7d879b56b4cd3edfa1dda/zrui/presets.json#L112-L132)选 8 位。[录像脚本](https://github.com/kaconAh/zr-gui/blob/56e7c5a0b096b564a0b7d879b56b4cd3edfa1dda/tests/live_short_rec.py#L205-L225)会清掉继承的 `ZR_` 和 `ZRUI_` 开关。另一个[黑屏恢复分支](https://github.com/kaconAh/zr-gui/blob/56e7c5a0b096b564a0b7d879b56b4cd3edfa1dda/zrui/server.py#L1403-L1425)最后切到 R3D。本次测量模式显式区分对照和实验，保留虚拟卡副本，关闭 Main10 的格式回退并在预设结束时[回读编码模式](https://github.com/kaconAh/zr-gui/blob/56e7c5a0b096b564a0b7d879b56b4cd3edfa1dda/zrui/ai_control.py#L1423-L1428)。回读值须为 3。H.265 10 位菜单位置源于[原厂格式表](https://onlinemanual.nikonimglib.com/zr/zh-cn-prc/19-01.html)，仍需实测。

```sh
# CARD 是已关闭的虚拟卡文件，CHART 为第一份补丁的原始 scene14.nz9raw
# 每轮均使用同一张初始虚拟卡的独立副本，保留原始 MOV
for mode in reference slog3
do
    python3.12 -I -B "$GUI/tests/live_short_rec.py" --main10-check "$mode" \
        --main "$MAIN" --run-record "$BUNDLE/launch.json" --prepared-dir "$BUNDLE" \
        --card "$CARD" --scene14 "$CHART" --cycles 2 --hold 2 --active || break
done
```

以上是短片检查。上游 [C 1.11 长录方案](https://github.com/WonderLantern/zr-qemu/blob/a188b3726b91eab6ae7ea217d0550f62887d10cf/tools/zr/profiles/zr-native-main10-shared221.json#L1-L5)要求两次至少 30 秒并返回菜单，不能用短片覆盖长录稳定性。比较两轮数据时先核对主程序、资源组、模拟器、场景摘要、曝光、白平衡、帧率、图幅与色调。脚本不会固定所有机内参数。两次运行各有独立的私有目录。

- [ffprobe](https://ffmpeg.org/ffprobe.html)读取新 MOV 的视频流和逐帧时间戳。检查 HEVC Main 10、`yuv420p10le`、可见尺寸、帧数和 PTS 单调性。测量阶段使用关机后虚拟卡上一段主片的临时逐字节副本，正常结束时清除，卡副本保留。
- [FFmpeg](https://ffmpeg.org/ffmpeg.html)禁用自动像素格式转换，读取中间帧的原生 10 位样本。以未偏移、未裁切的 16:9 场景为前提，取 512 个灰阶、8 个中性块、8 个彩色块中心的 5 × 5 中位数。对照[参考数据](../dev/c200/record/build-evidence.json)和 [Z8 实拍说明](https://github.com/XinmiaoZhao/NikonFirmwarePatch/blob/b01d1a6ab7c4db0db5419e74cc57f4c0366f84cf/docs/log-colour-report.md#L5-L9)，重点检查黑位 95、18% 灰 420 以及各色块的色差。
- 结果记录在各自的 `result.json`。编码日志的有效像素数和尺寸只能作总量核对。仍须检查画面对位、曝光、逐帧对应、文件标签、回放及重启。脚本不会自动宣布 S-Log3 成功。原厂手册列出的 [H.265 10 位 Log3G10](https://onlinemanual.nikonimglib.com/zr/zh-cn-prc/80-04.html)与 S-Log3 是不同的曲线。

## 这次验证到哪一步

两份补丁已在干净源码树顺序应用。五个改动文件逐字节一致，28 个 Python 文件通过语法编译，131 份 QEMU 源文件与前次构建清单吻合。四个脚本和模块通过 Ruff 所选规则与 ty 检查。`server.py` 保留原有两条 Ruff 和 25 条 ty 诊断，忽略行列号后内容一致。本次没有重编或运行宿主模拟器。上次构建有 GnuTLS 最低系统版本提示，运行兼容性待验。

色彩转换在模拟器的主片模型中。没有向尼康 MAIN 写入功能，尚无机身 ISP 标定、可安装构建或恢复验证。请勿把更新包、虚拟卡、模拟器或本研究补丁当作改版固件刷写。
