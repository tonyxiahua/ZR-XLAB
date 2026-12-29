# ZR C 2.00 的 H.265 10 位主片实验

2026-12-29 UTC

**当前不能刷写真机。** 这次编出了带 S-Log3 / S-Gamut3.Cine 录制路径的 macOS ARM64 模拟器。还缺能加载的原厂 MAIN 和对应机身资料。尼康原生菜单、编码帧、卡内 MOV、机内回放和真机安装都没有通过实测。已安装 C 2.00 的相机不需要为了本实验重装原厂更新。

| 目标 | 已经核实 | 还缺的证据 |
| --- | --- | --- |
| 启动原厂固件 | 对照了上游实际传入的主程序路径、文件长度、SHA-256 和 10 项资源清单 | 同一冷启动会话中原生菜单能进入、返回，版本两次为 C 2.00 |
| H.265 10 位 | 新增独立的菜单操作预设和模式回读检查。保留原有 8 位预设 | 原生 LCD 的格式选择与回读相符 |
| S-Log3 主片 | 转换器、帧传输校验和 x265 接口已链接。编译期覆盖连续 512 级亮度 | 真实编码、虚拟卡写入、解码测量、回放 |
| 真机移植 | [Z8 作者的说明](https://github.com/XinmiaoZhao/NikonFirmwarePatch/blob/v0.5.2/docs/log-colour-report.md)提供了线性标定与卡内测量的参照 | ZR 实际 ISP 输入和曝光、机身标定、可安装构建、恢复及实机验收 |

## 还缺的启动输入

本次基线为 [kaconAh/zr-gui 56e7c5a](https://github.com/kaconAh/zr-gui/tree/56e7c5a0b096b564a0b7d879b56b4cd3edfa1dda)。[上游输入说明](https://github.com/kaconAh/zr-gui/blob/56e7c5a0b096b564a0b7d879b56b4cd3edfa1dda/docs/firmware-files.md#L3-L26)要求先持有获授权的独立主程序与同机身的 256 MiB 资料。已有配套准备目录时，保留它的原始路径和来源凭据。

| 文件 | 字节数 | SHA-256 |
| --- | ---: | --- |
| 本地两份 `ZR__0200.bin` | 118,069,856 | `3a0fc6a5d1de5db10075e12e9754a83717fb63457897d5c6d1f9a74db4612c50` |
| 上游所需 `eg2210_0200i0.b` 或 `main-c200.bin` | 89,067,221 | `3816aedfb282d43a789621a7ace741ef3c2696ea318c35a29f2fdac214682978` |

[准备工具](https://github.com/kaconAh/zr-gui/blob/56e7c5a0b096b564a0b7d879b56b4cd3edfa1dda/tools/prepare_firmware.py#L129-L168)先验证已有 MAIN，再生成启动配置。`launch.json` 中的 `-kernel` 直接指向该文件。[服务启动阶段](https://github.com/kaconAh/zr-gui/blob/56e7c5a0b096b564a0b7d879b56b4cd3edfa1dda/zrui/server.py#L651-L666)还可以通过 `ZRUI_FIRMWARE` 替换路径。新增的实验检查在替换后、创建虚拟卡前执行。核对支持的原版 SHA-256、实验版模拟器标识和该版 10 个资源的名称与非空状态。资源归属仍须单独核实。

本地下载目录和本项目未匹配 MAIN 或 256 MiB 机身文件。另查 35 份相关 ZIP 的目录和已连接云盘的文件名，也未找到所需输入。查过的[尼康下载](https://downloadcenter.nikonimglib.com/zh-cn/download/fw/611.html)、[开源组件](https://imaging.nikon.com/imaging/oss/en/download/ZR_v2.00.html)和 [SDK](https://sdk.nikonimaging.com/apply/)没有提供可核实的独立启动套件。上述结论限于已核对范围。更新包改名无效。

## 主片数据如何流动

1. [尼康原厂格式表](https://onlinemanual.nikonimglib.com/zr/zh-cn-prc/19-01.html)把 H.265 10 位 MOV 列在第五项，8 位列在第六项。上游 [h265 预设](https://github.com/kaconAh/zr-gui/blob/56e7c5a0b096b564a0b7d879b56b4cd3edfa1dda/zrui/presets.json#L112-L132)选 8 位。新预设 `h265-main10` 通过原生菜单选从零计数的第 4 项，关闭菜单后由 [expect_codec](https://github.com/kaconAh/zr-gui/blob/56e7c5a0b096b564a0b7d879b56b4cd3edfa1dda/zrui/ai_control.py#L1423-L1428)核对值 3。位置来自手册和源码推断，仍需 LCD 实测。预设不会选择色调或按下 REC。
2. [模拟主片生产端](https://github.com/kaconAh/zr-gui/blob/56e7c5a0b096b564a0b7d879b56b4cd3edfa1dda/qemu/nikon-expeed-main-output.h#L349-L399)只在显式启用、本机型、主片 packed10、唯一匹配尺寸的 HEVC 10 位编码实例下使用实验转换。其余情况走上游代码。缓存和提交的帧各自携带模式标记。显示、HDMI、RAW 和 AVC 没有新增色彩处理。
3. [场景适配器](../dev/c200/color/zr_main10.inc)从 RGGB14 取样。输入范围为 0 至 16383，操作者明确声明线性 Rec.709 原色。两路绿色在线性域取平均。使用 OpenColorIO Studio 5.0.0 的线性 Rec.709 至 ACES2065-1 再至 S-Gamut3.Cine 矩阵，复用[定点曲线和色度下采样](../dev/c200/color/zr_log.cpp)。避开[上游 sRGB 显示曲线与 BT.601 转换](https://github.com/kaconAh/zr-gui/blob/56e7c5a0b096b564a0b7d879b56b4cd3edfa1dda/qemu/nikon-raw-pixels.h#L384-L451)。没有把模拟场景当作相机标定后的 RWG，也没有改变原有 RWG 接口。
4. [Wave5 读取路径](https://github.com/kaconAh/zr-gui/blob/56e7c5a0b096b564a0b7d879b56b4cd3edfa1dda/qemu/nikon-z9-wave5.h#L465-L533)继续读取主片缓冲。输入必须是已登记且模式一致的帧。把真正交给编码器的 I420 重新排列为可见区域的 Y 和交错 CbCr，与打包前的 CRC32 对照，排除行末填充和不可见底边。未匹配或检查失败时拒绝本帧。CRC 用于检测传输差异。
5. 实验使用软件 x265，在产生头部前[回读编码器实际参数](https://x265.readthedocs.io/en/master/api.html)。要求 10 位 I420、全范围、中心色度位置。按 [H.273](https://www.itu.int/rec/T-REC-H.273/en)指定原色与传递函数为 2（未指定）、矩阵为 1（BT.709）。这避免误报 BT.709 传递函数。MOV 里的颜色标签由客体封装器控制，需要再核对。
6. 只有编码成功、来源与输出时间戳吻合且码流完整写回模拟器 RAM 后，才输出 `XLAB_MAIN10 RAM`，含帧编号、PTS、可见尺寸、校验值、Y 低两位的四个计数、字节数与 NAL 类型。必须另外取卡内 MOV。低两位出现变化也不能单独证明有效精度。

[上游已知问题](https://github.com/kaconAh/zr-gui/blob/56e7c5a0b096b564a0b7d879b56b4cd3edfa1dda/docs/known-issues.md#L15-L27)包括实际画面可能只有 8 位精度、丢帧和高负载下中断。模拟器用功能模型替代 ISP 和编码硬件。即使后续模拟卡上测到 S-Log3，也仍需 ZR 的机内处理接口和独立实拍验证。原厂 [C 2.00 的新增色调为 Log3G10](https://onlinemanual.nikonimglib.com/zr/zh-cn-prc/80-04.html)。本实验不增加尼康菜单里的 S-Log3 项。

## 复现构建

[增量补丁](../dev/c200/record/zr-gui-main10.patch)以指定上游提交为基线，涉及 QEMU 模型、构建清单和 zrui。上游 [NOTICE](https://github.com/kaconAh/zr-gui/blob/56e7c5a0b096b564a0b7d879b56b4cd3edfa1dda/NOTICE.md)列明来源和许可，针对上游的变更沿用 GPL-2.0-or-later。保留上游许可。使用 Python 3.12、Ninja、Meson、pkg-config、GLib、Pixman、DTC、JPEG、x264、x265 及 FFmpeg 的开发文件。

从含 `dev/c200` 的目录开始，`GUI` 指向新检出的工作目录。保留本来使用的 zr-gui 工作树。

```sh
ROOT="$PWD"
GUI="$(mktemp -d)/zr-gui"
git clone https://github.com/kaconAh/zr-gui.git "$GUI"
git -C "$GUI" switch --detach 56e7c5a0b096b564a0b7d879b56b4cd3edfa1dda
git -C "$GUI" apply --check "$ROOT/dev/c200/record/zr-gui-main10.patch"
git -C "$GUI" apply "$ROOT/dev/c200/record/zr-gui-main10.patch"
cp dev/c200/color/zr_log.cpp dev/c200/color/zr_log.h \
   dev/c200/color/zr_main10.inc dev/c200/color/nikon-xlab-main10.h "$GUI/qemu/"
python3.12 "$GUI/tools/build.py" --jobs 6
```

最后一行是上游常规构建入口，结束时会调用模拟器的 `--version`。本次使用校验过的 QEMU 10.2.4 源码包离线构建上游基线。实验版由编译器、归档工具、原版 `prepare_source.py` 与 Ninja 完成链接，未执行改版程序。第二次在全新检出上重放补丁，重建 18 个 C++ 对象和板级 C 文件，复用同一 QEMU 构建树，两次 Mach-O 逐字节相同。新版 Python 构建入口与启动检查只作语法检查。

[构建记录](../dev/c200/record/build-evidence.json)含版本与摘要。上游身份工具核对 131 份源码清单，本机副本通过 macOS 临时签名检查。这只检查宿主程序。15 个直接依赖的本地库均含 ARM64 架构。上游和修改版的链接器均报告 GnuTLS 标注最低系统 27.2，本机为 27.0。81 个直接导入的符号均可找到，运行兼容性仍待验证。

## 14 位场景与编译期检查

[上游的普通图片入口](https://github.com/kaconAh/zr-gui/blob/56e7c5a0b096b564a0b7d879b56b4cd3edfa1dda/zrui/scene_loader.py#L37-L99)从 RGB24 展开。为避免最初的 8 位取整，使用[直接读取 NZ9RAW1 的分支](https://github.com/kaconAh/zr-gui/blob/56e7c5a0b096b564a0b7d879b56b4cd3edfa1dda/zrui/scene_loader.py#L242-L255)。[场景源文件](../dev/c200/record/scene14.S)只声明数据，代码段长度为零。用带 `llvm-objcopy` 的 LLVM 工具链构建，以下命令不运行客体或改版模拟器。

```sh
CHART_DIR="$(mktemp -d)"
clang --target=aarch64-none-elf -c dev/c200/record/scene14.S -o "$CHART_DIR/scene14.o"
llvm-objcopy -O binary --only-section=.rodata "$CHART_DIR/scene14.o" "$CHART_DIR/scene14.nz9raw"
shasum -a 256 "$CHART_DIR/scene14.nz9raw"
clang++ -std=c++17 --target=aarch64-none-elf -ffreestanding -mgeneral-regs-only \
  -DZR_XLAB_MAIN10=1 -include dev/c200/color/zr_log.cpp -x c++ \
  -fsyntax-only dev/c200/record/scene14-check.inc
```

| 输入区域 | 编码前的参考值 |
| --- | --- |
| 顶部 32 列 × 16 行，每块 64 × 48 | 从左到右再向下，Y 连续 96 到 607，Cb 和 Cr 均 512 |
| 中间 8 块，每块 256 × 192 | 黑、趾点附近、9%、18%、36%、72%、90%、白。Y 依次 95、171、347、420、496、573、598、610 |
| 底部 8 块，每块 256 × 192 | 红、绿、蓝、青、品红、黄、黑、白。各块 Y/Cb/Cr 参考值见构建记录 |

[512 级输入表](../dev/c200/record/scene14-levels.inc)按 [Sony 公开曲线](https://download.pro.sony/FNGP/protein/1237494271390/1237494271406.pdf)反算并量化至 14 位。生成场景为 2048 × 1152，4,718,624 字节。逐样本复核 2,359,296 个位置，无布局差异。[编译期检查](../dev/c200/record/scene14-check.inc)在 Apple Clang 21 和 LLVM 23 上通过。只核对转换前后的数学关系。仿真曝光、缩放、裁切、有损编码均可能改变数值。该场景没有超白动态范围，不能代替传感器标定。

## 获得授权输入后的验收顺序

1. 使用同一台 C 2.00 相机的合法输入，按上游说明准备完整运行目录。原件和运行日志仅保存在本地。禁用快照，设置独立运行目录并保留原厂语言缓存。第一次冷启动不选预设，不启用色彩实验。确认 LCD 响应菜单、返回和再次进入，同一会话两次读到 C 2.00。随后独立检查 P0 原厂语言列表、字体、切换与重启保持。
2. 在基线会话用 `H.265 10-bit (check)` 预设，核对 LCD，固定曝光、白平衡、帧率、图幅和原厂色调。关闭显示辅助，录制对照片并查看回放。两次均用同一份场景和原版 MAIN。不要用默认 `h265` 代替。
3. 在第二次冷启动设置 `ZR_XLAB_MAIN10=slog3-linear-srgb14`、`ZRUI_SNAPSHOT=0` 和 `ZRUI_SCENE` 指向 `scene14.nz9raw`。选同样格式并核对后再录。环境变量只让模拟器对声明为线性 sRGB 的场景进行实验转换。检查每个成功结果的低位计数之和等于可见像素数，核对帧序与丢帧。
4. 对照卡内原始 MOV 的 HEVC Main 10、像素格式、VUI、容器标签、实际帧数与 PTS。按画面中实际块中心取值，核对曝光、色差、灰阶连续性、回放和重启保持。只读检查可以使用 `ffprobe -v error -select_streams v:0 -count_frames -show_streams -of json "$MOV"`。格式信息不足以确认 S-Log3。
5. 真机需要单独验证 ZR 的输入标定、处理时序、功耗、温升、可安装包和恢复能力。没有经过这些步骤的 ZR 更新文件。这里的补丁只适用于上游模拟器源码。
