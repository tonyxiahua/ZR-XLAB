# ZR C 2.00　11 月 28 日的验证表能证明什么

2026-12-26 UTC · [文件指纹、逐行定位、Git 目录树和本次预检](../evidence-provenance/provenance.json)

[第 188 行的后续核对](zr-main-reference.md)补充了两个旧版本在验证表中的位置，以及四份输入清单的最早可见提交。

**可复核的启动流程从作者本地已有 MAIN 开始。** 11 月 28 日的记录把更新包 `ZR__0200.bin` 和结果名 `eg2210_0200i0.b` 写在同一行。次日的[本地输入清单](https://github.com/tonyxiahua/ZR-XLAB/blob/f80ad885131dbbaabd9d6292f7b83b951af68157/docs/zr-qemu-c200-inputs.md#L114-L121)把后者列为已存在且被 Git 忽略的文件。已查公开材料仍缺可直接使用的授权 MAIN、厂商运行环境或能复核两份文件关系的原始凭据。**本机停在 `main: missing`，尼康程序没有启动。**

## 11 月 28 日的三种证据

在 [ZR-XLAB 固定快照](https://github.com/tonyxiahua/ZR-XLAB/tree/f80ad885131dbbaabd9d6292f7b83b951af68157) 中，限定 `notes/sessions/2026-11-28-*.md` 共六份。用两个完整文件名就能定位唯一的同一行记录。表中的“独立确认”具体确认了什么，可以从列标题和结果栏判断。

| 位置 | 记录内容 | 能核实到哪一步 |
| --- | --- | --- |
| 第 122 行起的段落，第 131、133 行 | 分别出现 MAIN 全名和 89,067,221 字节 | 这里记载了目标长度。与下方验证表分属两段。 |
| 第 183 行起的验证段，第 185、187 行 | 表头分检查项和结果。更新包名在检查项，MAIN 名在结果。 | 作者把这两个文件名对应起来。该行没有同时登记两份文件的摘要。 |
| 第 188 行 | 结果栏的 `name confirmed` 明确指向名称 | 无法由此推出有第二份完整 MAIN，或两份文件经过逐字节比对。 |
| 第 195 行 | 记录称固件文件被 Git 忽略 | 能解释公开提交为何缺这些文件，无法据此判断获取渠道。 |
| 同日另一份笔记第 60 行 | `eg2210_*.b` 同时列出两个版本的长度 | C 2.00 长度吻合。这里用的是通配名。 |

六份笔记里，两份文件的已知 SHA-256 全值和各自前八位均未命中。扩大到单棵树的全部文本，19 份文件出现更新包名，38 份出现 MAIN 名，3 份两名都有，只有上表第 187 行在同一行。更新包完整摘要见于 5 份文件，MAIN 完整摘要见于 1 份，交集为 0。即使只查各自前八位，交集仍为 0。计数按每棵树分别计算，文本检索不覆盖私有目录、图片或未发布记录。

在含上述快照的 ZR-XLAB 仓库中，可用 Git 只显示这六份笔记的命中行号和字段，不输出其余原文。

```sh
git grep --no-textconv -Ihin -o -F \
  -e ZR__0200.bin -e eg2210_0200i0.b -e 3816aedf -e 3a0fc6a5 \
  f80ad885131dbbaabd9d6292f7b83b951af68157 -- 'notes/sessions/2026-11-28-*.md'
```

两个名称分别命中 4 次和 3 次，两个摘要前缀都未命中。这条命令只复核公开文字。

## 11 月 29 日的输入与启动

1. [前两步摘要第 33–34 行](https://github.com/tonyxiahua/ZR-XLAB/blob/f80ad885131dbbaabd9d6292f7b83b951af68157/notes/sessions/2026-11-29-option-a-step1-step2.md#L33-L34)记录文件名、长度和前八位 `3816aedf`。[输入表第 30–35 行](https://github.com/tonyxiahua/ZR-XLAB/blob/f80ad885131dbbaabd9d6292f7b83b951af68157/docs/zr-qemu-c200-inputs.md#L30-L35)并列 C 1.11 和 C 2.00，后者一列才给出本次目标的完整摘要。清单内的 `official-2.00` 是作者的本地目录名，不能证明厂商单独分发过该文件。
2. [第三步计划第 14 行](https://github.com/tonyxiahua/ZR-XLAB/blob/f80ad885131dbbaabd9d6292f7b83b951af68157/notes/sessions/2026-11-29-option-a-step3-boot.md#L5-L18)安排把已有输入复制进 `zr-noble`。总结从第 18 行开始。该项没有提供一份可复核的复制回执，也没有说明此前如何取得 MAIN。
3. [早期启动报告第 9–17 行](https://github.com/tonyxiahua/ZR-XLAB/blob/f80ad885131dbbaabd9d6292f7b83b951af68157/docs/zr-qemu-c200-boot.md#L9-L17)写明当时加载了 MAIN 和 `09`，并列出 QEMU 构建与本地回执。这是作者报告的早期运行。[稍后的 D2.5 记录](https://github.com/tonyxiahua/ZR-XLAB/blob/f80ad885131dbbaabd9d6292f7b83b951af68157/notes/sessions/2026-11-29-d2-5-firmware-version-page.md#L13-L23)报告了 C 2.00 版本页，其中的画面摘要属于 PPM。[同次运行证据复核](zr-main-receipts.md)未找到把该画面与特定 MAIN 对应起来的原始回执。仅凭早期报告无法判定两项输入足以进入菜单。

## 克隆仓库能拿到什么

三次提交都在 12 月 7 日，日期来自 Git 提交元数据。11 月 28、29 日是笔记标注的日期。对 [ce45e33](https://github.com/tonyxiahua/ZR-XLAB/commit/ce45e335d2e764b6600d47bb0d9824ee7511c560)、[d8a2384](https://github.com/tonyxiahua/ZR-XLAB/commit/d8a23844d2c8f351ed89c6c146922aca0ce59e57) 和 [f80ad88](https://github.com/tonyxiahua/ZR-XLAB/commit/f80ad885131dbbaabd9d6292f7b83b951af68157) 分别核对 GitHub 递归目录和本地 `git ls-tree -rl`。三次返回均完整，文件路径、类型、模式、对象 ID 和长度一致。

每棵树 156 份文件，最大 98,391 字节，没有 89,067,221 字节的独立文件。未命中标准 Git LFS v1 指针标记。后两次提交只改 README，六份 28 日笔记和六份 29 日关键文档的内容不变。三次提交保留了**同一份**验证笔记。

将每个提交唯一的 [.gitignore](https://github.com/tonyxiahua/ZR-XLAB/blob/f80ad885131dbbaabd9d6292f7b83b951af68157/.gitignore#L7-L16) 分别放进无全局排除规则的临时 Git 仓库，用 [git check-ignore](https://git-scm.com/docs/git-check-ignore) 的 `--no-index -v` 检查原文中的路径，再单独核对提交清单。只需目录规则和路径文字。

| 对象 | 排除规则 | 三棵树内是否有对应文件 |
| --- | --- | --- |
| 清单里的独立 MAIN | 第 10 行 `payloads/` | 均无 |
| 计划中的早期启动脚本 | 第 12 行 `runs/` | 均无 |
| 早期启动、[D2.4 拍摄页](https://github.com/tonyxiahua/ZR-XLAB/blob/f80ad885131dbbaabd9d6292f7b83b951af68157/notes/sessions/2026-11-29-d2-4-shooting-ui.md#L26-L27)、D2.5 版本页的三份 JSON 回执 | 第 11 行 `build/` | 均无 |
| 28 日验证笔记、前两步笔记、第三步笔记、输入表、启动报告 | 无命中 | 五份均在 |

[忽略规则](https://git-scm.com/docs/gitignore)描述了仓库如何处理未跟踪路径。它们不能证明 11 月时这些路径一定存在，或当时工作目录的配置完全一致。

## 哪些公开入口能核对身份

- [11 月 28 日另一项目的清单](https://github.com/Anasshlaibi/nikon-zr-opengate-lab/blob/277bdd9fb9dbd8d6fca6e6cc9bea92609c8cc02c/firmware/original/MANIFEST.json#L28-L49)第 31、32 行对上了本机更新包的长度和摘要。第 35 行对上了 C 2.00 MAIN 长度。第 48 行的摘要属于 C 1.11。
- [zr-gui 的清单](https://github.com/kaconAh/zr-gui/blob/fb2815b6c8a584e8e0d8a00fe18af24964ebd915/docs/firmware-files.md#L5-L19)第 9、12 行与 ZR-XLAB 的 C 2.00 MAIN 长度及摘要相同。第 19 行使用 `main-c200.bin`。这些信息可用于识别已有文件，无法确定最初的交付渠道。
- [尼康 11 月 24 日的发布公告](https://www.nikon.com/company/news/2026/1124_01/)对应[机身更新包](https://downloadcenter.nikonimglib.com/zh-cn/download/fw/611.html) `ZR__0200.bin`。[开源页](https://imaging.nikon.com/imaging/oss/en/download/ZR_v2.00.html)列出 GPL 源码。[SDK 公告](https://sdk.nikonimaging.com/information/en/)中的 2.0.0 是 3 月 31 日推出的遥控模块，[目录](https://sdk.nikonimaging.com/apply/)说明它用于连接相机的电脑程序。上述渠道未列出可直接启动的 ZR C 2.00 主程序或原生菜单模拟器。

## 本机结果

下载目录和项目工作目录分别查到一份匹配更新包的文件，两处均无匹配 MAIN，未遇到读取错误。更新包整文件摘要在检查前后相同。版本页入口已确认主机模拟器可执行文件，随后在输入预检退出，退出码为 2，`process_created=false`。没有运行自写客体，也没有进入尼康菜单、验证语言或刷写。

下一次有意义的运行需要获准直接加载且身份吻合的 MAIN，或受许可的完整运行环境。取得后先核实同一进程中菜单能响应按键、版本页两次读到 C 2.00 且能返回，再逐项检查原厂语言列表、字形、切换和重启保持。
