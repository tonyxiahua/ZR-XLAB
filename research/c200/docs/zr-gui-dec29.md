# ZR C 2.00 原生菜单和 H.265 主片的复核方法

2026-12-29 UTC · [本次模拟器源码差异](../dev/c200/gui29/zr-gui-dec29.patch) · [构建与验证记录](../dev/c200/gui29/verification.json) · [增量测量版与逐帧证据](zr-main10-chart.md)

**尚未取得能加载的 MAIN 和对应机身输入，未进入尼康菜单。机内 S-Log3 还没录出，没有可刷写真机的改版固件。** 本轮交付物供 macOS ARM64 模拟器研究使用。已在 C 2.00 的机身无需为此重装原厂更新。

## MAIN 从哪里来

对比 [12 月 29 日更新](https://github.com/kaconAh/zr-gui/commit/5d6c120dba52b3dd1d20010b188c6033467cc36e)与父提交 `56e7c5a`，上游改了 46 个文件。与启动直接相关的[输入说明](https://github.com/kaconAh/zr-gui/blob/5d6c120dba52b3dd1d20010b188c6033467cc36e/docs/firmware-files.md#L1-L14)和[准备工具](https://github.com/kaconAh/zr-gui/blob/5d6c120dba52b3dd1d20010b188c6033467cc36e/tools/prepare_firmware.py#L141-L161)均逐字节未变。向前核对了 [zr-airdrop 首次提交及两次更新](https://github.com/tonyxiahua/ZR-XLAB/blob/ac3a56dc1e6e9fba1d2c9799758e2d30c8029e78/research/c200/docs/zr-airdrop-main.md)。该项目也把主程序当成已有文件。[构建说明](https://github.com/kaconAh/zr-airdrop/blob/59548f2c22db7ca12cb0c7918e92a7ac5ad0c055/BUILD.md#L5-L15)没有提供取得它的步骤。

| 输入 | 已核对的用途 | 当前能否进入下一步 |
| --- | --- | --- |
| 原厂 `ZR__0200.bin` | 118,069,856 字节。[尼康 C 2.00 说明](https://downloadcenter.nikonimglib.com/zh-cn/download/fw/611.html)记载加入了 H.265 10 位 MOV 的 Log3G10 | [原版准备工具的检查记录](zr-gui-c200-inputs.md)显示，两份相同原厂包均在 MAIN 检查处退出。没有启动 |
| `eg2210_0200i0.b`、`main-c200.bin`、`zr-c200-main.bin` | 多处资料指向 89,067,221 字节、SHA-256 为 `3816aedfb282d43a789621a7ace741ef3c2696ea318c35a29f2fdac214682978` 的独立程序 | 本轮仍未获得匹配且可用的文件。公开摘要只能核对身份 |
| 机身输入 | [上游说明](https://github.com/kaconAh/zr-gui/blob/5d6c120dba52b3dd1d20010b188c6033467cc36e/docs/firmware-files.md#L22-L38)列出 256 MiB 机身镜像和 MAIN 共同准备的十项资源，另有测试场景和启动记录 | 未取得配套输入。新版本的温度设定无法代替这些数据。哪些文件可省仍无冷启动证据 |

公开的应用开发资料中，已核对[尼康 SDK 清单](https://sdk.nikonimaging.com/apply/)。本次没有发现公开可复现且获授权的独立 MAIN 来源或支持机内改版签名、安装、失败恢复的开发通道。缺少这两类条件时，模拟器程序和 [ARM64 功能库](https://github.com/tonyxiahua/ZR-XLAB/blob/ac3a56dc1e6e9fba1d2c9799758e2d30c8029e78/research/c200/dev/c200/integrated/zr_control.h)均不能交给相机升级。

## 开发工具能否提供 MAIN

以下为 2026 年 12 月 29 日核对的公开说明。只核对文档和项目版本，未取得这些 SDK 的私有内容或厂商授权环境。

| 入口 | 公开说明覆盖的内容 | 与本次启动的关系 |
| --- | --- | --- |
| [尼康 SDK](https://sdk.nikonimaging.com/information/en/) | Remote Module SDK 2.0.0 的支持名单有 ZR，NEF/NRW Image SDK 增加了 ZR 支持。 | 遥控和读图工具，清单未给出独立 MAIN。 |
| [尼康 ZR 2.00 开源代码](https://imaging.nikon.com/imaging/oss/en/download/ZR_v2.00.html) | 随该版本提供的开源组件及许可。 | [启动要求](https://github.com/kaconAh/zr-gui/blob/5d6c120dba52b3dd1d20010b188c6033467cc36e/docs/firmware-files.md#L30-L38)另需相机程序、菜单、字体和每台机身的数据。 |
| [RED R3D SDK](https://www.red.com/download/r3d-sdk) | 支持 R3D NE 素材和自定义文件 I/O。 | 素材处理记录不能证明支持写入 ZR 机内录像链路。 |
| [RED RCP2](https://www.red.com/download/rcp2-documentation) 和[硬件开发包](https://www.red.com/download/hardware-development-kit) | 本次查看的 RCP2 清单列 KOMODO、KOMODO-X 和 V-RAPTOR 系列。硬件包 1.0.1 为 DSMC2 机身外形图。 | 没有列出 ZR 原生菜单模拟环境。 |
| [Z8 UI SDK](https://github.com/YCX81/z8-ui/blob/e5ceb320fe5e26cdeb4d4ea31fc321900d31b3ac/README.md#L25-L54) | 样例依赖已安装的 ZUIP 宿主，原厂资源和程序不在项目内。 | Z8 离线预览不能提供 ZR C 2.00 的原生版本页或机内安装支持。 |

以上资料未给出针对已装 C 2.00 的改版签名、升级或失败恢复办法。

## P0 先关掉英语偏好

上一次记录中的启动示例没有明确关闭英语偏好。本节取代那条示例。[启动参数](https://github.com/kaconAh/zr-gui/blob/5d6c120dba52b3dd1d20010b188c6033467cc36e/zrui/server.py#L4527-L4555)默认启用英语模型。[状态字段](https://github.com/kaconAh/zr-gui/blob/5d6c120dba52b3dd1d20010b188c6033467cc36e/zrui/server.py#L3149)由该开关决定，原界面把它[显示成当前语言](https://github.com/kaconAh/zr-gui/blob/5d6c120dba52b3dd1d20010b188c6033467cc36e/zrui/web/app.js#L596)。关闭开关也不能据此判定语言是日语。另一个干扰来自[英语菜单预设](https://github.com/kaconAh/zr-gui/blob/5d6c120dba52b3dd1d20010b188c6033467cc36e/docs/known-issues.md#L46-L51)，它们不能直接验收其他语言。

新增的 `--xlab-native-menu` 使用 PHOTO 冷启动、空卡槽、无快照、无英语覆盖、无自动菜单预设和无录像实验。界面只报告启动偏好，实际选择要读 LCD。只对照说明书的语种、翻译文件、服务端字段或一张静态菜单图都不足以计算覆盖率。[尼康说明](https://onlinemanual.nikonimglib.com/zr/zh-cn/09-06-04.html)指出可选语言与原销售地相关，目标机销售地待核实。

先按[拍照启动配置](zr-menu-boot.md)应用菜单增量。下方命令默认使用固定色条和手动镜头。该增量仅修改宿主启动与截图记录。

如果已有获准使用的独立 MAIN 和六项同机身的完整资源，但缺 `launch.json`，先看[私有输入准备](zr-six-inputs.md)。已有启动记录时保留原件并核对全套资料。

仅在已有获授权、符合本版本的 MAIN 和私有准备目录后执行以下步骤。使用短路径的全新私有运行目录，保留此前的设置和原件。程序会检查目录权限、输入文件和启动记录。以下为复验入口，本轮没有执行。

```sh
# GUI 指向本次已装好宿主补丁的 zr-gui 目录
# MAIN 指向获准使用的独立原版主程序，BUNDLE 是与其匹配的私有准备目录
RUNS=$(mktemp -d /private/tmp/zr-menu.XXXXXXXX)
env -i HOME="$HOME" PATH="$PATH" \
    ZRUI_RUN_RECORD="$BUNDLE/launch.json" ZRUI_FIRMWARE="$MAIN" ZR_XLAB_C200_DIR="$BUNDLE" \
    python3.12 -I -B "$GUI/zrui/server.py" --xlab-native-menu --mode photo \
    --port 0 --runs-dir "$RUNS" --open
```

1. 等身份和时钟回读完成。有[机背按键增量](zr-menu-access.md)时先在拍摄画面按住 I，核对实际显示。单独的对照会话及旧版使用 [M 键](https://github.com/kaconAh/zr-gui/blob/5d6c120dba52b3dd1d20010b188c6033467cc36e/zrui/web/app.js#L1207)。看到主菜单后进入设定菜单，移动到固件版本行。用[截图按钮](https://github.com/kaconAh/zr-gui/blob/5d6c120dba52b3dd1d20010b188c6033467cc36e/zrui/web/app.js#L947-L953)依次保存版本行、相邻行、回到原行、打开版本页、退出、再次打开、再次退出。两次读数都要在同一张 LCD 中看见版本标题和 C 2.00。确认光标往返、同一进程与运行编号、递增帧序号和真实画面变化。
2. 每次点击把当前的 1280 × 800 RGB 画面无缩放存为 PNG，并在同一私有目录写入 JSON。保留 LCD 原始帧与 PNG 的摘要、帧序号、合成计数、运行编号、进程、输入组和身份文件摘要。重复帧不会变成新的操作证据。缺少身份、进程更换、媒体变更或发生固件与显示故障时，停止采用该组记录。
3. 在同一机身配置上打开语言列表，记录原选择、全部可见自称、滚动与边界。逐项切换，查看设置、拍摄、回放界面的字形、方向、截断和缺字。若不显示语言项，记录销售版本和实际画面，不据此推断全球支持范围。
4. 在本模式点击 **Save & restart**。原版[重启按钮](https://github.com/kaconAh/zr-gui/blob/5d6c120dba52b3dd1d20010b188c6033467cc36e/zrui/web/app.js#L934-L940)只调用普通重启。这里显式请求[保存后重启](https://github.com/kaconAh/zr-gui/blob/5d6c120dba52b3dd1d20010b188c6033467cc36e/zrui/server.py#L4178-L4191)。上游的[设置保存](https://github.com/kaconAh/zr-gui/blob/5d6c120dba52b3dd1d20010b188c6033467cc36e/zrui/settings_save.py#L253-L281)会等原生关机写入并重启。只对已完成、启动编号变化、储存副本与下一次启动前设置输入摘要相同的情况建立 `save_link`。这只能证明选择了同一组设置输入，还需人工核对重启后同一语言的实际菜单。每轮恢复原选择。截图、设置、输入和日志保持本地。

## 录像要把画面追到 MOV

上游的[录制脚本](https://github.com/kaconAh/zr-gui/blob/5d6c120dba52b3dd1d20010b188c6033467cc36e/tests/live_short_rec.py#L205-L225)在显式直启时才写入开关，而[服务端](https://github.com/kaconAh/zr-gui/blob/5d6c120dba52b3dd1d20010b188c6033467cc36e/zrui/server.py#L495-L501)默认直启 VIDEO。测量必须明确设置 `ZRUI_DIRECT_VIDEO=0`，才能验证从 PHOTO 切到 VIDEO 的路径。两组均使用英语预设，单独验证主片，不用作 P0 的证据。

1. 先完成上述版本页和语言检查。再按[主片测量命令](zr-gui-c200-inputs.md#当前交付和复验顺序)的第三步执行两次独立冷启动，使用同一初始虚拟卡、相同输入组、`scene14.nz9raw`、固定曝光与白平衡。只使用本版合并补丁，保留未修改的对照组。机身原本的 Log3G10 仍需要另录基准片。
2. [新版编码线程](https://github.com/kaconAh/zr-gui/blob/5d6c120dba52b3dd1d20010b188c6033467cc36e/qemu/nikon-z9-wave5.h#L250-L265)在工作线程计算完整输入的 CRC。可见 10 位样本的比较仍在取得缓冲前进行。按[等待逻辑](https://github.com/kaconAh/zr-gui/blob/5d6c120dba52b3dd1d20010b188c6033467cc36e/qemu/nikon-z9-wave5.h#L399-L409)显式请求同步，并从 [QOM 回读](https://github.com/kaconAh/zr-gui/blob/5d6c120dba52b3dd1d20010b188c6033467cc36e/zrui/server.py#L1240-L1259)确认。时钟选项与模拟器实际报告分开记录。每次 REC 前、STOP 返回后和最终文件关闭时核对进程、启动、卡、场景、故障和模拟温度输入。两段共五次边界采样，无法替代连续遥测。
3. 只在实验组启用[线性 RGGB14 转 S-Log3 的宿主适配器](../dev/c200/color/zr_main10.inc)。校验实验帧的可见亮度样本数与低两位分布。该场景下若所有亮度码值均为 4 的倍数，拒绝该段。即使低位有变化，也不能证明 10 位有效精度。上游[已知限制](https://github.com/kaconAh/zr-gui/blob/5d6c120dba52b3dd1d20010b188c6033467cc36e/docs/known-issues.md#L25-L39)明确警告 10 位 H.265 的画面可能只有 8 位精度。
4. 保存 [x265 输出](https://github.com/kaconAh/zr-gui/blob/5d6c120dba52b3dd1d20010b188c6033467cc36e/qemu/nikon-wave5-codec.h#L566-L594)中每幅编码图像的 VCL 摘要。每个图像分片都按四字节大端长度与原始 NAL 负载的顺序计入。以 [ffprobe](https://ffmpeg.org/ffprobe.html)提供的视频帧包位置和长度只读核对关机后虚拟卡的原始 MOV。逐段比较完整的图像摘要序列、尺寸和数量，拒绝缺帧、错序、范围重叠及不支持的封装。段与文件名的对应不依赖文件排序，完全相同的两段不能唯一归属。AUD、参数集、附加信息和音频需单独核对。
5. 以主片的实际解码样本检验 512 级灰阶、黑位、18% 灰、白位和色卡误差，另核对注册位置、曝光、位深、范围、色域、标签、时间戳、机内回放和重启。码流图像相同只能确认传输。不得从 MOV 标签、显示变化或帧摘要推断 S-Log3 已通过。

[机内分享研究](https://github.com/tonyxiahua/ZR-XLAB/blob/ac3a56dc1e6e9fba1d2c9799758e2d30c8029e78/research/c200/docs/zr-airdrop-main.md)还缺实机传输测试。上游说明中的[温度、USB 与 Wi-Fi](https://github.com/kaconAh/zr-gui/blob/5d6c120dba52b3dd1d20010b188c6033467cc36e/docs/known-issues.md#L49-L52)均为模拟输入，无法验证相机发热、无线文件接收或 USB 安装。Open Gate、双基础 ISO 切换与锁定、同次曝光双增益和 Z8 拍摄功能依旧需要 ZR 原生采集与回放证据。

## 如何重建宿主程序

[第 5 版复建记录](zr-boot-registration.md)列出七份增量和逐层核对方法。如果把归档展开在其他仓库内部，先确认 Git 操作对应的顶层目录。曾观察到返回成功且补丁全部跳过的情况。

本次差异文件适用于 [zr-gui 的这个版本](https://github.com/kaconAh/zr-gui/tree/5d6c120dba52b3dd1d20010b188c6033467cc36e)，合并了前两份研究改动。旧补丁不能直接叠加。按[上游许可说明](https://github.com/kaconAh/zr-gui/blob/5d6c120dba52b3dd1d20010b188c6033467cc36e/NOTICE.md)保留出处与对应许可。增量修改采用 GPL-2.0-or-later。原厂程序、机身数据、日志、样片和构建产物均未收录在本次提交中。

在含有 `dev/c200` 的研究目录操作。选择路径较短且无空格的私有目录，按[上游 macOS 构建说明](https://github.com/kaconAh/zr-gui/blob/5d6c120dba52b3dd1d20010b188c6033467cc36e/README.md#L30-L39)安装依赖。下列命令只用于新的源码检出，本地已装好补丁的研究包跳过这一步。

```sh
ROOT="$PWD"
WORK=$(mktemp -d /private/tmp/zr-host.XXXXXXXX)
GUI="$WORK/zr-gui"
git clone https://github.com/kaconAh/zr-gui.git "$GUI"
git -C "$GUI" switch --detach 5d6c120dba52b3dd1d20010b188c6033467cc36e
PATCH="$ROOT/dev/c200/gui29/zr-gui-dec29.patch"
git -C "$GUI" apply --check --whitespace=error "$PATCH"
git -C "$GUI" apply --whitespace=error "$PATCH"
cp dev/c200/color/zr_log.cpp dev/c200/color/zr_log.h \
   dev/c200/color/zr_main10.inc dev/c200/color/nikon-xlab-main10.h "$GUI/qemu/"
```

[构建记录](../dev/c200/gui29/verification.json)列出源码包、编译选项、摘要和实测范围。准备官方 [QEMU 10.2.4](https://download.qemu.org/) 和 [FFmpeg 9.0.2](https://ffmpeg.org/releases/) 的 `.tar.xz` 文件。以下为在 macOS ARM64 上离线复建的入口。需要 `jq`。将 `QEMU_ARCHIVE` 和 `AV_ARCHIVE` 分别设为两个已下载源码包的绝对路径。

```sh
(
    set -eu
    RECEIPT="$ROOT/dev/c200/gui29/verification.json"
    printf '%s  %s\n' "$(jq -r .build.qemu.archive_sha256 "$RECEIPT")" "$QEMU_ARCHIVE" | shasum -a 256 -c -
    printf '%s  %s\n' "$(jq -r .build.ffmpeg.archive_sha256 "$RECEIPT")" "$AV_ARCHIVE" | shasum -a 256 -c -
    export ZERO_AR_DATE=1
    tar -xJf "$AV_ARCHIVE" -C "$WORK"
    cd "$WORK/ffmpeg-9.0.2"
    jq -r '.build.ffmpeg.options[]' "$RECEIPT" | xargs ./configure
    make -j4 install-libs install-headers DESTDIR="$WORK/stage"
    AV="$WORK/stage/opt/zr-av"
    mkdir "$AV/reloc"
    for pc in "$AV"/lib/pkgconfig/*.pc
    do
        sed 's@/opt/zr-av@${pcfiledir}/..@g' "$pc" > "$AV/reloc/$(basename "$pc")"
    done
    export PKG_CONFIG_PATH="$AV/reloc"
    pkg-config --modversion libavcodec libavutil
    cd "$GUI"
    python3.12 -B tools/build.py --offline --archive "$QEMU_ARCHIVE" --jobs 6 \
        --xlab-local-glib --xlab-build-only
)
```

该入口沿用[上游构建程序](https://github.com/kaconAh/zr-gui/blob/5d6c120dba52b3dd1d20010b188c6033467cc36e/tools/build.py#L140-L217)。`--xlab-build-only` 跳过原脚本最后的启动检查，`--xlab-local-glib` 在离线 macOS 构建中改用 GLib，归一化编译路径并固定离线代码生成顺序。模拟器并非全静态链接。只把所需的两个 FFmpeg 库静态链接到本机程序，未安装全局工具，也没有转码素材。

## 实际核验结果

| 核对项 | 本次结果 |
| --- | --- |
| 源码 | 从匿名检出重放 16 个文件的差异并加入 4 份色彩源码。247 个文件逐一相同，其中 137 个位于模型目录 |
| 离线构建 | 用编译器、原版 `prepare_source.py`、QEMU configure 与 Ninja 分别构建。两棵源代码树各完成 1,390 步，1,059 个目标文件一一相同。18 个 C++ 单元组成的库以及独立构建的两份 FFmpeg 静态库也分别相同 |
| 排查构建差异 | 最初有 96 条含构建根目录的路径。统一路径后仍有 8 个 ARM 翻译目标不同。定位至 [QEMU 指令解码生成器](https://github.com/qemu/qemu/blob/v10.2.4/scripts/decodetree.py#L105-L125)的字段遍历顺序。仅在离线 Ninja 进程使用固定的 [Python 构建种子](https://docs.python.org/3.12/using/cmdline.html#envvar-PYTHONHASHSEED)，随后重做两次独立构建 |
| 最终程序 | 两份 macOS ARM64 程序均为 16,946,512 字节，逐字节一致，SHA-256 为 `e9ebcf68737c0bdaa753b6b9e53e33050dceca6e9e3e04052fd72e8069c31a1d`。通过宿主临时签名的静态校验。这与尼康的签名或安装认证无关 |
| 动态依赖 | 原环境通过通用编解码库间接加载了要求 macOS 27.2 的 AV1 库。隔离后直接的 13 个、含间接共 19 个 Homebrew 动态库均含 ARM64，声明的最低系统版本均不高于宿主 27.0。实际动态加载待验 |
| 静态检查 | 9 个有改动的 Python 文件通过语法编译和所列 Ruff 规则。浏览器脚本通过 Node 语法检查，JSON 预设可解析。保留上游音频转换、未用声明及可选静态 iconv 告警，见构建记录 |
| 待实测 | 本轮没有执行改动后的构建入口、应用、客体或录像脚本。没有实测原生载入、菜单、语言保持、卡内主片、传感器、分享、真机安装或恢复。不能将本次编译结果作为任何一项实测通过的证据 |
