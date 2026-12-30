# ZR C 2.00 的 H.265 主片与原厂 Log3G10 对照

2026-12-30 UTC · [停录后的主片头部检查](zr-primary-headers.md) · [录像接口](../dev/c200/integrated/zr_record10.h) · [切换逻辑](../dev/c200/integrated/zr_record10.inc) · [逐项测量](../dev/c200/airdrop/record10-observations.json) · [MAIN 与原生菜单](zr-language-review.md)

**C 2.00 原厂支持 H.265 10 位 MOV 录制 Log3G10。机内直录 S-Log3 仍未验证。** 新接口要求主编码器的独立读数，现有模拟器没有提供这些读数。两段合成片只用于检验分析方法。没有运行尼康 MAIN、进入原生菜单、读写机身或生成安装文件。

## 先认清版本

[通用格式页](https://onlinemanual.nikonimglib.com/zr/en/19-01.html)的 Log3G10 段落只列 R3D NE。[通用技术指南](https://onlinemanual.nikonimglib.com/technicalguide/log_raw/video_recording_editing/en/video_types_of_log_recording_9.html)的 H.265 行也没有列出 Log3G10。[增补说明](https://onlinemanual.nikonimglib.com/zr/en/80-01.html)指出正文基于 C 1.10。C 2.00 应合读[新增的 H.265 色调说明](https://onlinemanual.nikonimglib.com/zr/zh-cn-prc/80-04.html)、[尼康发布公告](https://www.nikon.com/company/news/2026/1124_01/)和[下载中心](https://downloadcenter.nikonimglib.com/en/download/fw/611.html)。[尼康美国的规格说明](https://www.nikonusa.com/p/zr/2006/overview)同时提到 Log3G10 与 REDWideGamutRGB。没有从这些资料找到原厂 S-Log3 选项。

| 需要核对 | 公开资料支持的判断 |
| --- | --- |
| 当前主片色调 | [旧的 10 位实验预设](zr-h265-record.md)只检查编码选择。原接口 `ZR_KEEP_STOCK` 只表示保留已有处理，SDR 等模式也可以走这条路径。 |
| 工作 ISO 与基础档 | C 2.00 的 H.265 Log3G10 有两个不同的范围。最高感光度选项为 1600 至 25600，M 模式工作感光度为 Lo 2.0 至 25600。不能套用 [R3D NE 的 800 和 6400 档位](zr-base-iso.md)。 |
| 过曝警告 | [H.265 专用参考表](https://download.nikonimglib.com/archive8/SOq7x00NXusg07y8Hyz70m8XC597/Log3G10_datasheet_for_Zebra_pattern_FU2_(En)01.pdf)第 1 页明确限定 H.265 10 位 MOV 的 Log3G10。g17 高光阈值按工作 ISO 和监看状态区分，g20 的亮度信息有警告线。六个 Lo 位置之外，关闭监看变换与启用原厂 REC.709 时，建议阈值分别为 200 和 250。不能将其当成主片 10 位码值。 |
| 监看与存储 | [g16 更新](https://onlinemanual.nikonimglib.com/zr/en/80-05.html)说明将 Log3G10 LUT 用于 HDMI 时，最大输出为 1920×1080，最高刷新为 30 fps，部分切换可能使 HDMI 失真，卡内视频不受该现象影响。比较主片时应固定机位、曝光与白平衡，关闭暗角控制，记录监看状态。 |

## 独立库新增的逐帧检查

1. 使用既有 `zr_movie_begin` 或 `zr_movie_begin_d65` 取得会话号。前者可以保留原厂处理，也可选择实验变换。后者只用于独立核实过的线性输入。每个控制器每次冷启动创建一个清零的 `zr_record10`，不要每拍一段就重置。
2. 在第一帧之前，以期望色调、精确帧率和有效录制配置调用 `zr_record10_attach`。只接受 H.265 主片、MOV、亮度和色度各 10 位。原厂对照要求保留处理、Log3G10 和 REDWideGamutRGB。实验组要求 S-Log3、S-Gamut3.Cine 和已核实的线性处理路径。单靠文件标签、光标、代理片、取景器或 HDMI 都不能确认。
3. 继续使用[原帧入口](zr-airdrop-main.md)及相应像素接口。主编码器实际接收输入后，以 `zr_record10_written` 代替原写入确认。要求本次机身启动、配置、会话、格式、尺寸和色调均一致，按输入顺序从 1 连续计数。用编码重排前的帧号，不能把 DTS 或 LCD 刷新当作输入帧号。
4. `zr_record10_stop` 仅返回完整连续的接收帧数。遇到配置变化、缺帧、像素未完成或非本次主片回执，不能取得完整计数。旧会话调用不能结束新片段。进入 `FLUSHING` 后，等真实资源释放再调用 `zr_movie_released`。保留原接口供现有调用方使用，混用普通写入回执不能补足缺失帧数。

这里只检查适配器给出的数据能否自洽。需要实际适配器提供同一次采样的配置与主编码器接收结果，禁止根据请求反填读数。计数不能证明像素精度、文件封装、卡内落盘或机内回放。未通过[原生菜单与语言验收](zr-menu-storage.md)前不把这些代码视为机身功能。

## 为什么单个中灰会误判

按 [RED 公式](https://docs.red.com/955-0187/PDF/915-0187%20Rev-C%20%20%20RED%20OPS,%20White%20Paper%20on%20REDWideGamutRGB%20and%20Log3G10.pdf)与 [Sony 附录](https://download.pro.sony/FNGP/protein/1237494271390/1237494271406.pdf)计算 10 位全范围码值。[尼康技术指南](https://onlinemanual.nikonimglib.com/technicalguide/log_raw/video_recording_editing/en/correct_exposure_10.html)给出 Log3G10 的 18% 灰约 341，并提示特定导入流程可能把 N-Log 识别为 Log3G10。不要单看软件标签。把线性输入同时提高 1.2141 档后，Log3G10 也能得到 420。下表使用原有[十四位合成图](zr-h265-record.md)的中性块，最后一列只是函数外推，不保证机身高光还能保留这些值。

| 线性输入 | Log3G10 | S-Log3 | Log3G10 提高 1.2141 档 |
| --- | ---: | ---: | ---: |
| 黑 | 94 | 95 | 94 |
| 9% | 280 | 347 | 355 |
| 18% | 341 | 420 | 420 |
| 36% | 406 | 496 | 487 |
| 72% | 473 | 573 | 555 |
| 90% | 494 | 598 | 577 |

## 用旧合成片复核判据

用 FFmpeg 9.0.2 只读解码现有两段合成片。A 为 HEVC 10 位 4:2:0，B 为从 A 得到的 ProRes 422 HQ 10 位离线版本，均为 1920×1080、25p、各 25 帧。每段取四行 Y 和各一行 Cb、Cr，逐帧比较同一采样行，25 帧中各位置均相同。统计只取一次。B 不能用作本次所需的机内 HEVC S-Log3 原片。

- 18% 灰的存储值分别为 356 和 424。按视频量程换算 `(Y − 64) × 1023 / 876` 得 341.00、420.41。在 780 个斜坡位置上，直接误用存储值比较相应全范围曲线，均方根差会达到 32.31 和 35.41。
- 每段斜坡有 960 对水平像素，各有 10 对的两个亮度样本不相等。A 相差最多 1，B 最多 2。用每对的算术均值比较。B 有 16 对的均值高于视频量程标称白位 940。下列对照统一只使用相对 18% 灰的 −7 至 +6 档。
- 每种曲线先用 14 个整档色块在 −2 到 +2 档之间按 1/1024 档搜索一个共同曝光偏移，固定后再看另一区域的 780 对斜坡。两个区域来自同一合成场景，不代表独立实拍。

| 合成信号 | 正确曲线，已知曝光 | 正确曲线，拟合曝光 | 另一曲线，拟合曝光 |
| --- | ---: | ---: | ---: |
| A · Log3G10 | 0.346 | 0.433 | 17.697 |
| B · S-Log3 | 0.582 | 0.656 | 22.126 |

各列单位均为 10 位全范围码值的均方根差。B 使用曲线的离线转换版本，与独立库共享计算依据。不能据此设置实拍合格线。

## 色域检查

在 A 的八个色块中心按 BT.709 系数还原 RGB 编码值，反算线性 RWG。对各色块构造常色 2×2，按[主片色彩对照](zr-record-colour.md)的两种独立算法进行编译期求值，与 B 的八组 Y′CbCr 比较。三个分量等权，视频量程色差使用 896 的跨度。D65 计算方法见上文两份原厂白皮书，Sony 原色表在第 7 页。

| 路径 | 与 B 的均方根差 |
| --- | ---: |
| 现有默认算法 | 1.031 |
| 可选 D65 算法 | 0.549 |
| 使用浮点公式与 Cine 原色 | 0.499 |
| 省去色域转换，仅换曲线 | 28.041 |
| 误用 S-Gamut3 原色 | 46.273 |

两套编译器得到相同的 192 字节色块记录。前八行使用理想线性输入，后八行使用 A 的实测反算输入。每行依次为两种算法的三个小端 16 位分量。输入、输出、摘要和公式复核数据见[测量记录](../dev/c200/airdrop/record10-observations.json)。本次八块合成图偏向 D65 计算，先前 [Z8 额外留出的实拍样本](zr-record-colour.md)未同向改善，默认算法维持原状。

进一步需要独立的机身信号和实拍。按同一场景分别核对原厂 Log3G10、目标 S-Log3 及切回原厂后的主片。关闭监看变换，另作只切换监看的对照，按[码流与有效画面检查](zr-hevc-levels.md)复核原始 MOV、位深、灰阶、色域、连续性和回放。使用既有文件只读测量，不生成代替原片的转码件。
