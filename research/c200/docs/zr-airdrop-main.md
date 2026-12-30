# ZR C 2.00 机内功能集成与 zr-airdrop 输入溯源

2026-12-30 UTC · [停录后的主片头部检查](zr-primary-headers.md) · [原始引用和历史比对](../dev/c200/airdrop/provenance.json) · [编译记录与完整源码清单](../dev/c200/airdrop/verification.json) · [统一接口](../dev/c200/integrated/zr_control.h) · [录像菜单与 10 位图像写入](zr-menu-main10.md) · [基础 ISO 切换与锁定](zr-base-iso.md) · [同次曝光双增益](zr-dual-gain.md) · [Z8 实拍与主片色彩对照](zr-record-colour.md) · [尼康公开组件与无线驱动](zr-public-components.md)

**当前不能刷写。** 此处的编译产物为 ARM64 静态库。它没有相机启动入口、原厂程序、驱动、固件容器或签名。没有运行自写客体，没有启动尼康原生菜单，没有传输照片或录制主片。请勿把库、压缩包或研究镜像作为相机更新件。

## zr-c200-main.bin 来自哪里

能追到的第一份 [zr-airdrop 构建说明](https://github.com/kaconAh/zr-airdrop/blob/a8cefaffd859432387c9d1de49768a1a6f9bb577/BUILD.md#L5-L15)已经要求使用者自行提供原版 MAIN。第 9 行注明内容摘要，第 15 行出现在一个路径示例中。两处都没有记录作者如何取得这份输入。[当前版说明](https://github.com/kaconAh/zr-airdrop/blob/59548f2c22db7ca12cb0c7918e92a7ac5ad0c055/BUILD.md#L5-L15)仍然相同。 [更早的同名记录与 C 2.00 整机模拟证据](zr-language-review.md)已追到 12 月 27 日。

| 对象 | 长度和摘要的证据 | 能用于什么 |
| --- | --- | --- |
| `eg2210_0200i0.b`、`main-c200.bin`、`zr-c200-main.bin` | [ZR-XLAB 输入表](https://github.com/tonyxiahua/ZR-XLAB/blob/f80ad885131dbbaabd9d6292f7b83b951af68157/docs/zr-qemu-c200-inputs.md#L32-L35)和 [zr-gui 文件要求](https://github.com/kaconAh/zr-gui/blob/56e7c5a0b096b564a0b7d879b56b4cd3edfa1dda/docs/firmware-files.md#L3-L26)给出 89,067,221 字节。三方声明的 SHA-256 均为 `3816aedfb282d43a789621a7ace741ef3c2696ea318c35a29f2fdac214682978` | 核对一份已有且获授权的主程序。本次没有取得该文件。 |
| `ZR__0200.bin` | 再次核对两份本地原厂更新，均为 118,069,856 字节，SHA-256 为 `3a0fc6a5d1de5db10075e12e9754a83717fb63457897d5c6d1f9a74db4612c50` | [尼康说明](https://downloadcenter.nikonimglib.com/zh-cn/download/fw/611.html)的适用起始版本为 C 1.01–1.11。已装 C 2.00 无需重复更新。更改文件名不会使其符合 MAIN 的要求。 |

### 12 月 28 日的两条公开推送记录

为防止分支变化漏掉线索，本次将公开事件里的提交与当前分支分别核对。以下时间为 UTC。事件接口有保留时限，当前可见历史无法代表作者所有工作目录或其他未公开资料。

1. `zr-airdrop` 的[无父提交](https://github.com/kaconAh/zr-airdrop/commit/a8cefaffd859432387c9d1de49768a1a6f9bb577)记录于 09:46:37，仓库元数据创建时间为 09:46:49。首棵树有 128 个文件，合计 604,027 字节，最大 64,274 字节。可见主分支只有两个提交，[后一次](https://github.com/kaconAh/zr-airdrop/commit/59548f2c22db7ca12cb0c7918e92a7ac5ad0c055)只改了 README 署名。未见发布附件。
2. [仓库事件](https://api.github.com/repos/kaconAh/zr-airdrop/events)在 11:19:41 指向 `d50de08`。它与当前分支的 `59548f2` 有相同父提交和相同 Git 树 `d8a2ebb`。按路径和文件对象逐项比对，128/128 相同，合计 604,103 字节。三个提交里的 `BUILD.md` 对象均为 `a518545`。这条线索没有带来更早的准备步骤。
3. `zr-gui` 的公开事件在 16:08:26 从 `278cb64` 变为 [`56e7c5a`](https://github.com/kaconAh/zr-gui/commit/56e7c5a0b096b564a0b7d879b56b4cd3edfa1dda)。再往前一层，分别为 `e8b7def` 和 [`4d9670e`](https://github.com/kaconAh/zr-gui/commit/4d9670e4ef159a30d440fd141247d6d85c0040f8)，共同祖先为 `fb2815b`。两组平行比对都各有 220/221 个文件相同。唯一差异在 `zrui/server.py` 第 693 行注释。四棵树的[输入准备工具](https://github.com/kaconAh/zr-gui/blob/56e7c5a0b096b564a0b7d879b56b4cd3edfa1dda/tools/prepare_firmware.py#L129-L168)对象均为 `13eb6f0`。它先检查已有 MAIN，再处理机身资料。这里的比对不涵盖 12 月 15 日至 28 日其他功能改动。
4. 文件内容搜索连已知存在的路径示例也未稳定命中。上面的结论取自完整文件树和固定版本原文。没有用搜索零命中证明文件从未存在。

### 12 月 30 日复核 Z8 分支与全高测试

[lecster2](https://github.com/lecster2/fenestra-z8/tree/f6e9827be49df029e746f773869692589013a6e3) 与 [YCX81](https://github.com/YCX81/fenestra-z8/tree/f6e9827be49df029e746f773869692589013a6e3) 的 Z8 分支指向同一提交。和 [Ackermancxy](https://github.com/Ackermancxy/fenestra-z8/tree/fe56c7e55abd7ed984de2c0b06b97d91ec2465e4) 的另一提交逐目录比较，`targets`、`emulation`、`src`、`host` 四个 Git 树对象分别相同。前者列出 471 个文件和目录，后者核对顶层树即可比较这四项，未推断其他目录相同。

- 共同的 [ZR 配置](https://github.com/lecster2/fenestra-z8/blob/f6e9827be49df029e746f773869692589013a6e3/targets/nikon-zr.json#L1-L6)为 C 1.10，文件对象 `65172370dd04dc44bb7cdbbe44e6a7f42d7b36a7`。[第一份说明](https://github.com/lecster2/fenestra-z8/blob/f6e9827be49df029e746f773869692589013a6e3/docs/validation.md#L19-L35)和[第二份说明](https://github.com/Ackermancxy/fenestra-z8/blob/fe56c7e55abd7ed984de2c0b06b97d91ec2465e4/docs/validation.md#L21-L37)均要求已有应用输入。两份说明都没有把 ZR C 2.00 列为可安装目标。
- [11 月 28 日的全高研究](https://github.com/Anasshlaibi/nikon-zr-opengate-lab/blob/277bdd9fb9dbd8d6fca6e6cc9bea92609c8cc02c/README.md#L13-L41)区分合成容器、C 2.00 测试和待证实的物理读出。[模拟器说明](https://github.com/Anasshlaibi/nikon-zr-opengate-lab/blob/277bdd9fb9dbd8d6fca6e6cc9bea92609c8cc02c/emulator/QEMU_HARNESS_GUIDE.md#L1-L16)仍要求预先具备 MAIN，记录的上游基线为 C 1.11。公开测试没有提供可复现的 C 2.00 原生菜单冷启动。
- 另一个 [Fenestra 发行分支](https://github.com/WonderLantern/Fenestra/blob/560cc5bb86fde3d26621f9e254af46b09037b1a2/docs/validation.md#L46-L49)提到 ZR C 2.00。通用虚拟板检查没有提供该机的授权应用、机身输入或整机验证。以上结论限于所列公开快照。

### 两套输入不能混用

- **原生菜单实验**需要授权 MAIN 和匹配机身资料，或者同来源、可核验的已准备目录。原版工具使用 256 MiB 机身输入生成配置，12 月 28 日版启动清单引用十项机身资源。详见[机身输入复核](https://github.com/tonyxiahua/ZR-XLAB/blob/c1dddbeadd39707730baa0c829ef914b2bfc744c/research/c200/docs/zr-gui-c200-inputs.md)。缺 MAIN 时没有理由启动空白客体或用模拟画面替代菜单。
- **无线分享原型**另外要求匹配的 Linux 根文件系统、库、无线驱动和兼容的无线固件。这些资料不随代码提供。[外部输入说明](https://github.com/kaconAh/zr-airdrop/blob/59548f2c22db7ca12cb0c7918e92a7ac5ad0c055/THIRD_PARTY.md#L5)和[许可范围](https://github.com/kaconAh/zr-airdrop/blob/59548f2c22db7ca12cb0c7918e92a7ac5ad0c055/NOTICE.md#L15-L19)单独列出了限制。拿到原生菜单也不能直接推出具备无线传输能力。

[作者的硬件记录](https://github.com/kaconAh/zr-airdrop/blob/59548f2c22db7ca12cb0c7918e92a7ac5ad0c055/README.md#L10-L38)仅报告 pt181 在真机一次开机后的首张 JPEG 传输成功。同一会话无法再次打开分享，关机后可靠重启尚未确认。示例画面中接收端和进度为模拟数据。公开构建与 pt181 有差异，发送端未验证接收端证书。作者在[第 38 行](https://github.com/kaconAh/zr-airdrop/blob/59548f2c22db7ca12cb0c7918e92a7ac5ad0c055/README.md#L38)明确要求不要刷写该输出。本库没有合入该发送端、固件构建器或无线驱动。

## 一个库里的功能和边界

| 需求 | 已编译的独立逻辑 | 仍需在 ZR 证明 |
| --- | --- | --- |
| 回放分享 | [照片传输控制](../dev/c200/integrated/zr_share.cpp)只允许已关闭、已核实的 JPEG，NEF + JPEG 只取 JPEG。传输绑定存储介质、文件和已认证接收端。支持短写、超时、取消和重进，新增[内容核对与资源释放](zr-photo-share.md)。 | 文件租约、无线驱动、受信任的传输提供方、Mac 实收、同次开机多次分享与重启。没有实现 AirDrop 协议或接收端身份验证。 |
| P0 全部原厂语言 | [32 套独立草译](../dev/c200/integrated/zr_words.inc)，每套 13 条操作文案和 [8 条录像文案](../dev/c200/integrated/zr_video_words.inc)。[按原厂列表读取、切换与再次确认](zr-language-review.md)，缺少草译时可明确选择并切回。[原生列表副本与设置恢复](zr-menu-storage.md)将冷启动观察和载入后的状态分开。[名称与方向](zr-language-names.md)随同一次实选项保存。 | [原厂语言](https://onlinemanual.nikonimglib.com/zr/en/09-06-04.html)取决于销售地区。需核对可选全集、切换、字体、排版和重启保持。未修改地区或启用任何原生语言。 |
| H.265 10 位主片 | [色彩模块](../dev/c200/color/zr_log.cpp)与[逐帧控制](../dev/c200/integrated/zr_control.cpp)相连。接收[实测有效区的 Bayer Q16](zr-bayer-main10.md)或已校准的场景线性 RWG Q20，每次按两行或两行内的连续块输出 S-Log3 / S-Gamut3.Cine 的 10 位 4:2:0 数据。当已测有效区比主片大时，可在显色前[在线性空间等比例缩小](zr-scaled-main10.md)。支持平面输出或[模型的 10 位打包格式](zr-menu-main10.md)。可以明确选择[线性原色对照](zr-record-colour.md)。原厂模式不作色彩转换。[主编码器回执](zr-recorder-tone.md)单独核对 Log3G10 与 S-Log3 的曲线和色域。 | [原厂 C 2.00](https://onlinemanual.nikonimglib.com/zr/zh-cn-prc/80-04.html)增加的是 Log3G10。仍缺真实 ISP 输入、主片编码、MOV 封装、卡内原片、标记和回放。仿真输入与相机输入的色域不同。 |
| 3:2 Open Gate | [画幅比较](../dev/c200/capture/zr_frame.cpp)要求实读区和主片尺寸均匹配申报的全高有效区，拒绝缺行、奇数边长或尺寸漂移。 | 证明传感器实际送出全高。固定焦距与机位对照，左右视场不变且上下出现新景物。即使尺寸相同也无法仅凭宽高识别填充或拉伸。 |
| 双基础 ISO 和同曝光双增益 | [切档与锁定](zr-base-iso.md)需要逐步回读。[同次曝光逐行处理](zr-paired-rows.md)把两路融合接到 S-Log3 平面。选择锁定录像时逐帧检查。[融合](zr-dual-gain.md)可选整数或 Q16 小数输出。双增益按同一帧、曝光、积分事件、位置、Bayer 相位和标定检查，可在 Q16 融合后接入独立库的去马赛克和标定步骤。 | [R3D RAW 的 800 / 6400](https://onlinemanual.nikonimglib.com/zr/en/09-04-08.html)不能替代 H.265 档位证据。两路同次读出、逐模式标定和动态范围收益未证实。 |
| 其他 Z8 拍摄工具 | 反挤压取景、三种照片裁切、保留 RAW 区域、[预拍、后拍及两卡文件核对](zr-burst-storage.md)。 | [ZR 高速连拍](https://onlinemanual.nikonimglib.com/zr/en/18-04.html)原厂为 JPEG。未实测 RAW 采集、NEF 写卡、[Z8 功能表](https://github.com/XinmiaoZhao/NikonFirmwarePatch/blob/b01d1a6ab7c4db0db5419e74cc57f4c0366f84cf/docs/feature-groups.md)中的画质和码率档位、像素位移合成或 SDR HEIF。后四类未移植。 |

## 集成约定

控制接口已更新到[第 3 版](zr-dual-gain.md)，请配套重编调用方。每台设备使用一个零初始化的 `zr_control`，所有事件串行处理。切换基础档、开始录制、预拍或分享会分配新的会话号。过期回调不能关闭新会话。调用方负责真实设备读取、缓冲区生命周期和错误上报。

- **分享**　[两种确认方式](zr-photo-share.md)分别处理传输字节数和已落盘文件。原接口 `zr_send_open` 的完成状态只代表等长确认。有可信文件回执的适配器可在回放中调用 `zr_send_open_checked`，明确选择和确认接收端，每次最多提交 64 KiB。`zr_send_receipt` 比较接收文件与不可变 JPEG 的摘要。`zr_send_released` 核对全部资源释放后方可重新分享。适配器负责[接收方身份与连接验证](https://support.apple.com/guide/security/airdrop-security-sec2261183f4/web)。没有证据表明原生 AirDrop 会提供该回执。未实测第二次分享。
- **录像**　`zr_movie_begin` 对照请求和实际状态。需要明确验证过的 F 前线性输入时，可选择 `zr_movie_begin_d65`。平面输出以 `zr_movie_frame` 开帧。模型打包输出按输入选择 `zr_movie_model10_frame` 和 `zr_movie_model10_tile`，或 [Bayer 帧与块接口](zr-bayer-main10.md)。单帧内不能混用。需要双增益时，按行提供分开的奇偶列低、高增益样本，以 `zr_movie_merge` 取整数，或在下游确认兼容后用 `zr_movie_merge_q16` 保留小数。Bayer 入口需要对应的逐模式标定。选择 S-Log3 时，`zr_movie_rows` 只处理顺序一致的两行输入，输出平面 Y、Cb、Cr，10 位数值低位对齐，按全范围和居中色度计算。只有 `zr_movie_ready` 通过才能提交编码器。写入反馈经 `zr_movie_written` 返回，配置漂移或失败时进入收尾状态。收到真实关闭回执才可再次使用资源。没有编码器时不能把内存中的颜色数据当作主片。 需要确认主片路径时，完整使用 `zr_record10_attach`、`zr_record10_written` 和 `zr_record10_stop`。只保留原处理无法确认选中了 Log3G10。
- **预拍**　缓存容量不足则不启动。帧编号须在一次预拍中严格递增，淘汰或取出后逐个归还，最后一个写入缓冲区释放前不能进入回放。帧时间与触发时间使用同一单调时钟。 需要核对文件和卡槽时，使用[连拍接口](../dev/c200/integrated/zr_burst.h)。最后一帧只有在全部文件均已确认、结束连拍并由用户重新选中后，才能转到接收方选择。
- **语言**　`zr_language_follow` 读取适配器确认的实选项，切换后再次核对。`zr_language_read_native` 保留实选项和列表标识。需要原始名称与方向时用 `zr_language_read_names` 一次读全。外部设定可能变化后，先用 `zr_language_forget` 使旧选择失效，再读取。`zr_choose_words` 只负责匹配新增文案。设置页、字体和原生菜单仍需机身适配器。见[语言复核](zr-language-review.md)。

### 全高读出时的分块与内存

[分块实现](../dev/c200/integrated/zr_stream.inc)可以按偶数宽度、两行一块向前处理。每个色度样本只取同一块内的 2×2 像素。行首、列起点、宽度和前一块的结束位置必须对齐。输出不会补行或补列。需要双增益且输入和主片等大时，`zr_movie_tile` 只在对应两行的四个 Bayer 分组都已融合后才接收色彩输入。若图像还需缩放，所有读出必须先合并完成。上游 ISP 仍须自行保证去马赛克、滤波边界和白平衡正确。

以 [6048×4032 的 FX 照片尺寸](https://onlinemanual.nikonimglib.com/zr/en/18-01.html)作为全高视频目标来估算，未证实录像可用此读出。假设每帧 24,385,536 像素，选择默认整数输出，双路读出和融合结果均以 16 位承载，输入 RGB 为三个 32 位 Q20 值，输出为三个 16 位存储平面的 4:2:0 采样。

| 每帧进入或离开本库的数据 | 字节 |
| --- | ---: |
| 两路增益输入 | 97,542,144 |
| 融合平面 | 48,771,072 |
| 线性 RGB | 292,626,432 |
| 10 位 4:2:0 平面 | 73,156,608 |
| 四项合计 | 512,096,256 |

`zr_movie_estimate` 按正有理帧率向上取整。24 帧/秒对应 12,290,310,144 字节/秒，24000/1001 帧/秒对应 12,278,032,112 字节/秒。这些数字只表示接口数据量，没有计入 ISP 内部读写、对齐、缓存复用和编码。不能换算为实测总线需求或存储卡写速。

两行全宽色彩输入输出为 181,440 字节，含 145,152 字节线性数据及 36,288 字节 Y、Cb、Cr。改用 64×2 块时单次为 1,920 字节，每对行由 94 个完整块和最后 32×2 一块组成。单次缓冲量减少约 98.94%，整帧数据量不变。增益融合时每次半行的两路输入和一路输出另计 18,144 字节。使用 [Q16](zr-dual-gain.md) 时该组为 24,192 字节。上述数字不保证机内能维持目标帧率。

AArch64 的 `zr_control` 大小为 2,232 字节，`zr_model10_writer` 另占 72 字节。选择 Bayer 入口时使用含打包状态的 2,848 字节 `zr_bayer10_writer`。使用等比例缩小入口的 `zr_scale10_writer` 占 4,520 字节，另需四行输入和每个输出列 40 字节。`-O2 -fstack-usage` 报告的最大单函数栈帧为 LLVM 464 字节、Apple 432 字节，不包括被调用者或外部驱动。语言列表另用 24 字节的存储描述、64 字节的结果结构和调用方提供的两块缓冲区。需要名称时使用 48 字节的存储描述、80 字节的结果和四块缓冲区。主片核对另需 72 字节状态和每次 80 字节的读数。没有测量整机峰值。

## 只编译和核对

从包含 `dev` 的目录执行。需要 Clang、LLVM 的归档和符号工具以及 LLD。使用新的输出目录，可通过 `OUT` 指定路径。此[构建文件](../dev/c200/integrated/build.mk)没有安装或执行目标。

```sh
make -f dev/c200/integrated/build.mk OUT=build/zr-integrated
llvm-ar t build/zr-integrated/libzr_c200_features.a
llvm-readelf -h build/zr-integrated/combined.o
llvm-nm --undefined-only build/zr-integrated/combined.o
```

LLVM Clang 23.1.8 和 Apple Clang 21 均通过 C11 接口检查与 C++17 交叉编译。十个目标文件包含 78 个公开接口，合并后的 ELF 类型为 REL，无未解析符号。源码中有 327 处编译期断言。两套编译器各检出 48 个单独修改的语言副本中的错误，之前各阶段另有 450 项记录。新接口通过了 Clang 静态分析和所选 clang-tidy 检查。与 `4afb655` 对比，只有 `zr_text.o` 变化。接口保留版本 3，旧版第 3 版调用仍能链接新库。新接口 `zr_language_read_names` 需要当前库。每套工具链核对 13 组头文件和库的 169 种组合。没有运行目标文件。

## 真机验证顺序

1. 确认授权的主程序和同来源机身输入。先在一次冷启动中进入原生设定菜单，往返相邻条目，两次读到 C 2.00 并返回。之后逐项核对可用语言和录制模式。
2. 在同一次录制中取得卡内主片、相机设置回读和机内回放。验证 Main 10、实际位深、动态帧和黑灰白、彩色样本，区分 S-Log3、Log3G10 和仅更改标签。详见[主片测量边界](https://github.com/tonyxiahua/ZR-XLAB/blob/c1dddbeadd39707730baa0c829ef914b2bfc744c/research/c200/docs/zr-h265-record.md)。
3. 使用获授权的实机集成环境，在同次开机中确认两次独立传输和接收文件一致。覆盖拒收、断连、换卡、写入失败、重新进入回放、关机和冷启动。验证录制、预拍和分享不能同时占用介质。
4. [公开 SDK](https://sdk.nikonimaging.com/apply/)和[厂商版本说明](https://sdk.nikonimaging.com/information/en/)覆盖遥控与 NEF 开发。本次没有找到适用于本机起始版本的第三方机内构建、签名或恢复流程。需由获授权的渠道验证目标机型、版本适用性、完整性、升级和故障恢复。普通更新依赖原生菜单，无法据此推断无法启动时可恢复。原厂文件的使用范围见[尼康协议](https://downloadcenter.nikonimglib.com/zh-cn/fw/ex_agreement.html)。
