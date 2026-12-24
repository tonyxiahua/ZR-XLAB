# Nikon ZR C 2.00　MAIN 和八项菜单资源的来源

2026-12-23 本机复核 · `zr-input-origins` · 无实体机、无实体卡

**本机没有进入尼康原生菜单。** 在空目录中从四个公开仓库重做了来源分析，结果与本机缓存生成的 JSON 逐字节一致。现有源码足够核对文件身份、菜单选项、封装和部分固定内容。仍缺一份独立可执行的 C 2.00 MAIN，以及同机身的配套资料。本次原厂应用启动 0 次，实际相机画面 0 帧。

## 1　主程序从哪里来

| 文件 | 字节数 | 证据和用途 |
|---|---:|---|
| `ZR__0200.bin` | 118,069,856 | [尼康 C 2.00 更新件](https://downloadcenter.nikonimglib.com/zh-cn/download/fw/611.html)。只读核对了下载目录里的原件，完整 SHA-256 符合旧工程记录。显式把它交给主程序检查时，返回 `official_update`，启动停在预检。 |
| `eg2210_0200i0.b` | 89,067,221 | [旧工程记录的 MAIN](https://github.com/tonyxiahua/ZR-XLAB/blob/f80ad885131dbbaabd9d6292f7b83b951af68157/docs/zr-qemu-c200-inputs.md#L30-L35) 已是作者在本地另行准备的明文主程序。[输入清单](https://github.com/tonyxiahua/ZR-XLAB/blob/f80ad885131dbbaabd9d6292f7b83b951af68157/docs/zr-qemu-c200-inputs.md#L114-L128)把它列在 Git 忽略的 `payloads/official-2.00/`。与 [zr-gui 的 MAIN 要求](https://github.com/kaconAh/zr-gui/blob/fb2815b6c8a584e8e0d8a00fe18af24964ebd915/docs/firmware-files.md#L5-L14)逐字符核对，两者完整 SHA-256 相同。本机没找到该文件。 |

[旧启动器](https://github.com/tonyxiahua/ZR-XLAB/blob/f80ad885131dbbaabd9d6292f7b83b951af68157/tools/zr_qemu_session.py#L309-L346)把单独传入的 MAIN 交给 `-kernel`，再按清单挑选八项。[zr-gui 的准备程序](https://github.com/kaconAh/zr-gui/blob/fb2815b6c8a584e8e0d8a00fe18af24964ebd915/tools/prepare_firmware.py#L141-L166)也先校验用户提供的 MAIN，把原路径记入 `launch.json`。只复制它的输出目录，仍可能缺主程序。旧项目将 MAIN 的来源记为作者本地准备的原厂载荷。现有证据能分别确认两份文件的身份声明，不能独立复验这两份文件之间的生成过程。

[ZR-XLAB](https://github.com/tonyxiahua/ZR-XLAB) 和[上游](https://github.com/fordevelopment6386-star/zr-opengate)本次查询都指向 `f80ad885`，只算一套历史。复查其三个公开提交，每个有 156 个文件，最大 Git 文件对象 98,391 字节。没有查到完整 MAIN、旧八项文件集、原始回执、原图或对应发行包。[尼康开源组件](https://imaging.nikon.com/imaging/oss/en/download/ZR_v2.00.html)、[官方 SDK](https://sdk.nikonimaging.com/information/en/)和公开的模拟器资料里也未找到从官方更新件直接启动这个菜单的授权发行方式。没有尝试绕过加密、导出机身内存或改动固件。

## 2　当年八项是怎样凑齐的

[旧清单](https://github.com/tonyxiahua/ZR-XLAB/blob/f80ad885131dbbaabd9d6292f7b83b951af68157/docs/zr-qemu-c200-inputs.md#L114-L128)最初已具备 MAIN、默认设置 `09` 和一份 5,120 字节的登记表。登记表用于检查项目和长度，不提供参数内容。[后续记录](https://github.com/tonyxiahua/ZR-XLAB/blob/f80ad885131dbbaabd9d6292f7b83b951af68157/notes/sessions/2026-11-29-c3-and-d1-qemu-boot.md#L22-L32)称作者核过三份相机采集资料，随后封装十二项。这是历史自述。未拿到原始数据及同次会话的完整校验清单。

- [资源声明](https://github.com/tonyxiahua/ZR-XLAB/blob/f80ad885131dbbaabd9d6292f7b83b951af68157/tools/zr_c200_resources.py#L34-L47)和[独立测试](https://github.com/tonyxiahua/ZR-XLAB/blob/f80ad885131dbbaabd9d6292f7b83b951af68157/tests/test_zr_c200_resources.py#L88-L105)一致。A 组 `c200-pack-a` 共 5,505,024 字节，提供 `0A 0B 13 43 50 56 5A 62 64` 九项，菜单取其中七项。B 组 `c200-seq-0c` 共 3,145,728 字节，只提供 `0C 0D`。
- [旧封装命令](https://github.com/tonyxiahua/ZR-XLAB/blob/f80ad885131dbbaabd9d6292f7b83b951af68157/tools/zr_c200_resources.py#L307-L340)一次做齐十二项，要求两组资料和默认 `09`。[菜单配置](https://github.com/tonyxiahua/ZR-XLAB/blob/f80ad885131dbbaabd9d6292f7b83b951af68157/tools/zr_mcu_peer.py#L55)和[版本页记录](https://github.com/tonyxiahua/ZR-XLAB/blob/f80ad885131dbbaabd9d6292f7b83b951af68157/notes/sessions/2026-11-29-d2-5-firmware-version-page.md#L13-L24)只选 **MAIN 默认项加 A 组七项**。已有七个封装成品时，重试菜单不需要先补齐 B 组。
- [原作者的取景记录](https://github.com/tonyxiahua/ZR-XLAB/blob/f80ad885131dbbaabd9d6292f7b83b951af68157/notes/sessions/2026-11-29-d2-4-shooting-ui.md#L21-L41)写到，使用原始内屏默认设置后能点亮内屏。十二项切换到八项同时去除了 `0A 0B 0C 0D`，无法单独断言 `0C` 阻碍开机。旧版视频配置另含 `0C`。

## 3　逐项对照

下表为字节数。“机身内容”按[现版准备工具](https://github.com/kaconAh/zr-gui/blob/fb2815b6c8a584e8e0d8a00fe18af24964ebd915/tools/prepare_firmware.py#L88-L112)声明的有效部分计算，已准备文件仍须完整，不能只提交较短的内容片段。所有编号均为十六进制。

| 项 | 旧来源 | 旧内容 | 最终加载 | 现版机身内容 | 现版如何组成 |
|---|---|---:|---:|---:|---|
| 09 | MAIN | 131,068 | 131,072 | 0 | MAIN 默认设置加四字节结束标记。内屏条件和历史摘要另验。 |
| 13 | A | 131,068 | 131,072 | 131,068 | `resource-13.bin`，参数组。 |
| 43 | A | 256 | 256 | 256 | `resource-43.bin`，静态姿态参数。实时三轴应答是另一层。 |
| 50 | A | 86,016 | 131,072 | 0 | 公开固定模板，含两个 `ENDM`。 |
| 56 | A | 786,428 | 786,432 | 282,620 | `resource-56.bin`，新版另有 503,808 个零字节及结束标记。 |
| 5A | A | 815,104 | 917,504 | 815,104 | `resource-5a.bin`，另有固定尾部。 |
| 62 | A | 1,462,272 | 2,097,152 | 0 | 公开固定模板，含两个 `ENDM`。 |
| 64 | A | 1,265,664 | 1,310,720 | 1,265,664 | `device-parameters.bin` 加 `resource-64.bin` 的 45,056 字节固定尾部。 |

八项合计 **5,505,280** 字节。旧机身内容合计 4,546,808 字节。现版八项兼容路线由 2,494,712 字节机身内容、131,068 字节 MAIN 内容和 2,879,500 字节固定内容组成。差额 2,052,096 字节来自 `50、62` 两个整段和 `56` 的差异。A 组包和八项加载总长只差 256 字节，两者的内容组成与排列不同。

- 五个机身段共十对相对间距，十对一致。加 `0C` 后十五对也一致。绝对起点全部不同。四项有效长度相同，`56` 缩短。起点、间距、长度都无法单独证明内容相同。
- 用原版 `frame_flash_item` 重新封装 **公开模板** 的 `50、62` 内容，两份成品均与现版常量逐字节一致。若换成等长全零内容，各差四个字节。三次公开提交中均未命中这两项的整项和内容 SHA-256，也未命中 `64` 固定尾部摘要。相同检索能命中原厂包、MAIN、`09` 的摘要。旧实物是否相同仍待验。
- [更早一次十二项启动](https://github.com/tonyxiahua/ZR-XLAB/blob/f80ad885131dbbaabd9d6292f7b83b951af68157/notes/sessions/2026-11-29-d2-0-diagnosis.md#L35-L38)报告在虚拟 0.77 秒时，`56 62 64` 与加载片段一致，`43 50` 读回全零，`09 13 5A` 有变化。这只反映该次内存状态。不能据此把 `43` 等文件填零或移除。

## 4　Z8 作者解决了什么

[NikonFirmwarePatch 的 10 月 19 日记录](https://github.com/XinmiaoZhao/NikonFirmwarePatch/blob/ebc9790b6336cb1b9b948fa7b30b50f8516c3d1d/docs/validation-summary.json#L284-L385)列出原版和三种改动组合。四次各自提供 Z8 MAIN，共用一套合成输入，另有虚拟卡。每次菜单就绪、向下、向上三个阶段的图像摘要各不相同，同一阶段跨四次一致。本次核对的是作者的 JSON，未复跑 Z8 固件，也没有拿到当时的完整板级版本和原始截图。

[WonderLantern 的 Z8 说明](https://github.com/WonderLantern/z8-qemu/blob/c24e33460ab311b8b120b19ba25f532ccef1b391/docs/firmware.md#L9-L16)和[合成工具](https://github.com/WonderLantern/z8-qemu/blob/c24e33460ab311b8b120b19ba25f532ccef1b391/tools/rom_inputs.py)把这些输入定位为设备模型假设。检查六个公开修订，发现两版生成器，各在新目录中运行两次，得到稳定的 11 项和 12 项。与 ZR 的十项布局比较，起点和长度同时匹配的均为零，重叠分别为 16 和 18 字节。未把 Z8 数据喂给 ZR。

[旧 zr-qemu 的公开配置](https://github.com/WonderLantern/zr-qemu/blob/a188b3726b91eab6ae7ea217d0550f62887d10cf/docs/zr-inputs.md#L8-L32)针对 C 1.11，使用过来自旧版本的机身资料。现版 [zr-gui](https://github.com/kaconAh/zr-gui/blob/fb2815b6c8a584e8e0d8a00fe18af24964ebd915/docs/firmware-files.md#L5-L14)明确要求另备 C 2.00 MAIN，以及同一台机身的 256 MiB 资料。本文的五项输入路线使用已经准备好的完整文件，保留旧八项布局。**五项是兼容实验的输入要求，既未证明五项足够，也未证明每一项都必需。** 原前端的十项配置仍使用六个机身来源，额外一项为 `0C`。

## 5　现在可以运行的检查

以下命令在本机项目根目录运行。工作区还有同内容的 `outputs/ZR-菜单响应.command`。默认使用现版已准备文件，选旧档时将格式选项放在第一位。没有找到配套文件时返回 2。三种输入互斥，不混用不同来源的机身数据。

```sh
dev/c200/origins/launch.command --verify
dev/c200/origins/launch.command --audit
dev/c200/origins/launch.command --public
dev/c200/origins/launch.command
dev/c200/origins/launch.command --old
dev/c200/origins/launch.command --default09
```

- `--verify` 只核对本次七份匿名记录。`--audit` 在原项目用本机固定历史缓存重做来源分析。`--public` 联网从四个固定仓库取公开源码到新临时目录，断开 Git 取件后运行同一分析，并与本次报告摘要比对。没有相机输入，不能开机。
- 默认的现版兼容检查读取 `../zr-gui/firmware`。也可附加 `--folder` 指定已准备目录、`--main` 指定已获授权的独立主程序。搬迁过的 `launch.json` 只有完整匹配公开工具的标准参数时才会用于查找同目录文件名。拒绝把旧清单中的外部路径、卡和命令带入模拟器。
- `--old` 使用 `build/c200-roms` 中的历史清单和八个已封装成品。`--default09` 仅用于有清单及七个成品、缺少 `09` 的旧档。此时从验证过的 MAIN 临时取得默认设置，核对内屏选项、旧笔记摘要及已有清单声明。遇到现存的 `09`、摘要不符或任一机身文件缺失时停止，不覆盖或修补。旧笔记的摘要覆盖内容段还是整项，要等取得真实 MAIN 才有实证。
- 只想核对已准备目录时，用 `dev/c200/d25/launch.command --tx-first --prepared --check`，旧八项去掉 `--prepared`，旧七项改为 `--default09`。`--stage-only` 仅在隔离目录检查启动参数。

### 菜单验收与本次结果

[菜单导航](../dev/c200/d25/navigation.py)在[八项启动入口](../dev/c200/d25/run.py)中增加 `--menu-check`。默认的顺序和姿态应答仍是[此前重建的假设](zr-d25-boot.md)。不加载 `0C`，不连接实体卡。先检查四核、八项加载器、内屏扫描及双向通信。只在确认取景或已有菜单时继续。进入设定列表后移动到相邻行并返回，不进入设置项，不触发确认、录制或快门。

原行、相邻行、返回后各要两次稳定读取。同进程中扫描和合成计数必须推进，按键后画面必须变化，返回后原行及其文字区域必须相同。整屏有无变化另记。退出前还须核对加载器和未知外设日志。`responsive_menu_confirmed` 只代表这个早期检查通过。用相同输入配合 `dev/c200/d25/launch.command --tx-first --run` 才验两次 C 2.00 读数与返回原行。现版加 `--prepared`，旧七项加 `--default09`。

本次三条原生入口及手动选择原厂包的反例都在预检返回 2，没创建固件进程。另跑的五次 QEMU 自写程序对照核实了控制器收发顺序。复查了七个公开姿态修订、45 个共同设置和三张公开界面示例。旧版记录中的 550 帧及 553 次计数没有在本机重现。项目回归 946 项、52 个子测试通过，4 项旧 Lima 检查跳过。自动测试用小型文件和模拟状态检查缺件、画面响应、日志及退出处理。

当前仍需可直接运行的授权 C 2.00 MAIN 及匹配的已准备资料。先用同一进程完成菜单与版本验收，再固定其他变量验证 `0C`。语言、重启保持、机内 S-Log3、Log3G10 色彩和 3∶2 Open Gate 的录放均待验证。
