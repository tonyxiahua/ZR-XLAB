# Nikon ZR C 2.00　MAIN 的公开来源与模拟器装载实测

2026-12-24 · macOS / Apple Silicon · 本地实验记录

**原生菜单仍未启动。** 模拟器能装入与 MAIN 同样长的自写程序。现在缺的是可获授权运行的独立主程序。现有 `ZR__0200.bin` 是原厂更新件，不能通过 MAIN 的身份核对。未连接相机、读取机身参数、写卡、刷机或生成可安装固件。

## 两个作者的输入从哪里开始

| 时间 | 可核实的事实 | 证据边界 |
| --- | --- | --- |
| 11 月 27 日 | [原作者在 zr-qemu 上公开回复](https://github.com/WonderLantern/zr-qemu/issues/1#issuecomment-7230221427)，当时没有提供运行文件。 | 评论时间可校验，不能据此推断当日是否持有文件。 |
| 标注 11 月 28 日的会话 | 结果段已经出现 `eg2210_0200i0.b` 和 89,067,221 字节。此前七篇会话未出现后来的完整指纹。见[逐条时间线](zr-before-nov29.md)。 | 笔记标注 12 月 5 日转换。保留下来的三次提交均在 12 月 7 日。无法独立核定原始文件形成时间。 |
| 11 月 29 日 | [输入清单](https://github.com/tonyxiahua/ZR-XLAB/blob/f80ad885131dbbaabd9d6292f7b83b951af68157/docs/zr-qemu-c200-inputs.md#L114-L128)记为本机已有、Git 忽略。[早期启动记录](https://github.com/tonyxiahua/ZR-XLAB/blob/f80ad885131dbbaabd9d6292f7b83b951af68157/notes/sessions/2026-11-29-option-a-step1-step2.md#L9-L16)用已有 MAIN 与默认 09。[版本页记录](https://github.com/tonyxiahua/ZR-XLAB/blob/f80ad885131dbbaabd9d6292f7b83b951af68157/notes/sessions/2026-11-29-d2-5-firmware-version-page.md#L13-L28)属于作者的后续实验。 | 三个提交都早于 `zr-gui` 的公开改动。不能把后者的准备脚本当作旧项目 11 月的来源。 |
| 12 月 15 日 | `zr-gui` 可追溯的前 12 次提交属于上游。第 13 次[提交中的输入说明](https://github.com/kaconAh/zr-gui/blob/4fe4c789905744196f6d0845e966e6e23e1db326/docs/firmware-files.md#L5-L28)首次同时出现 `main-c200.bin` 示例名和完整指纹。第 14 次仍相同。全部 14 个文件树均未命中 `eg2210_0200i0.b` 或 `ZR__0200.bin` 这两个字面文件名。 | 两个项目对独立文件的要求一致。没有证据证明两位作者互传文件、共用了某个下载地址或采用相同的私下准备步骤。 |
| 12 月 19 日 | 同一账号另有[界面预览仓库](https://github.com/kaconAh/zr-ui-preview-7c2a)。12 个修订的主页面都有本地菜单切换与绘制函数，未命中所核对的模拟器、WebAssembly、外部脚本或远端请求标志。 | 不能把网页菜单当作原生程序或在线运行入口。仅查看公开源文件，没有连接任何未列明的服务。 |

[原项目身份表](https://github.com/tonyxiahua/ZR-XLAB/blob/f80ad885131dbbaabd9d6292f7b83b951af68157/docs/zr-qemu-c200-inputs.md#L30-L35)与 [zr-gui 的输入说明](https://github.com/kaconAh/zr-gui/blob/fb2815b6c8a584e8e0d8a00fe18af24964ebd915/docs/firmware-files.md#L5-L38)指定同一份 89,067,221 字节文件。`zr-gui` 的[准备程序](https://github.com/kaconAh/zr-gui/blob/fb2815b6c8a584e8e0d8a00fe18af24964ebd915/tools/prepare_firmware.py#L141-L166)先读既有文件并检查长度和整文件 SHA-256，再处理另一份机身输入，生成十个资源文件、色条和启动记录。[原版前端](https://github.com/kaconAh/zr-gui/blob/fb2815b6c8a584e8e0d8a00fe18af24964ebd915/zrui/server.py#L626-L632)最终使用文件路径。单独迁移 `firmware/` 可能遗失原路径指向的程序。改名不能改变文件身份。

## 本轮实际检查了哪些地方

| 公开快照 | 提交 | 去重后的文件对象 | 最大单个对象（字节） | 匹配 MAIN 长度 / 常规 Git LFS 指针 / 子模块 |
| --- | ---: | ---: | ---: | ---: |
| `kaconAh/zr-gui` · `fb2815b` | 14 | 507 | 6,500,384 | 0 / 0 / 0 |
| `tonyxiahua/ZR-XLAB` · `f80ad88` | 3 | 158 | 98,391 | 0 / 0 / 0 |
| `kaconAh/zr-ui-preview-7c2a` · `accece9` | 12 | 14 | 102,070 | 0 / 0 / 0 |

- [历史核对程序](../dev/c200/main_source/publication.py)按固定公开提交枚举可达文件树，检查缺失对象、对象长度、文件模式及常规 LFS 指针。它不访问网络，不查已删除或不可达对象。ZR-XLAB 部分仅用对象元数据和小文件指针检查。结论限定于保留的历史。
- 查验当天，[zr-gui](https://github.com/kaconAh/zr-gui/releases)、[ZR-XLAB](https://github.com/tonyxiahua/ZR-XLAB/releases) 和 [zr-qemu](https://github.com/WonderLantern/zr-qemu/releases) 均没有公开发行附件。GitHub 公开构建产物也都是 0。上游虽有 13 条构建运行记录，没有可核验的 MAIN 附件。
- 下载目录和项目工作树按文件长度与指纹复查。补查隐藏构建目录、本机 `ZR.app`、项目 ZIP 中央目录和 Drive 名称。23 个项目 ZIP 共 1,700 个文件条目，最大解压长度 8,238,765 字节，没有相符长度、两个目标名称或 `launch.json`。`ZR.app` 仅 5 个文件，共 278,715 字节。Drive 项目名和目标文件名没有命中。未遍历私人盘的文件内容。
- [厂商更新中心](https://downloadcenter.nikonimglib.com/zh-cn/download/fw/611.html)提供相机用更新件。本机的 `ZR__0200.bin` 长 118,069,856 字节，检查前后完整指纹相同。[开源披露](https://imaging.nikon.com/imaging/oss/en/download/ZR_v2.00.html)和[开发套件说明](https://sdk.nikonimaging.com/information/en/)中没有找到获授权且能直接加载的 C 2.00 应用或托管模拟器。

## 把缺失输入和加载故障分开验证

新增 [`--load-only`](../dev/c200/main_source/registration.py)。真实入口先校验主程序和输入，再让 QEMU 从暂停状态登记文件，核对完整文件路径、起点、长度、重叠、四核无卡、时钟和空屏后退出。仅读取模拟器元数据。实际 `--menu`、`--version` 和 `--languages` 也会在首次菜单操作前核对同一份装载清单。输入不完整时保持停止。

[独立自测](../dev/c200/main_source/span.py)的文件由 256 字节自写 ARM64 测试头和 89,066,965 字节计数数据组成。最后 5 个字节单独比较。反例只改末尾 1 位，长度、登记位置不变。测试程序和尼康 MAIN 的完整指纹不同，测试不经过相机文件入口。临时文件在测试结束后删除。

| 测试组合 | 正常样本 | 仅改末字节的反例 |
| --- | --- | --- |
| QEMU 直接装载，无其他文件 | 比较抵达末尾 | 未发完成信号 |
| QEMU 直接装载，另有 10 个公开片段 | 比较抵达末尾 | 未发完成信号 |
| zr-gui 进程管理，另有同样的 10 个片段 | 比较抵达末尾，正常关闭 | 未发完成信号，正常关闭 |

十个片段合计 2,879,521 字节，使用本机无卡配置，不含默认 09 或未知机身数据。前端用本地实验的命令构造器和 zr-gui 的进程管理。三组都不强制英语。四个直接装载进程的暂停、运行、停止登记一致。直接装载的虚拟姿态样本预设匹配，检查到末尾会完成两次收发。前端保留默认姿态，检查到末尾会完成一次收发。记录是设备事务计数。六次都没有相机输入，LCD 都是 0 帧。

**可以排除上述两种文件布局下的等长文件截断。** 不能据此判断尼康代码、机身参数或菜单能正常工作。原版约定还需要同机参数。早期 `09` 和本地公开片段路线各自能走到哪里，仍待原程序验证。

## 真正启动与 P0 的结果

11 项输入检查均返回 2。默认、暂存、两种暂停装载、两种菜单、版本和语言共 8 项报告缺少独立 MAIN。显式指定更新件时识别为原厂更新件并拒绝装载。剩下 2 项分别核对下载目录与工作区，都只找到原厂更新件。**尼康程序 0 次，原生 LCD 0 帧，语言列表未观察，未做切换、保持或回切。**

[ZR 官方指南](https://onlinemanual.nikonimglib.com/zr/zh-cn/09-06-04.html)说明可选语言随原销售地变化。[日本尼康](https://nij.nikon.com/support/faq/products/article?articleNo=000060296)将日本国内 ZR 列为起初仅日语，可申请付费变更，具体语言因机型而异，海外版本可能不受理。`zr-gui` 的[语言字段](https://github.com/kaconAh/zr-gui/blob/fb2815b6c8a584e8e0d8a00fe18af24964ebd915/zrui/server.py#L1569-L1578)反映模拟器启动选项。它和 33 份指南都不能确定 ZR 的全部机内语种。

下一项需要厂商允许使用的可加载独立 MAIN，或厂商提供的同版运行环境。完整原版基线还需要配套的同机输入。若厂商提供的是独立系统，按其支持的方式验证。若取得匹配的本地输入，依次检查暂停登记、设定列表相邻行往返、版本页两次确认与返回，再观察语言首屏。P0 的全量验收还需各地区原厂清单或同版本机身完整列表，逐一核对字形、提示、切换、重启保持和切回。

## 复验

复验包解压后可以在没有相机文件、没有网络的情况下执行以下检查。第一行验证归档文件，第二行复核本轮四份记录。实测原始数据保留在 `evidence-main/`。在原工作区该目录为 `build/checks/zr-main-source/evidence/`。

```sh
shasum -a 256 -c SHA256SUMS
python3.12 -I -B dev/c200/main_source/verify.py evidence-main
python3.12 -I -B -m pytest -q tests
```

本机项目根目录已具备编译环境。下列命令分别核对缓存的公开修订、重跑六项等长检查、比对新结果和测试真实输入。缺独立 MAIN 时最后两项预期返回 2。自测不需要相机文件。仅在取得授权输入后进行真实装载或菜单验证。

```sh
.venv/bin/python -I -B dev/c200/main_source/publication.py
dev/c200/five/launch.command --span-test --json > build/checks/zr-main-source/recheck.json
.venv/bin/python -I -B dev/c200/main_source/verify.py build/checks/zr-main-source/evidence --new-test build/checks/zr-main-source/recheck.json
dev/c200/five/launch.command --load-only --only09 --json
dev/c200/five/launch.command --load-only --json
```

离开原工作区时，公开历史核对需要另外提供三个对应版本的本地 Git 仓库，参数为 `--gui`、`--xlab`、`--preview`。重新编译模拟器请参照[保留本机构建](zr-five-model.md#独立复验包中保留本机构建)。复验包没有固件、机身数据、模拟器二进制或可刷写镜像。
