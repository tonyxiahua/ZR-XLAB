# Nikon ZR C 2.00　MAIN 来源、Z8 对照与双文件装载

2026-12-24 · macOS / Apple Silicon

**没有找到可公开复现、获准在模拟器使用的 `eg2210_0200i0.b` 准备方式。** 本机能运行自写程序。ZR 原厂应用启动 0 次，原生菜单 0 帧，没有可安装固件。没有连接机身、写卡或刷写。

## 11 月 28 日留下了什么

[上轮核对](zr-nov28.md)定位到同一条验证记录中的更新件 `ZR__0200.bin` 和结果 `eg2210_0200i0.b`。报告还写了 89,067,221 字节。从 11 月 29 日前的七份笔记里，未核实到后来登记的完整指纹或 8 位以上首尾缩写。笔记能说明作者记载的输入和产出，不能单独证明它们与次日登记件逐字节相同。

11 月 29 日的[输入清单](https://github.com/tonyxiahua/ZR-XLAB/blob/f80ad885131dbbaabd9d6292f7b83b951af68157/docs/zr-qemu-c200-inputs.md#L30-L35)登记了 MAIN 的长度和完整 SHA-256，[存放记录](https://github.com/tonyxiahua/ZR-XLAB/blob/f80ad885131dbbaabd9d6292f7b83b951af68157/docs/zr-qemu-c200-inputs.md#L114-L128)将它列作已有的本地文件。早期 MAIN 加默认 `09` 曾在姿态交互中停住。后来的[版本页实验](https://github.com/tonyxiahua/ZR-XLAB/blob/f80ad885131dbbaabd9d6292f7b83b951af68157/notes/sessions/2026-11-29-d2-5-firmware-version-page.md#L13-L28)已有八项输入。两次实验的条件不同。见[旧记录与本地时序模型的差异](zr-d25-boot.md)。

| 来源 | 本轮能复验的边界 |
| --- | --- |
| [zr-gui 输入约定](https://github.com/kaconAh/zr-gui/blob/fb2815b6c8a584e8e0d8a00fe18af24964ebd915/docs/firmware-files.md#L5-L38) | 要求已存在的独立 MAIN，示例名 `main-c200.bin`。它和旧项目登记的长度、完整指纹相同。准备程序先检查这份文件，再处理机身资料。生成的启动记录仍引用原文件。 |
| [Z8 模拟器的输入约定](https://github.com/WonderLantern/z8-qemu/blob/c24e33460ab311b8b120b19ba25f532ccef1b391/docs/firmware.md#L9-L16) | 这版启动工具需要已存在的 Z8 C 3.11 原厂主程序，长 81,807,709 字节。外设模型未提供 ZR 的程序内容。 |
| [Z8 10 月 19 日验证](https://github.com/XinmiaoZhao/NikonFirmwarePatch/blob/ebc9790b6336cb1b9b948fa7b30b50f8516c3d1d/docs/validation.md#L9-L24)和[10 月 21 日报告](https://github.com/XinmiaoZhao/NikonFirmwarePatch/blob/20d0c4a59d1ec3822291c7e99ead6d983812f865/docs/validation-summary.json) | 两批报告分别记录了更新件、MAIN 和三幅菜单画面的完整指纹。可独立核对各条目是否一致。报告没有给出能供本机运行的 ZR 主程序。 |

## Z8 记录能证明到哪一步

[对照程序](../dev/c200/main_source/menu_reports.py)检查截至 v0.5.2 的 20 次验证摘要变更及 10 个标签。合并后共 21 个提交、20 份不同的 JSON。固定索引和每份文件均核对完整 SHA-256。本机缓存与重新在线读取的汇总一致。所查报告没有命中 ZR 名称标记、两个 MAIN 文件名或已知 ZR 文件指纹。

- 10 月 19 日那批记录在四个修订中重复，10 月 21 日那批在三个修订中重复。按每个案例的更新件、MAIN、三个画面指纹和报告所列的板级与工具版本去重，得到两批各四组。八组里有七对不同的更新件与 MAIN。跨批相同的只有原厂对照组合。
- 每组的就绪、下移、上移画面指纹彼此不同。横向比较，八组在同一个动作时的画面指纹完全相同，尽管涉及七份不同的 MAIN。**画面相同不能确定装入了哪个程序。** 这里复核的是公开报告中的数值，未取得截图或在本机运行 Z8 固件。
- 两批报告登记了相同的工具修订和不同的板级构建。检查 12 个仓库可达的公开提交，找到了工具修订，未找到两次板级提交。范围为九个 WonderLantern 相机 QEMU 项目、zr-gui、NikonFirmwarePatch 的当日分支及 ZR-XLAB 的 main。不涉及已删除的历史。[scope.json](../evidence-input/scope.json) 中的提交集合指纹按去重排序后连续拼接 40 位小写提交号计算。
- [Z8 项目的八次发行](https://github.com/XinmiaoZhao/NikonFirmwarePatch/releases)共有 23 个附件。按公开文件名和标注长度，未命中目标标记或 89,067,221 字节。未下载或展开附件，不能据此判断压缩包内的内容。[ZR 请求 #75](https://github.com/XinmiaoZhao/NikonFirmwarePatch/issues/75)检查时仍开放，零条回复。[厂商更新中心](https://downloadcenter.nikonimglib.com/zh-cn/download/fw/611.html)、[开源组件页](https://imaging.nikon.com/imaging/oss/en/download/ZR_v2.00.html)与[开发套件说明](https://sdk.nikonimaging.com/information/en/)里也未找到可直接用于本次模拟的独立程序或托管环境。

## 本机实际跑了什么

**真实入口。** 下载目录和工作区分别只匹配到原厂更新件。默认预检、两种暂停装载、两种菜单入口和版本页入口均核对到模拟器，均缺独立 MAIN。另行显式指定下载件时识别为 `official_update`。共九项返回 2，均未创建应用虚拟机。下载件长 118,069,856 字节，检查前后完整指纹相同。没有据此判断姿态模型、五项机身资料或语言支持。

**两个上游程序。** 使用未经改动的 zr-gui 准备工具及 Z8 模拟器输入检查，在隔离目录中分别传入四个全零对照。两份按 ZR 的两个示例名称和长度创建，另外两份与更新件和 Z8 主程序分别等长。八次均在 MAIN 身份检查停止，没有进入机身资料处理或启动 QEMU。未向上游工具提供相机文件。

**双文件装载。** [自写 ARM64 测试](../dev/c200/main_source/paired.S)只比较两个数字序列。第一个文件长 89,067,221 字节，含 256 字节自写程序和计数数据。第二个是 131,072 字节的递减序列，占用 `09` 槽，不含尼康显示设置。用正式入口的两种加载清单分别测试，仅加载测试 `09`，以及另外加载十个公开片段。两者都不含 `0C`，均无卡、无网络。每种配置先用独立暂停进程核对正常样本的登记范围，再通过 zr-gui 的进程管理运行四次，按字节统计虚拟 CPU 对 `09` 的读取。表中两种配置结果一致。

| 改动 | 读取 `09` 的次数 | 去重字节 | 完成信号 |
| --- | ---: | ---: | ---: |
| 未改动 | 16,384 | 131,072 | 1 |
| 仅改变测试程序末字节的一位 | 0 | 0 | 0 |
| 仅改变第二个文件首字节的一位 | 1 | 8 | 0 |
| 仅改变第二个文件末字节的一位 | 16,384 | 131,072 | 0 |

两个暂停进程和八个运行进程整套重跑一次，匿名记录相同。另复跑原有六项[等长测试](zr-main-source.md)。正常样本确认两种布局能够同时装入完整长度的测试程序和第二个计数文件。末字节反例说明**读完不能证明检查通过**。所有程序均为自写，画面为零，未验证尼康应用会怎样使用这些区域。

## 修复和复验

旧版 `828cce9` 的独立复验包缺少本机构建时，显式传入错误文件只得到通用运行环境错误。现已在[启动入口](../dev/c200/five/run.py)提前核对 `--main`，明确区分缺件、长度错误、同长度指纹不符和原厂更新件。输入匹配后仍要检查模拟器，暂存时还会复核文件。实测旧包和新入口各四种输入，另用测试文件验证预检期间内容发生变化时会停止。

归档位于[本轮记录](../evidence-input/)。[index.json](../evidence-input/index.json) 和 [menus.json](../evidence-input/menus.json) 记录 Z8 对照，[scope.json](../evidence-input/scope.json) 是公开来源快照，[controls.json](../evidence-input/controls.json) 为上游反例，[clean.json](../evidence-input/clean.json) 为新版和旧版入口比较，[paired.json](../evidence-input/paired.json) 为双文件实验，[retry.json](../evidence-input/retry.json) 为本机真实入口检查。

在本目录的上一级执行。前两行只需 Python 3.12 和已安装的 pytest。第三行可选，联网只读取固定提交的报告 JSON。

```sh
python3.12 -I -B dev/c200/main_source/verify_input.py evidence-input
python3.12 -I -B -m pytest -q tests/test_zr_main_input.py tests/test_zr_five_model.py
python3.12 -I -B dev/c200/main_source/menu_reports.py evidence-input/index.json --online
```

[准备本机模拟器](zr-five-model.md#独立复验包中保留本机构建)后，用 `python3.12 -I -B dev/c200/main_source/paired.py` 重做双文件自测，输出可交给 `verify_input.py` 的 `--new-pair`。上游反例脚本 `dev/c200/main_source/upstream_controls.py` 另需 macOS、Xcode、同级的 zr-gui 仓库和含上述 Z8 公开提交的本地裸仓库 `build/checks/zr-authors/work/z8-qemu.git`。两项自测都不接收相机文件。

已有获准用于模拟器的本地独立程序时，可用 `python3.12 -I -B dev/c200/five/run.py --check --main "$AUTHORIZED_MAIN"` 只读核对。身份通过后先做暂停登记，再分别试早期默认 `09` 与公开片段配置。菜单相邻行往返、版本页连续两次显示 C 2.00 并成功返回后，才能继续[全原厂语言巡检](zr-nov28.md)。原版配置还需配套机身输入。没有可用的授权输入时停在预检。

## 独立重编

为比较不同 MAIN 的运行结果，先固定模拟器。用 `6682552` 的公开文件集、固定修订的 zr-gui 和已复核的 QEMU 10.2.4 源码包进行六次独立构建。每次使用新的工作目录和用户目录。未沿用原来的模拟器程序。

| 构建条件 | 次数 | 本机结果 |
| --- | ---: | --- |
| `6682552` 原构建流程 | 1 | 与工作区已有构建都含 97 处临时构建路径。两者链接的 28 个库相同，代码段长度相差 612 字节。 |
| 统一编译路径和源码时间 | 3 | 临时路径标记降为 0。三个可执行文件等长，完整指纹仍然各不相同。第一轮之后修正了构建报告，后两轮的构建脚本相同。 |
| 再固定生成器顺序 | 2 | 两套临时目录的名称和长度不同。15 份 ARM 生成表逐份一致。两份模拟器均长 13,268,128 字节，逐字节比较通过。 |

最后两次均得到 `f478f486fe4febfdc5b28f303c72dd78a0048746fef3009a0821fa150aba2b05`。**这个指纹属于本机编译的 QEMU**。范围为同一台 Apple Silicon Mac、Apple Clang 21.0.0 与 ld64 27037.1，尚未验证跨机器和跨编译器的一致性。

- [编译脚本](../dev/c200/d25/build.py)只调整 `--order` 配置的构建子进程。用 [Clang 的文件路径映射](https://clang.llvm.org/docs/ClangCommandLineReference.html)统一临时目录前缀，把 [SOURCE_DATE_EPOCH](https://reproducible-builds.org/docs/source-date-epoch/) 设为所用 zr-gui 提交的时间。原普通版 `timed` 没有先发后收选项，现已停止用它的指纹评判 `--order` 构建。
- 在独立目录使用 QEMU 自带的[指令表生成器](https://github.com/qemu/qemu/blob/v10.2.4/scripts/decodetree.py)和 [A32 声明](https://github.com/qemu/qemu/blob/v10.2.4/target/arm/tcg/a32.decode)做七次对照。两次默认输出均为 141,717 字节，逐行排序后相同，原行序不同。使用 [Python 的固定迭代设置](https://docs.python.org/3.12/using/cmdline.html#envvar-PYTHONHASHSEED)，值 1 的三次输出相同，值 2 的两次也各自相同。最终仅对编译子进程设为 1，未更改 Python 全局设置。
- 每个构建分别通过五项通信顺序检查、两次暂停登记和八次双文件测试。只替换报告中的模拟器指纹，就能重现每次双文件结果的完整 JSON。六项真实入口在各次新环境中都停在缺 MAIN 的预检。构建比较与文件指纹见 [rebuild.json](../evidence-input/rebuild.json)。

### 在本机和解压包中复验

在上述[构建步骤](zr-five-model.md#独立复验包中保留本机构建)完成后，可在 macOS 使用[启动器](../dev/c200/main_source/launch.command)。无参数只预检。传入单个文件路径也只做身份和运行条件核对。`--verify-input` 仅复核记录，`--paired-test` 在本机执行自写程序，并独立报告实验是否一致和模拟器指纹是否一致。使用 `--help` 查看其他显式选项。自测不接受外部文件。
