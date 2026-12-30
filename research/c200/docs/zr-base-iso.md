# ZR C 2.00 基础 ISO 切换和锁定

2026-12-29 UTC · [接口](../dev/c200/integrated/zr_iso.h) · [控制流程](../dev/c200/integrated/zr_iso.cpp) · [录像接入](../dev/c200/integrated/zr_control.cpp) · [核对记录](../dev/c200/airdrop/verification.json)

**仍缺可启动的 MAIN 和同源机身输入，没有可刷写固件。** 本次在独立库中加入低档、高档、切换并锁定、显式解锁和录制期间检查。没有绑定设备，也没有取得 ZR 上的锁定回执。原生菜单和全部原厂语言仍是首批启动验证项。见 [MAIN 与分享](zr-airdrop-main.md)和[菜单与主片](zr-menu-main10.md)。

## 工作 ISO 不能证明基础档

| 模式 | 能从公开材料确认的事实 | 检查方式 |
| --- | --- | --- |
| R3D NE，低基础档 | 基础 ISO 800，工作 ISO 200–3200 | 要求直接读到低档，工作值若存在，另查上下界。 |
| R3D NE，高基础档 | 基础 ISO 6400，工作 ISO 1600–25600 | 同样需要独立档位信息。1600–3200 落在两档范围内。 |
| H.265 10 位 Log3G10 | 最高感光度设置允许 1600–25600。M 模式工作值最低 Lo 2.0。 | 不内置 800 与 6400 档位，要求当前格式有自己的双档、活动档及锁定回读。 |

