# ZR C 2.00 的 H.265 主片如何验证 10 位

2026-12-29 UTC · [只读采样](../dev/c200/chart10/nikon-xlab-chart10.h) · [模拟器差异](../dev/c200/chart10/chart10.patch) · [逐帧核对](../dev/c200/chart10/chart10_evidence.py) · [核验清单](../dev/c200/chart10/verification.json) · [16∶9 主片的线性采样](zr-area14.md)

**还没有 ZR 机内直录的 S-Log3 主片，也没有可刷写的固件。** 宿主程序已编译。缺获授权的独立 MAIN 和配套机身资料，尚未启动尼康程序或在模拟器里实际录制。先验证[冷启动原生菜单和原厂语言](zr-language-review.md)，再进入以下实验。

[全高采样版](zr-gate14.md)继续使用这里的灰阶基准。另设两张全高场景核对上下视野，不能混用两种输入或将 16∶9 的测量结果当作 3∶2 录像证据。

[尼康的自定义优化校准](https://onlinemanual.nikonimglib.com/zr/zh-cn/18-07.html)可导入相机并在[视频菜单](https://onlinemanual.nikonimglib.com/zr/zh-cn/09-04-10.html)选择。但[原厂 SDR 使用 BT.709 色域](https://onlinemanual.nikonimglib.com/zr/en/19-01.html)，[HLG 另有控制](https://onlinemanual.nikonimglib.com/zr/zh-cn/19-05.html)，在 [C 2.00 的 H.265 Log3G10 模式](https://onlinemanual.nikonimglib.com/zr/zh-cn/80-04.html)下优化校准不可用。现有说明没有给出通过导入曲线实现 S-Log3 与 S-Gamut3.Cine 主片的途径。[双增益中性灰块核对](zr-dual-gain.md)也只检查编码之前的量化。

## 低两位有变化，仍可能只剩 128 级

[上游说明](https://github.com/kaconAh/zr-gui/blob/5d6c120dba52b3dd1d20010b188c6033467cc36e/docs/known-issues.md#L25-L35)提醒 H.265 主片可能只有 8 位精度。[普通图片入口](https://github.com/kaconAh/zr-gui/blob/5d6c120dba52b3dd1d20010b188c6033467cc36e/zrui/scene_loader.py#L37-L99)以 RGB24 开始。即使之后写入 10 位字，早先合并的细节也无法凭扩展位数恢复。

[编译期对照](../dev/c200/chart10/chart10_contract.inc)使用同一套[灰阶输入](../dev/c200/record/scene14-levels.inc)和[线性场景转换](../dev/c200/color/zr_main10.inc)。完整路径目标为 96 到 607 的连续 Y 码值。对照组只对这条灰阶带先整除 4，再乘 1023/255 四舍五入。这样能直接检查一次降位会不会被误判成有效 10 位。

| 编译期样本 | 512 个中心的不同 Y 值 | 低两位非零 | 与目标一致 | 最大绝对偏差 |
| --- | ---: | ---: | ---: | ---: |
| 完整计算 | 512 | 384 | 512 | 0 |
| 中间降到 8 位再展开 | 128 | 436 | 128 | 3 |

降位后，低两位分别为 0、1、2、3 的样本数为 76、340、96、0。两种结果都能通过旧的非零低位检查。本次增加位置、阶数与逐点差值。**512 级是这张测试图的设计，不能直接当作相机动态范围或有效位数。**

## 每段拍摄分别保留哪些证据

1. **编码前。** 测量版仅在选定同一份合成图时启用指定校验。对照组沿用上游色彩路径。实验组从[原始线性 RGGB14](https://github.com/kaconAh/zr-gui/blob/5d6c120dba52b3dd1d20010b188c6033467cc36e/zrui/scene_loader.py#L242-L255)进入 S-Log3 和 S-Gamut3.Cine。分别在 x265 的实际输入上读 512 个 Y、8 个中性块及 8 个彩色块的 Y/Cb/Cr，共 560 个窗口。每个窗口取 5×5 中位数。额外记录窗口内是否全相等。实验组每帧都要匹配预期的有序中位数摘要。若不符，先核对曝光、裁切、缩放、对齐与像素路径。
2. **编码后。** [x265 4.3 的重建平面](https://github.com/Multicorewareinc/x265/blob/4.3/source/encoder/encoder.cpp#L2022-L2045)提供显示时间、位深、格式和各自行跨度。下一次编码调用前核对本帧时间戳、10 位与 I420，在相同窗口计算编码前后偏差。同时逐行计算整幅可见像素的 SHA-256。顺序为 Y、Cb、Cr，每个样本占两个小端字节，排除行末和 1080 画面之外的填充。单独记录编码图像分片（VCL）摘要。测量不保存重建图像或像素副本到日志。
3. **卡内主片。** 等模拟器关闭后只读虚拟卡上的 MOV。先按文件位置核对所有视频包的大小、重叠和越界，再按显示顺序恢复 VCL 摘要。使用 [FFmpeg 的 framehash](https://ffmpeg.org/ffmpeg-formats.html#framehash) 复核原始 10 位解码结果、可见长度与[时间基](https://ffmpeg.org/ffmpeg.html#Advanced-options)，关闭自动旋转和像素格式转换。没有重封装或转码输出。每帧都要同时匹配编码图像和重建像素。中间帧还要与单独读取的结果及 560 个重建中位数交叉核对。
4. **归属。** 按整段的帧序、尺寸、VCL 和可见像素摘要匹配，重复段保留全部候选。段内相邻重复、不同画面数和总帧数分别报告。当前 x265 使用零延迟模式，发现 B 帧或文件位置回退时仍报告不符合本次配置。不能把静态图编码后的差异解释为独立曝光次数。
5. **判读。** 在 `result.json` 的 `main10.grid10.by_take` 查看输入匹配数、编码前后最少和最多灰阶、平均绝对偏差和最大偏差。在 `decoded.by_clip` 核对候选段、重复画面、量程、矩阵和色度位置。在 `main10.masters` 核对黑、18% 灰、90% 白及彩色样本。全范围、BT.709 矩阵和居中色度只描述本实验的信号约定，不能据此认定为 S-Log3。压缩噪声也能增加码值数。保留原生 Log3G10，另录机身基准片才能判断实际色彩和回放。

[后续主片核对](zr-hevc-levels.md)在原有像素和 VCL 之外加入参数集、实际 HEVC 等级和时间轴。合成码流只用于核对判读方法。

## 本轮核对了什么

- LLVM Clang 23.1.8 与 Apple Clang 21 在编译期分别核对 1024×576、1920×1080、3840×2160、7680×4320 四组中心坐标。1024×576 样本使用三种行跨度和额外储存行。两个编译器产生的两组有序测量值均与独立列出的全部 560 项相同。每次只改变一处判断，两边各有 10 个副本因断言失败被拒绝。
- 只读现有 1080p25 合成 HEVC 素材。直接用 FFmpeg 9.0.2 整段解码，再对 25 帧各自单独读取。25 个摘要及时间戳都能对应，共 5 种不同画面。带 B 帧的素材按播放顺序出现 10 次包位置回退，按文件位置核对无重叠。它只验证读片方法，无法验证上述零延迟配置或任何 ZR 功能。
- 从旧的 1,059 个目标文件重验基线。使用相对链接输出名后重现了原始 GUI29 程序。用两套既有构建目录独立重编被修改的板级目标文件，两个链接过程共用第一套已核验的其余目标。两次增量构建的 macOS ARM64 程序完全相同，16,946,624 字节。宿主校验与相机固件签名无关。
- Python 三份文件通过语法和基本静态检查。两份测量模块通过类型检查。没有执行测量脚本、打开复核页、启动客体、写卡、接机或刷写。新增的逐帧摘要有额外开销，不能由此次静态检查得出实时帧率。

## 从源码复核

[GUI29 重建说明](zr-gui-dec29.md#如何重建宿主程序)中第一个命令块完成后，在继续编译前应用下面的增量。已准备好的测量版不需要再应用补丁。所有内容都针对模拟器宿主程序。

```sh
EXTRA="$ROOT/dev/c200/chart10"
git -C "$GUI" apply --check --whitespace=error-all "$EXTRA/chart10.patch"
git -C "$GUI" apply --whitespace=error-all "$EXTRA/chart10.patch"
cp "$EXTRA/nikon-xlab-chart10.h" "$GUI/qemu/"
cp "$EXTRA/chart10_evidence.py" "$GUI/zrui/"
```

也可从含 `dev/c200` 的研究根目录单独复核静态断言，无需相机资料。

```sh
clang++ --target=aarch64-none-elf -ffreestanding -std=c++17 -nostdinc++ \
    -fno-rtti -fno-exceptions -fconstexpr-steps=6000000 -x c++ -fsyntax-only \
    dev/c200/chart10/chart10_contract.inc
```

取得获授权输入并通过原生菜单与语言检查后，沿用[两次冷启动的测量流程](zr-gui-c200-inputs.md#当前交付和复验顺序)。测量版对照组和实验组都用同一版 x265，并以同一个场景摘要启用观测，只有实验组开启 S-Log3。保留关闭后的虚拟卡副本、日志、截图与原始 MOV 在私有目录。主机、场景或版本不符时保留失败信息，不得宣称已实录。
