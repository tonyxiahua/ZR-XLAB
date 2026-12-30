# 6048×4032 主片怎样证明保留了上下视野

2026-12-29 UTC · [实测清单](../dev/c200/gate14/verification.json) · [模拟器增量](../dev/c200/gate14/grid14.patch) · [逐点插值](../dev/c200/gate14/zr_grid14.inc) · [标记读取](../dev/c200/gate14/nikon-xlab-gate-marks.h) · [16∶9 主片的线性采样](zr-area14.md)

**目前没有能在 ZR 上选择的 3∶2 录像档，未生成可刷写的固件。** 本次查明了模拟器中两处容易把图像尺寸看成有效视野的地方，并为已有的 H.265 10 位 S-Log3 实验增加了带空间标记的对照。两份原始测试图已逐区核对，宿主程序已编译。缺获授权的独立 MAIN 和配套机身输入，未运行尼康程序，也没有使用这两张图录制或编码。

## 哪些数字能用于比较

[四份公开 ZR 样片](zr-bayer-main10.md#实际照片能证明哪些尺寸)的 RAW 存储宽度比各自大图多 16 列，高度多 8 或 16 行。样片均标注 Ver.01.11。独立库对带边缘的读出要求显式传入有效区与相位，不从照片尺寸推导 C 2.00 的录像起点。

| 画面 | 来源和含义 |
| --- | --- |
| 6048×4032 | [原厂 FX 大照片](https://onlinemanual.nikonimglib.com/zr/zh-cn/18-01.html)的有效尺寸。本实验用作全高候选。该页的 16∶9 大照片是 6048×3400。 |
| 6048×3402 | [原厂 R3D NE 的 6K 视频](https://onlinemanual.nikonimglib.com/zr/zh-cn/19-02.html)。与上行同宽，少了 630 行。 |
| 5376×3024 | [原厂 H.265 视频](https://onlinemanual.nikonimglib.com/zr/zh-cn/19-02.html)列出的最大尺寸。原厂 [H.265 10 位 Log3G10](https://onlinemanual.nikonimglib.com/zr/zh-cn/80-04.html)保留作为独立基准。 |
| 6048×4032 的模拟器场景 | [上游 open-gate](https://github.com/kaconAh/zr-gui/blob/5d6c120dba52b3dd1d20010b188c6033467cc36e/zrui/scene_loader.py#L14-L31)选择输入场景栅格。录像仍取决于程序实际请求的模式。 |

[原厂视频区域说明](https://onlinemanual.nikonimglib.com/zr/zh-cn/19-11.html)给出的宽高比为 16∶9。[尼康公告](https://www.nikon.com/company/news/2026/0908_01/)将 Open Gate 和变形宽银幕反挤压显示列为 2027 年的开发目标，未确认 C 2.00 已具备可启用的完整链路。

## 两处容易误判的地方

1. **先取景，后选录像窗口。** [主输入](https://github.com/kaconAh/zr-gui/blob/5d6c120dba52b3dd1d20010b188c6033467cc36e/qemu/nikon-z9-video-raw.h#L338-L358)和[另一路场景输入](https://github.com/kaconAh/zr-gui/blob/5d6c120dba52b3dd1d20010b188c6033467cc36e/qemu/nikon-z9-lab.c#L20380-L20404)可先按读出比例选取区域。以 6048×4032 输入、6048×3402 请求为例，居中起点等于 315。为了保持 RGGB 相位，[偶数对齐后](https://github.com/kaconAh/zr-gui/blob/5d6c120dba52b3dd1d20010b188c6033467cc36e/qemu/nikon-raw-pixels.h#L95-L132)从第 314 行开始，底部少 316 行。坐标从零起算。之后[主片转换](https://github.com/kaconAh/zr-gui/blob/5d6c120dba52b3dd1d20010b188c6033467cc36e/qemu/nikon-expeed-main-output.h#L348-L370)还会取一次窗口。[这个模型](https://github.com/kaconAh/zr-gui/blob/5d6c120dba52b3dd1d20010b188c6033467cc36e/qemu/nikon-raw-pixels.h#L141-L210)会将部分接近全幅的请求按全幅处理。它给出的矩形不能用于推断物理读出起点。
2. **四个位置可能只有一个颜色值。** [上游十位坐标表](https://github.com/kaconAh/zr-gui/blob/5d6c120dba52b3dd1d20010b188c6033467cc36e/qemu/nikon-raw-pixels.h#L421-L451)以 2×2 为单位定位。[旧实验转换](../dev/c200/color/zr_main10.inc)把一个红、两个绿、一个蓝组合成一组 RGB。在同尺寸、无裁切的 6048×4032 映射中，24,385,536 个输出位置仅访问 6,096,384 个不同的单元起点。每组 RGB 在相邻四个位置重复。这是模型采样行为，不能换算为相机光学分辨率。

### 新路径在什么情况下生效

已有的 S-Log3 实验需先选中唯一匹配的 H.265 10 位主片。只有当可见输出恰好为 6048×4032，场景、进入转换的平面和实际选区都同尺寸且无偏移时，才选择逐点插值。全高候选缺行、带侧边、来源未知或窗口不符时拒绝本次转换。检查先于缓存复用。其余有效尺寸沿用旧单元算法，原来的灰阶测量仍用同一份 2048×1152 输入。未改动尼康菜单、传感器时序、预览或原生 Log3G10 的选择逻辑。

每个采样点保留实测颜色，缺失分量按 RGGB 位置取水平、垂直、十字或对角邻居。在场景边界镜像相邻点，工作线程之间使用原图相邻行。线性平均值直接转为 Q20，再进入已有的 S-Gamut3.Cine、S-Log3 和 4∶2∶0 色度处理。输入限定为声明的线性 sRGB、黑位 0、白位 16383。每组只需 4×4 邻域，没有额外的整帧 RGB 缓冲。此处不适用未经校准的传感器数据或另一套线性 RWG 接口。

| 编译期对照 | 结果 |
| --- | --- |
| 中央 2×2 灰阶斜坡的线性输入 | 64、72、88、96 |
| 旧单元算法 | 四个输出位置只有一种 Y 值 |
| 逐点插值 | Y 依次为 121、125、131、135，Cb 和 Cr 都为 512 |
| 独立逐点计算 | 宽高各取 2 至 12 的偶数，36 种矩形的 1,764 个位置，共 5,292 个线性分量一致 |
| 原灰阶与色块 | 保留 96 至 607 的 512 个灰阶，六个彩色块与预期一致 |

[独立核对](../dev/c200/gate14/grid14_contract.inc)使用相同颜色中曼哈顿距离最短的邻点逐个计算。它能发现通道、索引与边界错误。插值增加空间取样位置，无法复原上一步已经裁掉或合并的内容。

## 用 A、B 两张图排除补边与重复帧

[测试图源码](../dev/c200/gate14/gate14.S)只生成合成数据。每张有 32 字节文件头和 48,771,072 字节样本。A、B 的中间 3456 行完全一致，变化只在最上和最下各 288 行。版面包括 84 个标记，分上方 21 个、中间 42 个和下方 21 个。每个标记 96×96，分成 4×4 个方块。前两格给出暗、亮参照，其余十四格记录列、行和方向。B 的上下标记翻转后十四格。两份图的 2,688 个方块中心均已从生成文件回读，逐点符合预期。

| FFmpeg 9.0.2 直接读取原始字，未做颜色转换 | 每幅字节数 | A 与 B |
| --- | ---: | --- |
| 整幅有效数据 | 48,771,072 | 不同 |
| 上、下各 288 行 | 每段 3,483,648 | 两段分别不同 |
| 中间 3456 行 | 41,803,776 | 逐字节相同 |
| 从 314、315、316 行分别开始取 3402 行 | 每段 41,150,592 | 三种起点各自的 A、B 相同 |

这组对照能区分上下内容是否传到主片。只保留中间 16∶9 区域的链路没有足够信息区分两张图。静态画面、黑边、复制边缘以及把 A 的上部接到 B 的下部也不能构成有效配对。

**原生菜单验收在前。** 先确认[独立 MAIN、原生版本页与 P0 全部语言](zr-language-review.md)。之后按[原来的十位测量流程](zr-main10-chart.md)做灰阶对照。该流程的 `--scene14` 只接受原灰阶图。两份新图专用于另一次有真实 3∶2 录像选择的主片实验。若没有这个选择，记录为未验证，不更改预设冒充程序请求。

### 主片有了之后怎样判读

| 日志项 | 能核对的内容 |
| --- | --- |
| `XLAB_GRID14` | 按同一段的序号、显示时间戳和 VCL 摘要核对场景尺寸、转换前平面、选区、可见输出、采样方式和缓存复用。`sites` 表示实际选择逐点路径，`cells` 表示单元路径。`reused=1` 只表示模型复用转换结果。 |
| `feed` | `secondary` 是模型另一路输入与当时场景代次匹配，启用时间序列时还检查帧号。`decoded` 只表示当前解码平面，早先取景过程仍未知。 |
| `XLAB_GATE14` | 在同一 x265 输入和重建图像分别测量 Y。每个标记采 16 个 5×5 窗口，每幅 1,344 个中位数。`source` 和 `recon` 的顺序均为图案、上 A、上 B、中间、下 A、下 B、对比不足或模糊、内容不符。图案为 `-` 或整条显示 `unavailable` 时不可判通过。 |
| `XLAB_MAIN10 RAM` | 同一主片的 VCL 摘要和原有可见分量校验。再将 `pixels` 与虚拟卡 MOV 每帧原始 10 位 Y、Cb、Cr 可见字节的解码摘要逐帧比对，排除编码器补行。 |

合成图的本地判读规则要求参考白与黑至少相差 128 个十位码值，并排除中间半段内的模糊格。这只是对这组强反差标记的选择。A 需要 `A,21,0,42,21,0,0,0`，B 需要 `B,0,21,42,0,21,0,0`。按预先记录的 A、B、A 顺序核对输入、重建和实际解码主片。相同边缘、未知衔接、过渡错位或重复返回旧标记都要单列。即使全部相符，也只说明合成场景指定位置在该次链路中可见。实机仍需固定镜头、机位与防抖状态，用全幅照片、16∶9 原片与移动标尺比较上下和左右视野、帧序、回放与持续时间。

[后续编码对照](zr-hevc-levels.md)中，裁切补边反例虽然同为 6048×4032，每帧的上下 42 个标记全部丢失。完整输入也曾在快速编码时误留上一帧的亮块。

## 编码与内存边界

[主片面布局](zr-menu-main10.md)对 6048×4032 至少需要 8064 字节的行距，Y 平面为 32,514,048 字节。用 8192 字节行距并分配 4096 行时，Y 恰好达到模型的 32 MiB 上限。两种排布均未证明真实程序会分配这样的空间。[上游 4096 限制](https://github.com/kaconAh/zr-gui/blob/5d6c120dba52b3dd1d20010b188c6033467cc36e/qemu/nikon-wave5-codec.h#L149-L159)属于该文件的 VideoToolbox 路径。[软件编码入口](https://github.com/kaconAh/zr-gui/blob/5d6c120dba52b3dd1d20010b188c6033467cc36e/qemu/nikon-wave5-codec.h#L223-L277)有单独的尺寸和级别条件。本实验的 S-Log3 使用软件路径。

单看亮度采样数，6048×4032 25p 每秒 609,638,400 个，60p 为 1,463,132,160 个。根据 [x265 4.3 级别表](https://github.com/Multicorewareinc/x265/blob/4.3/source/encoder/level.cpp#L54-L56)，前者在 6.0 对应的采样量内，后者超过 6.0，在 6.1 以内。码率、编码缓冲、传感器读出和持续写入仍须单独验证。这些算式没有给出相机或模拟器实测帧率。

## 复核方法

从含 `dev/c200` 的目录用 Clang 进行静态检查，不运行新程序。两套编译器各自拒绝了 32 份单点错误副本。[标记检查](../dev/c200/gate14/marks_contract.inc)还逐一翻转两张图的全部 2,688 个标记位，检出所有单格翻转。两套汇编器生成的原始图逐字节一致。`GRID14_READ_SOURCE` 只在另备两张图的中心值表时启用，本轮已额外检查。

```sh
for file in grid14_contract.inc marks_contract.inc
do
  clang++ --target=aarch64-none-elf -ffreestanding -std=c++17 -nostdinc++ \
    -fno-rtti -fno-exceptions -fconstexpr-steps=6000000 -Idev/c200/chart10 \
    -x c++ -fsyntax-only "dev/c200/gate14/$file"
done
```

本地复核数据可用下列命令生成。使用新的空目录作为输出位置，不将图像放入仓库或相机存储卡。两张图的文件名和摘要见[核对表](../dev/c200/gate14/verification.json)。

```sh
out=$(mktemp -d)
for n in 0 1
do
  name=A
  if [ "$n" = 1 ]
  then
    name=B
  fi
  clang --target=aarch64-none-elf -DGRID14_ALTERNATE="$n" \
    -c dev/c200/gate14/gate14.S -o "$out/gate-$name.o"
  llvm-objcopy -O binary -j .rodata "$out/gate-$name.o" "$out/gate-$name.nz9raw"
  chmod 600 "$out/gate-$name.nz9raw"
  shasum -a 256 "$out/gate-$name.nz9raw"
done
```

重建宿主时，先按[灰阶测量版](zr-main10-chart.md#从源码复核)完成两次增量和配套文件复制。继续编译前加入下列主机改动。本地已构建目录无需重复应用。

```sh
GATE="$ROOT/dev/c200/gate14"
git -C "$GUI" apply --check --whitespace=error-all "$GATE/grid14.patch"
git -C "$GUI" apply --whitespace=error-all "$GATE/grid14.patch"
cp "$GATE/nikon-xlab-grid14.h" "$GATE/nikon-xlab-gate-marks.h" \
   "$GATE/zr_grid14.inc" "$GUI/qemu/"
```

两次增量构建各自编译本次变动的板级模型和色彩目标，链接共用已复核的其他 QEMU 目标。两次最终 macOS ARM64 宿主各 16,963,360 字节，逐字节一致。板级代码保留一条既有的未用函数告警。命令行版本不带 Finder 图标资源，通过本机严格校验。没有获得尼康开发、签名、升级或恢复能力，也未运行复核页或模拟器。