依据[尼康 RAW 录像手册](https://onlinemanual.nikonimglib.com/zr/en/19-12.html)、[感光度设置](https://onlinemanual.nikonimglib.com/zr/en/09-04-08.html)与[C 2.00 的 H.265 说明](https://onlinemanual.nikonimglib.com/zr/en/80-04.html)。RAW 的工作 ISO 可写入元数据，改变预览或代理的表现。范围判断只排除矛盾，不代表范围内每个整数都能设置。没有工作值时，仅依据独立的基础档回读。

再次核对了[五条既有的公开素材记录](https://github.com/tonyxiahua/ZR-XLAB/blob/71a27722586e8b6fb9ae3e72798e99a60c90ec1a/research/c200/checks/iso.json)。三条 C 2.00 的 ISO 与 ISO2 均为 800，出现 6400 的样本属于 C 1.00。五条均缺直接基础档和锁定信息，不能用来证明 C 2.00 切档或同次曝光双增益。

[OpenZCine 的 ZR 页面](https://github.com/erik-sutton95/OpenZCine/blob/a5be7f8eff83430d82ad880b2c4fe8ba0481948f/handbook/src/content/docs/devices/zr/index.md#L6-L15)没有记录所用的固件版本。[设置表](https://github.com/erik-sutton95/OpenZCine/blob/a5be7f8eff83430d82ad880b2c4fe8ba0481948f/handbook/src/content/docs/devices/zr/settings.md#L11-L35)里的旧链接可沿[包依赖](https://github.com/erik-sutton95/OpenZCine/blob/a5be7f8eff83430d82ad880b2c4fe8ba0481948f/Package.swift#L28)追到 [OpenCine 的选项逻辑](https://github.com/erik-sutton95/OpenCine/blob/eb302d290a2f49c6a878e988350ad5c50cf1c9a8/Sources/OpenCineNikon/ISOPickerPolicy.swift#L106-L153)。该应用在 R3D NE 中区分两档，其他编码可显示两个标记。[格式选择](https://github.com/erik-sutton95/OpenZCine/blob/a5be7f8eff83430d82ad880b2c4fe8ba0481948f/handbook/src/content/docs/devices/zr/modes.md#L29-L36)也区分编码名称和位深。应用的刻度、按钮禁用或写入回执都不能证明传感器锁定。这里只借鉴判断方法，没有导入第三方实现或下发设备指令。

## 同一个工作 ISO 下怎样区分两档

[尼康 ZR 下载中心](https://downloadcenter.nikonimglib.com/en/products/659/ZR.html)分别列出了 R3D NE 和 Log3G10 色调模式的曝光参考。[R3D NE 参考表](https://download.nikonimglib.com/archive8/IHtAa00lfHqq07NSpG148DuUnD12/R3D_NE_datasheet_for_Zebra_pattern_En(Dk)02.pdf)第 1、2 页各有 25 行。两页都有 1600、1800、2000、2200、2500、2800、3200 这七个工作 ISO。在这七处，同一工作 ISO 的高光建议阈值随基础档不同而变。表中灰卡基准为 18%，开启监看变换时采用原厂 REC.709。第 3 页还说明 R3D 的亮度信息表现。阈值是显示建议，不能从中读取硬件锁状态或推导 H.265 主片像素值。

[控制检查](../dev/c200/integrated/zr_iso_contract.inc)对七点逐一核对两个方向。每次保持工作 ISO 一致，允许独立确认切档后再锁定。再用基础档不变的读数作反例，要求操作在锁定前停止。十四组双向对照都是编译期算例。能否保持工作 ISO、是否支持锁定仍须直接观察。

**注意菜单版本。** [尼康说明](https://onlinemanual.nikonimglib.com/zr/en/80-01.html)注明指南正文基于 C 1.10。[旧版 g16](https://onlinemanual.nikonimglib.com/zr/en/09-05-91.html)为斑马纹。[C 2.00 更新说明](https://downloadcenter.nikonimglib.com/en/download/fw/611.html)明确部分项已重新编号，新增 [g12 简易曝光补偿](https://onlinemanual.nikonimglib.com/zr/en/80-09.html)。[C 2.00 的 g16](https://onlinemanual.nikonimglib.com/zr/en/80-05.html)为 3D LUT 设置。切勿按旧编号或假定所有条目顺延一位来操作。应按屏幕实际名称与版本逐项核实。[b4 简易 ISO](https://onlinemanual.nikonimglib.com/zr/en/80-07.html)针对照片模式，不提供视频基础档锁定。

## 控制和录像的衔接

1. 适配层从一个一致的模式状态获取编码、格式、代次、序号、当前档、两档范围、锁状态和能力标志。换机、重启或更改模式、编码、色调、格式时更换代次。读数序号在同一控制器生命期中递增。禁止为缓存数据补发新号。
2. 仅空闲且待机时允许 `zr_iso_change`。选择并锁定会先检查两步能力。已锁在另一个档时，返回需显式解锁。未提供锁机制的模式如可独立选档，只能报告选档。锁状态未知时拒绝操作。控制库不改工作 ISO 或自动 ISO。
3. 实际适配器须在应用单步操作前原子核对原状态，并有超时限制。每一步都要取得更新读数。一次调用至多两次操作、三次读取。切档确认后若锁定失败，保留已确认步骤并报告未确认，不自动重试、解锁或回滚。失败后重新读机身。
4. 明确要求低档或高档的录像在开录前需新的待机锁定读数，每帧需新的录制中锁定读数。两者必须与请求的代次、格式和路径相符。重复序号、丢锁或状态漂移会让录像控制转入收尾。用户选择 `ZR_BASE_KEEP` 时，不要求双档或锁能力，也不宣称档位受控。
5. 同次曝光双增益另走[双读出融合](../dev/c200/integrated/zr_gain.cpp)。这需要同一曝光事件的两路原始采样、对齐及分模式标定。换一次基础档不会产生这两路信号。

## 验证边界

[双增益分数精度改动](zr-dual-gain.md)将控制接口升级至版本 3。`zr_video_request`、`zr_observed` 和 `zr_control` 布局已变化，所有使用方必须配套重编。两套编译器对这三个结构的 AArch64 布局一致，依次为 32、96 和 2,232 字节。一条基础档读数占 56 字节。

[静态检查](../dev/c200/integrated/zr_iso_contract.inc)覆盖范围边界、锁冲突、首次及二次回读中断、缺失能力和录制互斥。[录像检查](../dev/c200/integrated/zr_contract.inc)覆盖跨格式、过期和丢锁。另在临时副本各改一个条件，[清单](../dev/c200/airdrop/verification.json)记录原文与替换文本。两套编译器对 14 种改动共 28 次均由静态断言拒绝。未运行客体、相机程序或设备适配器。

获得可用环境后，先在同一进程冷启动实测原生菜单和 C 2.00 版本页。再按格式分别核对可选项与真实档位。优先在 R3D NE 的重叠区保持同一工作 ISO，比较低、高档真实回读与同场原片。H.265 10 位需要独立的能力证据、卡内主片和机内回放。无法确认直接档位时只保留原厂路径。
