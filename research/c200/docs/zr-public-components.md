# 尼康公开的 ZR 源码包能补齐哪些输入

2026-12-30 UTC · [核对清单和完整摘要](../dev/c200/airdrop/public-components.json) · [独立 MAIN 要求](zr-main-names.md) · [原生菜单冷启动](zr-boot-registration.md)

**未找到可供模拟器直接加载的 C 2.00 MAIN，也没有可刷写的更新件。** 这次核对的是[尼康公开的开源组件](https://imaging.nikon.com/imaging/oss/en/)。官网另有[原厂相机更新件](https://downloadcenter.nikonimglib.com/zh-cn/download/fw/611.html)，它的用途和输入要求见[主程序来源](zr-airdrop-main.md)。

## 同名无线驱动能否用于照片分享

[作者的构建说明](https://github.com/kaconAh/zr-airdrop/blob/59548f2c22db7ca12cb0c7918e92a7ac5ad0c055/BUILD.md#L5-L11)要求独立 MAIN、匹配的根文件系统和额外的无线输入。将其中列出的整文件身份与尼康 ZR 公开组件比对，得到以下结果。

| 需要的材料 | 公开组件中可确认的内容 |
| --- | --- |
| 独立 MAIN | 最大普通文件为 14,151,474 字节。没有 89,067,221 字节的文件。 |
| `brcmfmac.ko` | ZR 的 Cypress 组件中有同名普通文件，460,712 字节。SHA-256 以 `ac05858a` 开头。作者要求的摘要以 `487cc21a` 开头。两次独立比对结果一致。 |
| 运行库 | 20 个名称以 `.so` 或带版本的 `.so` 结尾的条目均为 GLib 符号链接。符合这一命名的普通文件为零。没有找到要求的配套运行库。 |
| 无线输入 | 这两层归档清单没有与作者指定的无线镜像同名的文件。 |

同名驱动不符合这一版的输入条件。摘要差异本身不能解释差异产生的原因，也不能据此判断运行效果。未改写、加载或发布任何模块，没有验证无线连接或照片接收。[作者的首张传输记录](https://github.com/kaconAh/zr-airdrop/blob/59548f2c22db7ca12cb0c7918e92a7ac5ad0c055/README.md#L10-L38)与[同次开机连续发送的验收](zr-photo-share.md)应分开判断。

## 机身资料和语言

- [zr-gui 的文件要求](https://github.com/kaconAh/zr-gui/blob/5d6c120dba52b3dd1d20010b188c6033467cc36e/docs/firmware-files.md)包括机身自身的资料。没有找到 268,435,456 字节的文件。已准备的[六个文件](zr-six-inputs.md)均无同名项。前五项连相同长度的普通文件也没有。第六项的 256 字节恰与 21 个文件等长，其中 Linux 17 个，BusyBox 和 GLib 各 2 个。长度相同不能证明版本、用途和来源匹配。
- 另有 508 个 `.po`、`.pot`、`.gmo` 翻译文件。GLib 394 个、Avahi 87 个、证书包 22 个、Linux 的 cpupower 工具 5 个。按整文件摘要去重剩 311 份。这里包括模板、构建副本和测试数据，不能当成相机支持的语种数。
- [原厂菜单说明](https://onlinemanual.nikonimglib.com/zr/zh-cn/09-06-04.html)明确语言选择与最初销售地相关。[日本尼康](https://nij.nikon.com/support/faq/products/article?articleNo=000060296)说明当地 ZR 默认只有日语，并提供付费多语言变更服务。未确认实际销售地、变更历史和原生列表前，保留[机内语言数量](zr-language-names.md)未知。

## 版本与机型对照

| 官方开源归档 | 每份长度 | 比对结果 |
| --- | ---: | --- |
| ZR [1.01](https://imaging.nikon.com/imaging/oss/en/download/ZR_v1.01.html)、[1.10](https://imaging.nikon.com/imaging/oss/en/download/ZR_v1.10.html)、[1.11](https://imaging.nikon.com/imaging/oss/en/download/ZR_v1.11.html)、[2.00](https://imaging.nikon.com/imaging/oss/en/download/ZR_v2.00.html) | 123,649,884 | 四个下载入口的 SHA-256 均以 `876ec9b7` 开头，完整值一致。 |
| Z8 [3.11](https://imaging.nikon.com/imaging/oss/en/download/Z8_v3.11.html)、[3.12](https://imaging.nikon.com/imaging/oss/en/download/Z8_v3.12.html) | 122,460,524 | 完整摘要相同，逐字节比较也相同。 |

上述相同仅指各机型的开源归档，不能推断 MAIN 或相机更新件相同。ZR 有 12 个组件，Z8 有 9 个。无线组件分别为 Cypress backports 5.15.58 与 5.4.18。ZR 此处有 4 个普通 `.ko` 文件，Z8 没有同类普通文件。

两个机型有 7 个同名组件压缩包，7 个压缩包的整包摘要都不同。对比普通文件后，只有 ASIX 的 17 个文件路径和内容全部相同。Avahi、libdaemon、libnl3 的路径、顺序和长度一致，各自串联后的内容摘要不同。GLib、iperf、Linux 则已能在路径或长度上看到差异。此处未把不同打包结果直接计作源码差异，也未推断 Z8 功能是否可以直接移植。

## 核对范围

1. 按[前次核对](zr-c110-records.md)的长度与摘要复查 ZR C 2.00。使用系统归档工具读取 78,053 条组件内记录，含 72,486 个普通文件、5,514 个目录及 53 个符号链接。只统计普通文件的内容与长度，没有跟随链接。
2. [清单](../dev/c200/airdrop/public-components.json)给出文件选择规则和 21 个检索词。以忽略大小写的字面量核对全部路径。再分别查 10,886 份文档、配置及构建相关文件的原始字节和上述 508 份翻译文件。两组互不重叠，实际读取 54,954,683 和 49,343,062 字节。两组与路径均未命中。
3. 常见压缩或镜像扩展名另命中 9 个 BusyBox 测试样本，最大 15,955 字节。只核对目录和长度，未进一步解包。检索范围不覆盖其他命名、嵌套数据、私有工具或受许可的厂商开发环境。
4. 核对只读公开归档和文档。未操作机身、运行来宾程序、实测原厂菜单或验证任何安装和恢复途径。
