# ZR C 2.00　11 月 28 日第 188 行拿什么作对照

2026-12-26 UTC · [逐行记录和四份清单的提交、摘要](../evidence-reference/references.json) · [上一轮的输入与启动核对](zr-main-provenance.md)

[继续追查 C 1.10 旧名](zr-c110-records.md)核对了 11 月 27 日的两份记录、后来的 Git 提交和尼康三版公开源码包。

**第 188 行对照的是 C 1.10。第 187 行对应 C 1.11。** 两行的结果栏都出现 `eg2210_0200i0.b`。作者标作“独立确认”的对象是**文件名**。这两行无法证明作者有两份独立的 C 2.00 主程序，也无法证明他做过两次完整文件校验。

## 把第 188 行放回表中

按原文第 185 行的两列表头读。[固定快照](https://github.com/tonyxiahua/ZR-XLAB/tree/f80ad885131dbbaabd9d6292f7b83b951af68157)中，标作 11 月 28 日的六份会话笔记中，只有一份出现该目标全名。三次保留提交中的这份笔记指向同一个 Git 文件对象 `ca56286f3f878f019b9036406e1b6c291e350363`。下表仅归纳版本和文件身份信息。

| 行 | 检查栏所指版本 | 结果栏能核对的内容 |
| --- | --- | --- |
| 187 | C 1.11、C 2.00 | 两个版本的文件名，其中包括目标全名。 |
| 188 | C 1.10、C 2.00 | C 1.10 的名称在两栏各出现一次。目标全名在结果栏再现，作者明确写了 `2.00 name confirmed`。 |
| 189 | C 1.10、C 1.11 | 这一行涉及两个旧版本，没有 C 2.00 的目标全名。 |

第 188、189 行都注明 `Same tool`。第 131 行末与第 132 行开头连读，作者也说两次推导一致。这里没有证据把两个结果归为两套工具或两位独立提供者。第 187–189 行均没有目标长度 89,067,221，也没有连续 64 位十六进制摘要。目标长度出现在第 133 行，完整 SHA-256 后来列在输入表中。

## 往前查到哪一份清单

按固定修订回溯每个文件路径，取最早可见的提交，再与后来引用的版本逐字节比对。四份文档各自前后一致。日期是 Git 提交时间（UTC），无法确定原作者取得文件的时间，也无法确认哪位作者看过另一份清单。

| 最早可见提交 | 清单 | 证据边界 |
| --- | --- | --- |
| 10 月 13 日 | [zr-qemu 输入说明第 8–28 行](https://github.com/WonderLantern/zr-qemu/blob/ab3c4ca30dd36612c080960d369506d017c465c7/docs/zr-inputs.md#L8-L28) | 主程序指纹对应 C 1.11。第 24 行的 V1.10 指此前采集的机身资料。 |
| 11 月 28 日 | [另一项目清单第 28–49 行](https://github.com/Anasshlaibi/nikon-zr-opengate-lab/blob/d83e1bf6e819de80b7c624d7a7e02d38e79459a1/firmware/original/MANIFEST.json#L28-L49) | 第 32 行为更新包摘要。第 35 行有 C 2.00 MAIN 长度。第 48 行的 MAIN 摘要属于 C 1.11。 |
| 12 月 7 日 | [ZR-XLAB 输入表第 30–35 行](https://github.com/tonyxiahua/ZR-XLAB/blob/ce45e335d2e764b6600d47bb0d9824ee7511c560/docs/zr-qemu-c200-inputs.md#L30-L35) | 两个版本分列。四份材料中首次见到 C 2.00 MAIN 的完整指纹。[第 114–121 行](https://github.com/tonyxiahua/ZR-XLAB/blob/ce45e335d2e764b6600d47bb0d9824ee7511c560/docs/zr-qemu-c200-inputs.md#L114-L121)已将其列为作者本地文件。 |
| 12 月 15 日 | [zr-gui 第 5–19 行](https://github.com/kaconAh/zr-gui/blob/4fe4c789905744196f6d0845e966e6e23e1db326/docs/firmware-files.md#L5-L19) | C 2.00 MAIN 长度和完整摘要与输入表相符。这里使用 `main-c200.bin`。文档提交晚于 11 月记录。 |

[尼康开源目录](https://imaging.nikon.com/imaging/oss/en/index.html)中的 ZR 三版日期依次为 1 月 27 日、3 月 17 日、11 月 24 日。相应页面列的是 GPL 源码。[原厂更新页](https://downloadcenter.nikonimglib.com/zh-cn/download/fw/611.html)给出机身更新包。[SDK 目录](https://sdk.nikonimaging.com/apply/)列出遥控和图像处理开发工具。在这些公开渠道中，尚未核实可直接加载的授权 C 2.00 MAIN 或厂商托管的原生菜单环境。

## 当前启动条件

本轮只用现有系统工具检查文件和文档，未运行自写客体或模拟器。下载目录和项目工作目录各有一处更新包名称，两处均未命中 MAIN 已知名称或长度。检查范围见[本轮记录](../evidence-reference/references.json)。[上次真实入口预检](../evidence-provenance/provenance.json)在创建进程前报告 `main: missing`。没有新发现的可启动输入，仍未进入尼康菜单，也没有可刷写交付件。
