# ZR C 2.00 录像菜单与 10 位图像写入

2026-12-29 UTC · [接口](../dev/c200/integrated/zr_control.h) · [核对记录](../dev/c200/airdrop/verification.json) · [分享和拍摄集成](zr-airdrop-main.md)

**没有可刷写固件。** 已在独立 ARM64 库中接通线性 RWG、S-Log3 / S-Gamut3.Cine、4:2:0 采样和模拟器所用的字节布局。编译器核对到了单个图像样本，未运行相机程序、模拟器或编码器，未生成主片。原厂 Log3G10 仍由机身处理。

## MAIN 决定了哪些事情能做

[zr-gui 输入说明](https://github.com/kaconAh/zr-gui/blob/5d6c120dba52b3dd1d20010b188c6033467cc36e/docs/firmware-files.md#L1-L38)将菜单、字形和图标归在 MAIN 内，并列出配套机身输入。[zr-airdrop 构建说明](https://github.com/kaconAh/zr-airdrop/blob/59548f2c22db7ca12cb0c7918e92a7ac5ad0c055/BUILD.md#L5-L15)也从已有主程序开始。仍缺获授权的独立 MAIN 和匹配资源。先按[冷启动方法](https://github.com/tonyxiahua/ZR-XLAB/blob/f63317b9497fa8ce58cd740c4468cf858392ee02/research/c200/docs/zr-gui-dec29.md)在同一进程打开原生菜单、两次读到 C 2.00 并返回，再核对语言和机内主片。

[原厂 C 2.00 更新说明](https://downloadcenter.nikonimglib.com/zh-cn/download/fw/611.html)列出从 C 1.01 至 1.11 更新。没有据此确认已装 C 2.00 的机身能重新安装、接收第三方构建或在无法启动时恢复。原厂更新件、设置备份和静态库不能互相替用。

## P0 语言与原厂回读

[分享等操作的译稿](../dev/c200/integrated/zr_words.inc)每套 13 条，本次增加[录像相关译稿](../dev/c200/integrated/zr_video_words.inc)每套 8 条。共 32 套、672 条草稿。三个固定名称单独显示为从左到右的文本，避免阿拉伯语界面将 3:2 或色彩名称倒置。仍须真人审校、多字形覆盖与实屏排版验证。

1. 用 [`zr_language_follow`](zr-language-review.md) 从适配器读取当前实选状态。`zr_choose_words` 只用于匹配草译。用 `zr_video_caption` 读取当前目录对应的文案和方向。切换或冷启动后必须重新读取。未识别的文字系统没有默认英文。单独的 `zh`、未收录的拉丁字母塞尔维亚语和未列出的中文脚本与地区组合均不作猜测。
2. [原销售地影响语言选择](https://onlinemanual.nikonimglib.com/zr/zh-cn/09-06-04.html)。要核对各区实际列表、选中项、设置与拍摄页、报错、切回、正常关机和重启保持。草稿数量、模拟器的英语偏好和语言设置接口值都不能证明某一台 ZR 已有全部语种。
3. [英文设置保存清单](https://onlinemanual.nikonimglib.com/zr/en/09-06-33.html)含语言、视频文件类型、尺寸、画幅和 ISO 等项，[日文清单](https://onlinemanual.nikonimglib.com/zr/ja/09-06-33.html)没有语言项。备份可能包含个人设置。保留原文件名和原件，仅在私有目录内比较。两次文件摘要不同，仍无法确定是哪一个字段变化。
4. [NX MobileAir](https://nikonimglib.com/nxmoba/onlinehelp/en/10_menu_01.html)列出 ZR 支持导入已保存的设置。该文件是同型号用户菜单设置，不能当作程序、启动机身镜像或恢复包。无需为核对而导入、复位、换区或改写相机。

## 主片数据走到哪一步

2026-12-30 更新　[Z8 公开测量对照](zr-record-colour.md)增加了由适配器明确选择的 F 前线性色彩路径。原来的 `zr_movie_begin` 继续使用原有计算方式。新路径沿用以下打包规则。

[模型输出](https://github.com/kaconAh/zr-gui/blob/5d6c120dba52b3dd1d20010b188c6033467cc36e/qemu/nikon-expeed-main-output.h#L249-L310)区分有效区域、保留行数与行跨度。[样本读取](https://github.com/kaconAh/zr-gui/blob/5d6c120dba52b3dd1d20010b188c6033467cc36e/qemu/nikon-wave5-source.h#L1-L34)支持多种格式。这里只实现该模型中三个 10 位样本装入一个大端 32 位字、高位对齐的方式。Y 独立，色度顺序为 Cb、Cr。每个字的低两位和末尾空位清零。

[新写入端](../dev/c200/integrated/zr_model10.inc)使用已经去马赛克、校准和白平衡的线性 RWG Q20。现有 GUI 场景则是按线性 sRGB 基色声明的 RGGB14。不能把一方的输入传给另一方。本改动只加入独立库，没有替换已发布的 GUI 宿主，也没有确认真机编码输入遵循该布局。

现已另接[单路与双路 Bayer Q16 入口](zr-bayer-main10.md)。它提供线性 RWG 转换，要求声明有效区、曝光、白平衡与实测矩阵。下列步骤只适用于已有 RWG 的输入，两种写入状态不可混用。

- 用 `zr_model10_size` 核对两块缓冲区。行跨度按字节计，至少为 `4 × ceil(宽度 / 3)`。有效宽高必须为偶数。预留行不能作为画面，两个平面不得重叠。
- 对已接收的 S-Log3 录像会话，每帧以 `zr_movie_model10_frame` 代替 `zr_movie_frame`，使用独立、零初始化的写入状态。保持同一会话、帧号、目标缓冲区和申请顺序。若还需同曝光双增益，先融合所需的读出行。原厂路径继续使用原接口。
- 通过 `zr_movie_model10_tile` 逐块送入连续两行。64 列会留下一个尚未成组的样本，再写 64 列会余两个。三条输出行各自保留余量，跨块继续写，到有效行末才补零。禁止同一帧混用平面接口和此接口。
- `zr_movie_ready` 只表示样本齐全。真实的编码提交、完成回执、封装写卡、回放、缓冲区归还和关机仍由适配器处理。未获完整回执时舍弃不完整帧，不得报告录制成功。

| 示例有效区 | 行跨度 × 分配行数 | Y 字节 | CbCr 字节 | 合计字节 |
| --- | ---: | ---: | ---: | ---: |
| 5376×3024 | 7168 × 3024 | 21,676,032 | 10,838,016 | 32,514,048 |
| 6048×4032 | 8064 × 4032 | 32,514,048 | 16,257,024 | 48,771,072 |
| 6048×4032 | 8192 × 4096 | 33,554,432 | 16,777,216 | 50,331,648 |

若用 64×2 输入，线性数据占 1,536 字节，单个帧写入状态另占 72 字节。直接输出到两块目标缓冲区可省去单独的 384 字节平面暂存，目标缓冲区仍需完整分配。示例中的 3:2 只核对排布。它不能证明传感器已全高读出、色度位置正确或机内可持续录像。 [全高采样对照](zr-gate14.md)把输入取景、模型选区和逐点插值分开检查。

## 复核与反例

在包含 `dev` 的目录按[构建步骤](zr-airdrop-main.md#只编译和核对)重编。构建默认只编译和链接可重定位对象，并由 `colour-check` 对合并的编译单元做语法和常量检查。可单独运行以下编译目标。

```sh
make -f dev/c200/integrated/build.mk colour-check OUT=build/zr-layout
```

- [布局检查](../dev/c200/integrated/zr_model10_contract.inc)覆盖 2、4、130、1280、5376、6048 列，含低两位、未装满的尾字、跨块余量、行尾、行间填充、错序、旧帧和旧写入状态。
- [颜色至字节检查](../dev/c200/integrated/zr_colour_check.inc)用两组 64＋64＋2 列、共四行模拟数值，核对黑、18% 灰、90% 白以及 RGB 三个单色。中性读回值为 95、420、598，色度均为 512。色彩数值是计算预期，未测量相机。
- 另用上游 `wl_wave5_sample` 的同一函数体在编译期复核，增加常量求值声明，按大端读字。两种编译器的六种行宽和颜色检查均通过。公开库中的读取检查独立编写，不包含上游取样函数。
- 对六个临时副本分别偏移打包位置、交换 Cb/Cr、提前结束字、清空跨块余量、将行偏移归零或错标简繁目录，编译期检查均能拒绝。静态检查没有验证运行时指针、目标内存、吞吐或成片。

## 真实主片的取证条件

[Remote Module SDK](https://sdk.nikonimaging.com/information/en/)与 [NX Tether](https://downloadcenter.nikonimglib.com/en/download/sw/278.html)均列出 ZR。尼康也[确认了 NX Tether 2.6.1 在 macOS 27.0 上的基本操作](https://nij.nikon.com/news/support/2026/0917.html)。这些资料支持原厂遥控验证，尚未找到面向第三方 ZR 机内模块的签名和恢复流程。

[NX Tether 视频目的地](https://nikonimglib.com/nx_tether/onlinehelp/en/02_choose_a_destination_7.html)选卡或电脑加卡时，后者先录到卡再传输。验证应保留原始卡内 MOV，另取同次原生菜单选择和机内回放。[视频 ISO 控件](https://nikonimglib.com/nx_tether/onlinehelp/en/03_shooting_settings_pane_14.html)可能是上限，手动模式也可能是拍摄 ISO。不能从它推断基础增益锁定或同次曝光双读出。还需核对实际记录模式、真实码值精度、黑白灰和彩色色块、运动帧、文件标签及播放。只改显示或标签不能通过。
