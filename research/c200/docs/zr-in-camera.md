# ZR C 2.00 机内功能移植进度

2026-12-29 UTC · 参照 [Z8 v0.5.2 的四组功能](https://github.com/XinmiaoZhao/NikonFirmwarePatch/blob/v0.5.2/docs/feature-groups.md)

**没有可刷入 ZR 的改版固件。机内 S-Log3 主片录制尚未跑通。** 本次交付包含 ARM64 可编译源码和单独的监看 LUT 生成方法，均未在 ZR 上运行。已安装 C 2.00 的机身无需重新安装[原厂更新](https://downloadcenter.nikonimglib.com/zh-cn/download/fw/611.html)。不要将 Z8 更新件、目标文件或静态库用作 ZR 更新件。

## 已实现的部分

| Z8 功能 | ZR 侧已有源码 | 还缺什么 |
| --- | --- | --- |
| [Log 色彩](https://github.com/XinmiaoZhao/NikonFirmwarePatch/blob/v0.5.2/docs/log-colour-report.md) | [色域、曲线和 10 位色度块](../dev/c200/color/zr_log.cpp)。只选择 H.265 10 位主片路径，保留原厂模式。 | 机身校准、实际输入格式、ISP 和编码器对接、菜单保持、标签、回放、主片实测。 |
| [录像和 Open Gate](https://github.com/XinmiaoZhao/NikonFirmwarePatch/blob/v0.5.2/docs/opengate-nraw.md) | [画幅与取景矩形](../dev/c200/capture/zr_frame.cpp)。支持 1.25、1.30、1.33、1.50、1.60、1.80、2.00 倍的[反挤压](https://github.com/XinmiaoZhao/NikonFirmwarePatch/blob/v0.5.2/docs/anamorphic.md)取景计算。 | 实际显示、全高读出、编码、帧率与热稳定性。N-RAW 画质、ProRes 档位、H.265 码率未接入。 |
| [照片工具](https://github.com/XinmiaoZhao/NikonFirmwarePatch/blob/v0.5.2/docs/photo-crop.md) | [三种裁切和独立 RAW 区域](../dev/c200/capture/zr_frame.h)。居中保持偶数起点，可单独保留完整输入。 | 图像管线、NEF 写入和回放。SDR HEIF 与像素位移合成未实现。 |
| [RAW 预拍](https://github.com/XinmiaoZhao/NikonFirmwarePatch/blob/v0.5.2/docs/raw-precapture.md) | [预拍、后拍及写入回执](zr-burst-storage.md)。核对拍摄时限、帧顺序、卡槽、RAW 和 JPEG 文件头，最后一张已确认照片可交给回放选择。 | 真实缓冲、传感器、NEF 编码、双卡持续写入及回放分享。 |

这些模块按公开的功能行为独立实现。Z8 的校准参数和时序没有套用到 ZR。Z8 作者也[明确说明补丁没有改变机身可选语言](https://github.com/XinmiaoZhao/NikonFirmwarePatch/issues/51#issuecomment-7067443558)。全部原厂语言仍为 ZR 独立的 P0 验收项。双基础 ISO 切换与锁定、同次曝光双增益融合也没有在本次实现。

## S-Log3 的录制接口

[接口声明](../dev/c200/color/zr_log.h)要求白平衡和机身标定后的场景线性 REDWideGamutRGB，Q20 有符号数，18% 灰取 0.18。**没有证据表明 ZR 向外提供了这个接口。** 这是移植所需的输入约定。直接把已经编码的 Log3G10、Y′CbCr、RAW 拜耳或监看信号送入会得到错误结果。调用方必须先核实输入所在阶段。

- `zr_log_select` 在选择原厂模式时返回原厂路径。若要求 Sony 录制，输入、输出或路径不符合约定则拒绝。单像素函数只提供参考计算。
- 线性信号先按 ACES 的 [RED → AP0](https://github.com/aces-aswf/aces-input-and-colorspaces/blob/2de42cb1284b0ce077d0e2a014e7ab97f8d3552f/red/CSC.Red.Log3G10_RWG_to_ACES.ctl) 和 [AP0 → Sony](https://github.com/aces-aswf/aces-input-and-colorspaces/blob/2de42cb1284b0ce077d0e2a014e7ab97f8d3552f/sony/CSC.Sony.ACES_to_SLog3_SGamut3Cine.ctl) 组合色域矩阵，再用 [Sony 的 S-Log3 公式](https://download.pro.sony/FNGP/protein/1237494271390/1237494271406.pdf#page=6)编码。原色采用通用 S-Gamut3.Cine。纯蓝和一组带负通道的暗部输入能区分这条路径与直接按 D65 原色相乘的结果。
- 只读表包含 3×3 Q20 矩阵和 833 个节点。13 档各 64 段，另有线性暗部。编译时检查所有区间的端点与中点，相对公式的取整差不超过一个 10 位码值。黑、18% 灰、90% 白对应 95、420、598。该结论不涵盖 LUT 插值或整机噪声。
- `zr_log_encode_quad` 将 2×2 像素变成四个 Y′ 和一对中心采样的 Cb、Cr，使用全范围及 [BT.709 亮度与色差系数](https://www.itu.int/rec/T-REC-H.273/en)。709 在这里仅描述编码矩阵。拒绝或原厂路径不写输出。此接口没有打包 HEVC 码流，不能假定 ZR 采用相同的色度位置或内存布局。

## 取景与缓存

[ZR 原厂 FX 大照片](https://onlinemanual.nikonimglib.com/zr/en/18-01.html)为 6048×4032。以它为输入，本模块给出 4:3 的 5376×4032、2.39:1 的 6048×2532 和 65:24 的 6048×2232。尺寸按四像素对齐，后两项为近似比例。切换 RAW 保留输入时，完整区域不会跟着预览缩小。输入本身已经裁掉的部分无法恢复。

相对 6048×4032 的目标，[6048×3402 视频](https://onlinemanual.nikonimglib.com/zr/en/19-02.html)差 630 行，返回 `ZR_GATE_MISSING_ROWS`。即使尺寸相符，仍需固定焦距、机位拍摄，确认上下新增真实景物，左右视野保持，逐帧检查运动和机内回放。

[预拍接口](../dev/c200/capture/zr_preroll.h)只保存缓冲区编号和微秒时间。C15、C30、C60、C120 的 300 毫秒窗口对应 5、9、18、36 帧，1 秒对应 15、30、60、120 帧。需预留采集和写入缓冲区，调用方串行访问并在写完后释放。没有足够空位时拒绝启动。ZR [原厂高速连拍](https://onlinemanual.nikonimglib.com/zr/en/18-04.html)记录 JPEG，C120 限 DX，不能照搬 Z8 的 FX 视角或假定具备 RAW 带宽。

[连拍控制器](../dev/c200/integrated/zr_burst.h)复用这一队列，增加半按超时、后拍、写入与分享互斥。公开的旧版单拍照片仅用于核对文件结构。

## 复核编译

在当前研究目录执行，下例使用 LLVM Clang 23.1.8 和 llvm-ar。已在另一套 Apple Clang 21 上交叉编译并比较只读色彩表。只编译和归档，命令不启动程序、模拟器或相机。

```sh
mkdir -p build/zr-capture
clang++ --target=aarch64-none-elf -mgeneral-regs-only -ffreestanding -std=c++17 \
  -Wall -Wextra -Werror -Wconversion -Wshadow -pedantic-errors \
  -fno-exceptions -fno-rtti -fno-stack-protector -fno-unwind-tables \
  -fno-asynchronous-unwind-tables -O2 -c dev/c200/color/zr_log.cpp \
  -o build/zr-capture/zr_log.o
for module in zr_frame zr_preroll
do
  clang++ --target=aarch64-none-elf -mgeneral-regs-only -ffreestanding -std=c++17 \
    -Wall -Wextra -Werror -Wconversion -Wshadow -pedantic-errors \
    -fno-exceptions -fno-rtti -fno-stack-protector -fno-unwind-tables \
    -fno-asynchronous-unwind-tables -O2 -c "dev/c200/capture/$module.cpp" \
    -o "build/zr-capture/$module.o" || exit 1
done
(cd build/zr-capture && llvm-ar rcsD libzr_capture.a zr_log.o zr_frame.o zr_preroll.o)
```

本次共有 45 条编译期断言，C11 头文件语法检查通过。LLVM 的静态分析未报告问题，三个目标文件均无未解析外部符号。两套编译器的色彩表相同，3,376 字节的 SHA-256 为 `4cf3208cb99a59bc1a58281566e9539a079bd20e00eef3656bc01683cc40020f`。这些结果没有验证帧吞吐、温升、传感器输出或固件兼容性。

## 独立监看 LUT

只用于 [Log3G10 的 H.265 10 位拍摄显示](https://onlinemanual.nikonimglib.com/zr/zh-cn-prc/80-04.html)。采用 [RED 的 Log3G10 定义](https://docs.red.com/955-0187/PDF/915-0187%20Rev-C%20%20%20RED%20OPS,%20White%20Paper%20on%20REDWideGamutRGB%20and%20Log3G10.pdf)和 [OpenColorIO 的 ACES Studio 配置](https://github.com/AcademySoftwareFoundation/OpenColorIO-Config-ACES)。输出仍是平坦的 Log 画面，超范围值按[显示限幅文件](../dev/c200/color/unit-range.clf)处理，不用于判断传感器过曝。

以下使用 OpenColorIO 2.6.0，在临时目录生成预览。无需固件、原片、电脑转码或自写程序。

```sh
preview_dir=$(mktemp -d)
OCIO=ocio://studio-config-v5.0.0_aces-v2.1_ocio-v2.6 ociowrite \
  --colorspaces 'Log3G10 REDWideGamutRGB' 'S-Log3 S-Gamut3.Cine' \
  --file "$preview_dir/model.clf"
ociobakelut --lut "$preview_dir/model.clf" --lut dev/c200/color/unit-range.clf \
  --format resolve_cube --cubesize 65 "$preview_dir/ZR_RWG_TO_SL3_PREVIEW.CUBE"
ociochecklut "$preview_dir/ZR_RWG_TO_SL3_PREVIEW.CUBE" 0.333332912 0.333332912 0.333332912
```

本机两次生成文件一致，65³ 共 274,625 个格点，文件 SHA-256 为 `c98d07a55f69b7ea9eef0835750bceabbab7b2b79a188cadca33e2cfb8d62c04`。[12 组对照](../dev/c200/color/preview-check.tsv)依次列出输入、未限幅参考值和 LUT 输出，均按 0–1 标度记录。参考值限幅后与 LUT 对比，18% 灰约 419.99，样本内最大绝对差约 6.23 个 10 位码值，出现在输入 (0.7, 0.6, 0.5) 的蓝通道。未实测机身的插值方式。

按[尼康导入说明](https://onlinemanual.nikonimglib.com/zr/zh-cn-prc/19-12.html)将 CUBE 放在合适的卡上 `NIKON/LUTS/`。在 [g16 3D LUT 设定](https://onlinemanual.nikonimglib.com/zr/zh-cn-prc/80-05.html)导入、选择并启用显示屏。卡内视频仍为原厂 Log3G10。

## 下一项验收

[此前核对的独立主程序](zr-target-inputs.md)和匹配的机身输入仍然缺失。先在获授权的环境中看到原生菜单响应、返回和同一会话两次 C 2.00 读数。随后核对原厂语言的显示、切换和重启保持。录制验收须关闭监看 LUT，固定曝光和白平衡，以同机位灰卡、色卡和两档曝光的卡内原片验证曲线与色域，再查回放和重启保持。刷写需要单独的 ZR 安装和恢复验证。
