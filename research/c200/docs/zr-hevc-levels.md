# ZR C 2.00 的 HEVC 主片与 3∶2 取景核对

2026-12-30 UTC · [分组与数值](../dev/c200/hevc/verification.json) · [模拟器改动](../dev/c200/hevc/hevc.patch) · [原生启动进度](zr-language-review.md#12-月-30-日核对的-c-200-支持范围)

**不能刷写。** 本轮使用已有的合成图、x265 4.3+1 和 FFmpeg 9.0.2。没有启动客体或连接相机。现有原厂更新包不具备模拟器所需的独立 MAIN 和机身输入。本轮未验证 ZR 菜单、实机读出、S-Log3 主片、Log3G10 共存或升级恢复。

## 会影响主片判断的三个结果

1. 全高 6048×4032 的帧率提高到 120000/1001 时，每秒约有 29.23 亿亮度样本。原模型在这档会请求 6.1，x265 拒绝。6.2 可以编码这组中性样本。这个量级不代表相机传感器、处理器或存储能达到该速度。
2. 尺寸相同的画面可能丢失上下内容。只保留中间 3402 行再补边，导出的主片仍显示 6048×4032，但上下 42 个标记每帧都丢失。即使输入完整，快速编码也曾误留上一帧的局部亮块。
3. 像素和编码内容相同的主片，时间轴也可能不同。额外的五组分数帧率对照中，三组常规封装的末帧少一个时钟刻度。原始 MOV 保留这个差异。合成的时间轴对照单独统计。

## 编码等级按实际样本数计算

[等级计算](../dev/c200/hevc/nikon-xlab-hevc.h)对照 [x265 的表和限制条件](https://github.com/Multicorewareinc/x265/blob/4.3/source/encoder/level.cpp#L45-L59)和 [FFmpeg 的等级表](https://github.com/FFmpeg/FFmpeg/blob/n9.0.2/libavcodec/h265_profile_level.c#L22-L40)。先考虑编码器补齐的行列，再用 64 位整数比较面积、边长和帧率分数。显式高层级设置保留原有的较高等级，只在实验路径需要时提高下限。自动等级交给编码器选择，并核对主片。该计算没有检验码率、缓冲、参考帧、切片或设备吞吐。

| 可见画幅 | 请求帧率 | 这台 Mac 上的 x265 结果 |
| --- | --- | --- |
| 1920×1080 | 60000/1001、120000/1001 | 编码为 1920×1088，分别接受 4.1、5.0 |
| 4096×2160 | 60000/1001 | 接受 5.2 |
| 5376×3024 | 60000/1001 | 6.0 和 6.1 都接受，保留较高的已有设置 |
| 6048×4032 | 24000/1001、25、30000/1001 | 接受 6.0，24 档的 5.2 尺寸不足 |
| 同上 | 43、44 | 前者接受 6.0，后者超过 6.0 的每秒样本上限 |
| 同上 | 50、60000/1001 | 接受 6.1，后者在 6.0 被拒绝，自动选择为 6.1 Main tier |
| 同上 | 120000/1001、240 | 前者需要至少 6.2，后者超过 6.2 |

表内是 19 次普通对照的汇总。13 次输出 Main 10，一次单帧对照由 x265 选择 Main 10 Intra，配置中的 profile_idc 为 4，按本项目要求排除。5 次因尺寸或帧率被拒绝。Main 10 是编码格式，High tier 是层级，6.2 是等级。三者均不能说明相机使用哪条色彩曲线。

### 分数边界

额外六次试验以相同的 6048×4032 画幅分别贴近 6.0、6.1 和 6.2 的样本率上限。三个精确帧率依次为 174080/3969、348160/3969、696320/3969。再选取只高出 6144/19381、6144/7706、6144/3853 个亮度样本每秒的三组分数。这些是专门的数值测试。

[x265 4.3 在判断前取整数](https://github.com/Multicorewareinc/x265/blob/4.3/source/encoder/level.cpp#L396-L415)，接受了前两项略高的输入，第三项被拒绝。[编译期断言](../dev/c200/hevc/hevc_contract.inc)要求前两项分别上调到 6.1、6.2，最后一项返回超范围。对应的五份合成码流经普通封装后，三份存在上述一刻度差异。为区分时钟与图像问题，另按已知合成间隔做了五个时间轴对照，VCL 和解码摘要相同。将来只接受未修改的原始主片作为卡内证据。

## 测量哪些像素

沿用 [A、B 图案](zr-gate14.md#用-ab-两张图排除补边与重复帧)。中心相同，上下边缘的十四位编码互补。先用中性高对比输入 Y 为 12、184、922 做压力试验，再将三个平坦区域的中心码值设为 171、420、598，Cb 和 Cr 均为 512。后者只使用[参考灰阶](zr-bayer-main10.md)的三个值，未运行拜耳处理或相机色彩模块。

每幅画面取 21 个上方标记、42 个中心标记、21 个下方标记。每个标记读 16 个 5×5 窗口的中位数。所有统计都以预定顺序对比，错误、缺失、模糊均计失败。

| 对照 | 默认 | 关闭 early skip | 关闭递归跳过 | 同时关闭 |
| --- | ---: | ---: | ---: | ---: |
| 高反差 ABA，252 个标记的错误数 | 1 | 0 | 0 | 0 |
| 高反差 AABBABABBBAA，1,008 个标记的错误数 | 25 | 0 | 0 | 0 |
| 灰阶 AABBABABBBAA，1,008 个标记的错误数 | 0 | 0 | 0 | 0 |
| 同一灰阶，QP 分别固定在 20、32、40，各 1,008 个标记的错误数 | 0 | 0 | 0 | 0 |

三帧默认组最后一帧，坐标 (5988, 60) 应从 922 回到 12。重建值和解码值都保留了 922，读到 4286，预期为 4158。将 CRF 从 18 改到 12 仍复现。关闭 early skip 后，以上六组 63 帧共 5,292 个标记无误。只对明确选用实验路径的 6048×4032 样例改这一项，其他模式保持原有设置。观察到的本机编码速度为 1.17–1.73 帧每秒，属于离线复核。

37 组标记样例共 309 帧，其中 303 帧附带编码器的逐图校验，FFmpeg 对 Y、Cb、Cr 三个平面均报告相符。加上两轮等级对照，56 组成功输出的 346 帧在封装前后逐一匹配。每组核对首套 VPS、SPS、PPS，逐帧核对 VCL 和 10 位可见平面。用 `-c:v copy` 封装合成流时没有二次编码。反例也能保真封装，不能把传输一致当作内容正确。

### 避免大画幅读数错误

单色 Y=420 对照在 6048×3944 时，FFmpeg 9.0.2 的 `signalstats.YHIGH` 为 420。在 6048×3946 和 6048×4032 时读出 0。这三组的最小值、平均值和最大值始终为 420。[像素数使用 int](https://github.com/FFmpeg/FFmpeg/blob/n9.0.2/libavfilter/vf_signalstats.c#L44)，[计算高分位先乘 90](https://github.com/FFmpeg/FFmpeg/blob/n9.0.2/libavfilter/vf_signalstats.c#L707)。超过 23,860,929 像素时存在 32 位有符号整数溢出风险。新增的主片复核直接统计十位亮度的 1,024 档直方图，按整数累计频次求分位数。

## 复核入口

在空的本地工作副本中，先按 [Grid14](zr-gate14.md#复核方法) 的顺序叠加 GUI29、Main10 和 Grid14，再加[菜单启动配置](zr-menu-boot.md#如何复建与判读)。`ROOT` 指向含 `dev/c200` 的研究目录，`GUI` 指向基于 [5d6c120](https://github.com/kaconAh/zr-gui/tree/5d6c120dba52b3dd1d20010b188c6033467cc36e) 的本地源码。只需应用一次。

```sh
HEVC="$ROOT/dev/c200/hevc"
git -C "$GUI" apply --check --whitespace=error-all "$HEVC/hevc.patch"
git -C "$GUI" apply --whitespace=error-all "$HEVC/hevc.patch"
cp "$HEVC/nikon-xlab-hevc.h" "$GUI/qemu/"
cp "$HEVC/hevc_headers.py" "$HEVC/gate_evidence.py" "$GUI/zrui/"
clang++ -std=c++17 -Wall -Wextra -Werror -Wshadow -Wconversion -pedantic-errors \
  -x c++ -fsyntax-only "$HEVC/hevc_contract.inc"
```

两套本机增量构建与干净源码复建均得到相同的宿主文件。源码清单共 255 个文件，其中 QEMU 目录 142 个。菜单和 HEVC 两份补丁可交换顺序。每份反向还原时核对原始文件，重复应用均被拒绝。macOS 本机签名只涉及模拟器。菜单复核页支持原有三种宿主和本次构建的摘要。

下面的独立对照只使用本地生成的两帧中性灰。每次切换等级或帧率使用新的空目录。使用单帧会改变配置，不能代替双帧样例。

```sh
ffmpeg -nostdin -v error -f lavfi -i \
  'color=c=gray:s=6048x4032:r=120000/1001,format=yuv420p10le,lutyuv=y=420:u=512:v=512' \
  -frames:v 2 -pix_fmt yuv420p10le -threads:v 1 -c:v rawvideo -f rawvideo - |
x265 --input - --input-res 6048x4032 --fps 120000/1001 --frames 2 \
  --input-depth 10 --input-csp i420 --output-depth 10 --profile main10 \
  --preset ultrafast --tune zerolatency --keyint 24 --min-keyint 1 \
  --no-scenecut --no-open-gop --pools 2 --frame-threads 1 --psy-rd 0 \
  --bframes 0 --rc-lookahead 0 --crf 18 --range full --chromaloc 1 \
  --colorprim unknown --transfer unknown --colormatrix bt709 \
  --aud --no-info --high-tier --level-idc 6.2 -o neutral.hevc
ffprobe -v error -count_frames -select_streams v:0 -show_entries \
  stream=profile,level,pix_fmt,width,height,coded_width,coded_height,nb_read_frames neutral.hevc
```

### 将来有原生菜单和原始主片之后

- [常规主片](zr-main10-chart.md)继续读取关机后虚拟卡副本。新检查将同一段的编码器设置、VPS/SPS/PPS、VCL、可见尺寸、编码尺寸、帧率及时间戳和 MOV 的 [hvcC、重复参数集与全部包](../dev/c200/hevc/hevc_headers.py)配对。只要时间间隙、重复参数集、时钟或帧序列对不上，就保留错误。
- [全高图案核对](../dev/c200/hevc/gate_evidence.py)要求一个关闭后的原始本地 MOV、同次完整宿主日志和事先确定的逐帧顺序。只接受 A、B、A 三段连续保持，合计 3 至 256 帧。须有完整场景、同尺寸的同源次级平面、无裁切选区、逐点处理、编码前后标记和原始解码摘要。首帧和切换帧不能复用转换缓存。独立读取每帧 1,344 个窗口，并用完整中间帧复核。现有 16∶9 入口不会因此产生全高菜单项。
- 以上两项只做了代码复核和静态检查，尚未用原生会话执行。未把独立命令生成的 MOV、菜单文字或成功编译当作相机证据。实际录制仍要单独验证灰阶和色域、保留的 Log3G10、真实取景范围、连续帧率、回放、温度和供电。
