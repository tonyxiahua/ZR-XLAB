# ZR C 1.10　旧版 MAIN 名称最早出现在哪里

2026-12-26 UTC · [引文、文件标识与版本对照](../evidence-c110/citations.json) · [52 个提交的 README 明细](../evidence-c110/root-readmes.tsv)

前次核对 · [日期、行号和 Git 核对记录](../evidence-c110/records.json) · [尼康公开源码包的组件清单](../evidence-c110/components.tsv)

**后续核对**　[第 320–323 行的四个来源](zr-plan-origin.md)已按各自修订核实。计划中的四处 2.00 对应 Z6III。Fenestra 的 ZR 目标描述标明 C 1.10。[第 20 行核对](zr-build-record.md)确认构建会写出 `build.json`，未取得作者当次的文件。

**能定位到旧名出现在哪份笔记，首个公开出处仍未查明。** 在五份标注 11 月 27 日的研究笔记中，只有 `notes/research/PITFALLS.md` 第 18 行出现旧全名。那一行没有写 C 1.10。先前记录用“研究汇总”概括这份文件，容易与同目录的 `SUMMARY.md` 混淆。按文内日期，最早明确把旧名和 C 1.10 写在一起的是 11 月 28 日验证笔记第 130 行。

## 研究日期、整理日期和入库日期

