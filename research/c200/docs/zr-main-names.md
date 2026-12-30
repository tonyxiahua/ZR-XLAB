# ZR C 2.00 的 MAIN 文件名从哪里来

2026-12-30 UTC · [逐仓库的提交、命中数与清单摘要](../dev/c200/airdrop/filename-history.json) · [原生菜单核对](zr-menu-continuity.md) · [Wiki、公开索引与复位前检查](zr-boot-registration.md)

**11 月 27 日的记录已预留主程序路径。现有证据不能确定那天作者是否持有 C 2.00 的 MAIN。** 在检查的文件里，有三个名字能与同一份完整摘要对应。11 月 27 日的预留路径和 Zf 图标示例只记录了用途。没有找到可获授权取得主程序的公开入口，也没有把示例文件当作启动输入。

## 笔记日期与提交时间

- [STACK.md 第 3–6 行](https://github.com/tonyxiahua/ZR-XLAB/blob/ce45e335d2e764b6600d47bb0d9824ee7511c560/notes/research/STACK.md#L3-L6)自述研究日期是 11 月 27 日，12 月 5 日整理了目录。[第 137–149 行](https://github.com/tonyxiahua/ZR-XLAB/blob/ce45e335d2e764b6600d47bb0d9824ee7511c560/notes/research/STACK.md#L137-L149)以已具备文件且获准使用为前提，给出 `zr_c200_main.bin`。该文档未列目标的长度或摘要。这是后续导入路径，没有完成记录。
- [11 月 28 日第 187–188 行](zr-main-reference.md)对照两个旧版本确认名称 `eg2210_0200i0.b`。[11 月 29 日第 34 行](https://github.com/tonyxiahua/ZR-XLAB/blob/ce45e335d2e764b6600d47bb0d9824ee7511c560/notes/sessions/2026-11-29-option-a-step1-step2.md#L34)同时列出它的长度和摘要前缀。完整摘要见下表。
- 上述笔记都已出现在 [ZR-XLAB 首个可达提交](https://github.com/tonyxiahua/ZR-XLAB/commit/ce45e335d2e764b6600d47bb0d9824ee7511c560)，提交时间为 12 月 7 日 05:10:36 UTC。该快照没有更早的父提交，无法通过 Git 还原三天之间的文件操作。笔记日期、提交时间和实际取得文件的时间应分开记录。

## 哪些名称有完整摘要

公开声明的 MAIN 为 89,067,221 字节，SHA-256 为 `3816aedfb282d43a789621a7ace741ef3c2696ea318c35a29f2fdac214682978`。下表仅列固定范围内 Markdown 的首次命中，时间均为 2026 年 UTC。相同摘要代表各项目要求的输入一致，不能证明多位作者独立取得了文件。

| 名称 | 首次命中 | 依据 |
| --- | --- | --- |
| `eg2210_0200i0.b` | 12 月 7 日 05:10:36 | [ZR-XLAB 输入表第 32–35 行](https://github.com/tonyxiahua/ZR-XLAB/blob/ce45e335d2e764b6600d47bb0d9824ee7511c560/docs/zr-qemu-c200-inputs.md#L32-L35)在同一列给出名称、长度和完整摘要。 |
| `main-c200.bin` | 12 月 15 日 12:41:16 | [zr-gui 文件要求第 9–19 行](https://github.com/kaconAh/zr-gui/blob/4fe4c789905744196f6d0845e966e6e23e1db326/docs/firmware-files.md#L9-L19)在输入要求后给出路径示例。 |
| `zr-c200-main.bin` | 12 月 27 日 12:00:46 | [Fenestra 文档第 102–111 行](https://github.com/WonderLantern/Fenestra/blob/50c7150fdd1252d64e5e872a7103f8af2818dada/docs/anyzcam.md#L102-L111)列出长度和路径。[zr-airdrop 第 9–15 行](https://github.com/kaconAh/zr-airdrop/blob/a8cefaffd859432387c9d1de49768a1a6f9bb577/BUILD.md#L9-L15)于 12 月 28 日 09:46:37 在同文档列出完整摘要与路径。Fenestra 在该日 10:09:42 的 [Markdown 表第 39 行](https://github.com/WonderLantern/Fenestra/blob/ac94c7326f04832c9d5844730d1a1b55a2bbdcb5/docs/module-format.md#L39)列出相同摘要。此前的 JSON 配置详见[目标记录](zr-language-review.md)。 |

## Zf 图标与旧版模拟器

1. [Zf 旧版说明](https://github.com/QHXWL/zf-log/blob/baca31acf60e1c9e34b1dbfffb60e598993694ed/README.zh-CN.md)没有 `zr-c200.eg.bin`。12 月 7 日 02:33:14 修订的[中文](https://github.com/QHXWL/zf-log/blob/c41103985af80e3b40098011ef007e767d743959/README.zh-CN.md#L21)和[英文](https://github.com/QHXWL/zf-log/blob/c41103985af80e3b40098011ef007e767d743959/README.md#L21)第 21 行把它用于可选的 Log3G10 图标。两处均没有给出目标摘要。提交时间比 ZR-XLAB 首个可达提交早 2 小时 37 分 22 秒，无法据此判断两者有文件交接，也无法据此验证 ZR 机内 S-Log3 录制。
2. [zr-qemu 初始说明第 5–7 行](https://github.com/WonderLantern/zr-qemu/blob/ab3c4ca30dd36612c080960d369506d017c465c7/README.md#L5-L7)指定 C 1.11。[第 37–45 行](https://github.com/WonderLantern/zr-qemu/blob/ab3c4ca30dd36612c080960d369506d017c465c7/README.md#L37-L45)的 `zr-main-payload.bin` 是通用示例。zr-gui 继承了所查 zr-qemu 的全部 12 个提交。两边命中的 7 份历史 README 版本完全重叠。

## 怎样复核范围

按[数据文件](../dev/c200/airdrop/filename-history.json)中的七个终点追溯全部父提交。逐树取扩展名为 `.md` 的文件，忽略大小写，记录提交、文档对象和路径。按仓库相加有 414 次提交、7,669 个路径记录。跨仓库去重后为 402 个提交、7,411 个路径记录、660 份文档版本，共 8,165,579 字节。所有文档内容均核对过 Git 对象编号。对每份不同内容各查一次六个文件名与完整摘要，忽略大小写。

该范围内 NikonFirmwarePatch 的 145 份 Markdown 版本均未命中这七个文本。此结论不覆盖源码、其他分支、未提交文件或私人环境。没有运行客体或操作相机。原厂更新包与 MAIN 的区别见[输入要求](zr-airdrop-main.md)。