| 日期 | 资料 | 可以核实的内容 |
| --- | --- | --- |
| 11 月 27 日 | `PITFALLS.md` 第 6、18、327 行 | 两处研究日期与旧名都能找到。第 11 行的小节标题含“未验证”，不能据此把该段每一句都判为已证实或未证实。 |
| 11 月 27 日 | 同日单独的会话笔记 | 第 65、69、217、294 行出现 88,157,349 字节，第 135、137 行提到 1.11。全文未找到旧版完整名称或 1.10 版本号。仅靠长度无法认定为 C 1.10。 |
| 11 月 28 日 | [验证记录的两组版本对照](zr-main-reference.md) | 第 130 行列出旧名与版本。第 188 行复用了旧名，结果栏确认的是 C 2.00 名称。另有源码注释第 67–71 行提到公开资料，未列可核验的网址或完整 SHA-256。 |
| 12 月 5 日 | `PITFALLS.md` 第 3 行 | 文中注明这一天把材料移入笔记目录。 |
| 12 月 7 日 | [最早保留的 Git 提交](https://github.com/tonyxiahua/ZR-XLAB/commit/ce45e335d2e764b6600d47bb0d9824ee7511c560) | 这批研究笔记、会话笔记和验证表一起入库。该提交没有父提交，无法用这里的 Git 历史确定第 18 行究竟何时写入。 |

同一旧全名在每棵原项目树的五份文件中共出现七次，分布在六行。另两份文档分别标注 11 月 29 日和 30 日。三次提交中这五份文件和 27 日会话笔记的内容均未改变。

## 第一轮查过的五个仓库

`PITFALLS.md` 第 7 行把 `zr-qemu` 和 `NikonFirmwarePatch v0.5.1` 列作研究背景。第 18 行在谈到实机验证时提到一份计划。第 323 行的来源表把这份文档列为启动和相机验证计划。`ARCHITECTURE.md` 第 357 行、`FEATURES.md` 第 231 行、`SUMMARY.md` 第 165 行也把它列在同类条目下。**现有文字没有把旧名归给这份计划。** 四篇笔记反复提到同一份资料，只算一条线索。

`FEATURES.md` 第 229 行另提 C 1.10 资源，没有写出旧 MAIN 全名。源码注释第 67–68 行提到 11 月 28 日及公开资料，第 71 行出现旧名。这个日期不能确定注释写入时间，几行文字也没有说明作者从哪里取得文件。

把第 17–21 行的八次引用按路径合并，得到五项。核对 ZR-XLAB、zr-qemu、zr-gui、NikonFirmwarePatch 和 nikon-zr-opengate-lab 的五个固定提交及其祖先。64 条记录中有 12 条来自两库共享的历史。去重后有 52 个提交，合计 233 个不同的 Markdown 或 JSON 路径。

| 笔记中的引用 | 匹配结果 |
| --- | --- |
| 第 17、21 行的 `README.md` | 52 个提交均有根目录 README。按 Git 文件标识去重后有 42 版，逐版核对，C 1.10 和 C 2.00 的 MAIN 全名都未命中。 |
| 第 17、19 行的架构文档 | 12 个提交含同一路径 `docs/architecture.md`，内容只有一版。ZR-XLAB 的三个提交另有同名笔记 `notes/research/ARCHITECTURE.md`，两份文件内容不同。 |
| 第 18 行的验证计划、第 17 和 21 行共用的 JSON、第 20 行另一份 JSON | 在上述提交内，三项按完整路径和不区分大小写的文件名均未匹配。扩大到笔记中直接指名的另两个项目后，已找到[计划及第一份 JSON](zr-plan-origin.md)。 |

按提交者时间统一到 UTC，11 月 27 日零点前有 36 个提交、30 版根目录 README，28 日零点前有 37 个提交、31 版。时间范围只用来比较 Git 历史。笔记没有记录作者当时读到的具体版本。表中 README 正文检索限于仓库根目录，路径检索不覆盖改成其他文件名的文档、其他仓库或未提交材料。

### Z8 的标签和随后一次提交

`v0.5.1` 发布于 11 月 22 日 18:11:45 UTC，标签指向 `25fefa1`。过去的[时间线](zr-before-nov29.md)取的是其后一次提交 `8ef50cb`，时间为 11 月 27 日 17:38:18 UTC。这一版改了 README。[验证说明](https://github.com/XinmiaoZhao/NikonFirmwarePatch/blob/25fefa1e17f321ee285bea77b3c54427f9912e4b/docs/validation.md#L32-L36)、[验证表](https://github.com/XinmiaoZhao/NikonFirmwarePatch/blob/25fefa1e17f321ee285bea77b3c54427f9912e4b/docs/validation-summary.json)和更新日志在两个提交里的 Git 文件标识分别相同。四项文档的两个版本都未写出旧名。Z8 作者报告的 15 组启动结果仍只适用于 Z8。

## 更早的公开清单能否佐证旧名

尼康在 [2026 年 1 月 27 日的 C 1.10 公告](https://nij.nikon.com/news/products/2026/0127.html)第 2 项谈到多机拍摄时的素材命名。公告能确认固件版本，未提供内部 MAIN 文件名。

[10 月的 zr-qemu 输入说明](https://github.com/WonderLantern/zr-qemu/blob/ab3c4ca30dd36612c080960d369506d017c465c7/docs/zr-inputs.md#L8-L28)把 88,157,349 字节和完整指纹列在 C 1.11 主程序项下。第 24 行提及的 V1.10 是机身采集资料。逐次搜索上游 12 个提交的 Git 可读文本，未找到 C 1.10 主程序的旧全名。

又逐次核对了[前一轮列出的四份清单](zr-main-reference.md)在各自固定分支历史中的文件标识。四库合计 38 条提交记录，去掉 `zr-gui` 与 `zr-qemu` 共用的 12 个提交，剩 26 个不同提交。`zr-gui` 的独立输入说明只出现在最后两个提交。四个清单路径各自只有一版文件内容，均未命中旧全名。检查不覆盖未发布资料或所有第三方分支。

## 尼康三份开源归档的实测结果

分别从尼康 [C 1.10](https://imaging.nikon.com/imaging/oss/en/download/ZR_v1.10.html)、[C 1.11](https://imaging.nikon.com/imaging/oss/en/download/ZR_v1.11.html)、[C 2.00](https://imaging.nikon.com/imaging/oss/en/download/ZR_v2.00.html) 的开源披露页获取三个不同文件名对应的归档。每份均为 123,649,884 字节，`cmp` 逐字节比较完全一致。三者实测 SHA-256 均为

```text
876ec9b7baf279fabf2e2fbd9f1d6bdb53da250e096949703d5d1c94973f518d
```

只统计一套重复内容。外层有一个目录和 12 份组件压缩包。用 `bsdtar` 读取各组件目录，合计 78,053 条记录，含 72,486 个普通文件、5,514 个目录、53 个符号链接。最大的普通文件为 14,151,474 字节。未发现匹配目标名称、88,157,349 字节或 89,067,221 字节的独立文件。组件清单逐项列出压缩包大小、摘要和文件计数。核对限于这两层目录名和声明长度，没有搜索源码正文、继续展开组件内的其他归档或执行所含代码。

**相同的是三份 GPL 源码包。** 这个结论不适用于[机身固件更新包](https://downloadcenter.nikonimglib.com/zh-cn/download/fw/611.html)。更新包、研究资料中的 MAIN 指纹和可加载程序是三个不同的对象。

## 对 C 2.00 启动的影响

[输入清单](https://github.com/tonyxiahua/ZR-XLAB/blob/ce45e335d2e764b6600d47bb0d9824ee7511c560/docs/zr-qemu-c200-inputs.md#L114-L121)从作者本地已有文件开始。[尼康官方更新页](https://downloadcenter.nikonimglib.com/zh-cn/download/fw/611.html)提供用于机身升级的 `ZR__0200.bin`。[开发者 SDK 目录](https://sdk.nikonimaging.com/apply/)没有列出可运行 ZR 原生菜单的环境。按已知文件名和记录长度复查下载目录及项目工作目录，只找到原厂更新件，未匹配独立 MAIN。尚未核实可公开复现且获许可的准备方式。

本轮没有运行自写客体或模拟器。要确认启动，还需可供模拟器直接加载的获授权 C 2.00 主程序，在同一会话中看到原生菜单响应按键、进入固件版本页、返回并再次读到 C 2.00。全部原厂语言切换及重启保持、真机刷写均未验证。
