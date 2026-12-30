# ZR C 2.00 的机背菜单键与原生菜单核对

2026-12-30 UTC · [宿主改动](../dev/c200/menu-access/menu-access.patch) · [按键记录](../dev/c200/menu-access/menu_access.py) · [源码和手册摘要](../dev/c200/menu-access/verification.json)

**过去按 M 打开菜单的记录，无法回答按住机背键能否打开同一菜单。** 在公开的三个 zr-gui 版本中，网页上的机背键和键盘 M 都发送 `menu`。12 月 28 日起，作者在服务端注释中把机背键标作另一项 `i`。两项都存在，注释中的 `menu-legacy` 没有登记为可发送的键名。

本次给宿主增加独立的手动对照。未获得授权 MAIN 和同一机身的六项资料，未运行网页、模拟器或尼康程序。两项实际产生的画面、语言切换和重启保持均待验证。**不可刷写。**

## 说明书和模拟器的差异

[机身图](https://onlinemanual.nikonimglib.com/zr/zh-cn/02-01.html)的背面第 3 项是菜单访问按钮。正常拍摄时[按下](https://onlinemanual.nikonimglib.com/zr/zh-cn/17-02.html)打开 i 菜单，[按住](https://onlinemanual.nikonimglib.com/zr/zh-cn/17-01.html)打开主菜单。选择过程中按下可取消本次选择。英文版的[主菜单](https://onlinemanual.nikonimglib.com/zr/en/17-01.html)和[i 菜单](https://onlinemanual.nikonimglib.com/zr/en/17-02.html)、日文版的[主菜单](https://onlinemanual.nikonimglib.com/zr/ja/17-01.html)和[i 菜单](https://onlinemanual.nikonimglib.com/zr/ja/17-02.html)也区分这两个动作。手册中的按钮图标在纯文本中会显示成 A，不能由此推算键盘快捷键。

自定义控制页开头的「按钮（按住）」是进入该页面的导航提示。在[照片 f2](https://onlinemanual.nikonimglib.com/zr/zh-cn/09-05-40.html)、[播放 f3](https://onlinemanual.nikonimglib.com/zr/zh-cn/09-05-41.html)、[视频 g2](https://onlinemanual.nikonimglib.com/zr/zh-cn/09-05-47.html)列出的 14、10、14 项控制中，未发现单独的菜单访问按钮。[C 2.00 补充说明](https://onlinemanual.nikonimglib.com/zr/zh-cn/80-08.html)也没给出此键的长按时限。

| 上游提交 | 服务端按键 | 画面中的机背按钮 | 键盘 |
| --- | --- | --- | --- |
| 12 月 15 日 | [已有两项](https://github.com/kaconAh/zr-gui/blob/4fe4c789905744196f6d0845e966e6e23e1db326/zrui/server.py#L70-L72) | [发送 menu](https://github.com/kaconAh/zr-gui/blob/4fe4c789905744196f6d0845e966e6e23e1db326/zrui/web/app.js#L585-L599) | [M](https://github.com/kaconAh/zr-gui/blob/4fe4c789905744196f6d0845e966e6e23e1db326/zrui/web/app.js#L766) |
| 12 月 28 日 | [注释明确提及 i/MENU](https://github.com/kaconAh/zr-gui/blob/4d9670e4ef159a30d440fd141247d6d85c0040f8/zrui/server.py#L112-L117) | [仍发送 menu](https://github.com/kaconAh/zr-gui/blob/4d9670e4ef159a30d440fd141247d6d85c0040f8/zrui/web/app.js#L984-L998) | [M](https://github.com/kaconAh/zr-gui/blob/4d9670e4ef159a30d440fd141247d6d85c0040f8/zrui/web/app.js#L1166) |
| 12 月 29 日 | [沿用两项及注释](https://github.com/kaconAh/zr-gui/blob/5d6c120dba52b3dd1d20010b188c6033467cc36e/zrui/server.py#L123-L128) | [仍发送 menu](https://github.com/kaconAh/zr-gui/blob/5d6c120dba52b3dd1d20010b188c6033467cc36e/zrui/web/app.js#L1025-L1039) | [M](https://github.com/kaconAh/zr-gui/blob/5d6c120dba52b3dd1d20010b188c6033467cc36e/zrui/web/app.js#L1207) |

[网页最短按下时间](https://github.com/kaconAh/zr-gui/blob/5d6c120dba52b3dd1d20010b188c6033467cc36e/zrui/web/app.js#L213-L263)按宿主时钟计算，默认约 200 毫秒。[服务端](https://github.com/kaconAh/zr-gui/blob/5d6c120dba52b3dd1d20010b188c6033467cc36e/zrui/server.py#L2885-L2956)另用模拟器时钟对同一按键的电平变化应用[默认 80 毫秒间隔](https://github.com/kaconAh/zr-gui/blob/5d6c120dba52b3dd1d20010b188c6033467cc36e/zrui/server.py#L42-L45)。两段等待可能重叠。实际长按阈值仍待验证。

## 将来如何做对照

前提是已经有获准使用的[完整输入](zr-six-inputs.md)和可运行的[原生 PHOTO 会话](zr-gui-dec29.md#p0-先关掉英语偏好)。不加载英语预设，保持固定色条和同一镜头配置。每组从新的私有目录冷启动。以下只是待做的操作。

1. 进入拍摄画面后，在原生菜单模式点按网页机背按钮或键盘 I。等松开后检查 LCD 是否显示 i 菜单。记录无响应、卡顿或其他页面。回到拍摄画面。
2. 按住同一个按钮，观察按下期间和松开之后的画面。若出现主菜单，进入扳手图标的设定菜单，依次核对版本行、相邻行、回到原行、C 2.00 版本页、退出、再次打开和退出。保留另行记录的 i 菜单画面，避免混入七步导航序列。
3. 另起一组只用 M，比较能否到达同一页、移动光标并返回。若仅 M 有效，保留这一结果，机背操作仍待核实。若二者都没有响应，先复核[启动登记](zr-boot-registration.md)、屏幕刷新和输入投递，不能据此断定固件中缺少菜单。
4. 原生导航通过后，再按[语言核对方法](zr-language-review.md)记录本机所有可选项、实选标记、字形、切回和[跨启动保持](zr-settings-replay.md)。同一组内不要混用两种按键。原销售地未知时不预填语言数量。

只有 `--xlab-native-menu` 模式把网页机背键和 I 接到 `i`。M 一直保留原来的 `menu`。普通模式沿用原有机背映射。网页在原生模式停用预设入口，按住时没有自动补发其他键。没有新增客体命令、存储卡、启动数据、网络端点或写入动作。

按键面板从现有采样取得模拟器毫秒数。松开时显示的是两次命令返回后取样的时间差。按住期间显示最近一次有效的时钟读数相对按下时的差值。缺少读数或时间倒退时不显示毫秒数。报告只描述宿主传给模拟器的操作，无法证明客体是否采样、菜单是否出现。

第 5 版私有回执新增可选字段 `menu_contact`。两次模型读取前后检查同一个按键观察对象及最后事件。队列非空、正在发送、取锁失败、输入出错或事件更换时，`stable` 为假，`last` 留空。稳定时也可能没有按键记录。尚未松开的按键不保存时长，`uncertain` 表示无法确认投递，`mixed` 提醒本轮出现过两路输入。没有按键历史、原始数据包或本机路径进入此字段。旧回执保持原样。离线语言复核页沿用对画面、实选标记和重启记录的判断，不读取此字段。

## 复建宿主增量

从已核对[前八层源码](zr-area14.md)的独立 GUI 工作树开始。以下仅在源码副本上应用改动，`ROOT` 指含 `dev/c200` 的研究目录，`GUI` 指 GUI 仓库根目录。两者都用绝对路径。已具备本增量的副本跳过应用步骤。 新增模块和宿主增量沿用[上游界面的许可](https://github.com/kaconAh/zr-gui/blob/5d6c120dba52b3dd1d20010b188c6033467cc36e/NOTICE.md#L12) GPL-2.0-or-later。

```sh
(
  set -eu
  D="$ROOT/dev/c200/menu-access"
  cd "$ROOT"
  jq -er '.sources_sha256 | to_entries[] | .value + "  " + .key' "$D/verification.json" | shasum -a 256 -c -
  cd "$GUI"
  test "$(git rev-parse --show-toplevel)" = "$(pwd -P)"
  test ! -e zrui/menu_access.py
  jq -er '.provenance.base_sha256 | to_entries[] | .value + "  " + .key' "$D/verification.json" | shasum -a 256 -c -
  git apply --check --whitespace=error-all "$D/menu-access.patch"
  git apply --whitespace=error-all "$D/menu-access.patch"
  cp "$D/menu_access.py" zrui/
  jq -er '.provenance.after_sha256 | to_entries[] | .value + "  " + .key' "$D/verification.json" | shasum -a 256 -c -
)
```

从上游 240 个文件复建，九层完成后 262 个文件与工作副本逐一相同，QEMU 的 146 个输入未改。另核对重复应用被拒、反向应用还原五个原文件和重新应用结果。单独复制的记录模块不随补丁反向应用而删除。

新模块通过 Python 静态编译、Ruff 和 Pyright。JavaScript 语法和 CSS 解析通过。100 个固定网页元素引用均有唯一对应。按相同配置对照，服务文件仍有 24 条 Pyright、43 条 Ruff 诊断，网页有 77 条 HTML 规则诊断及 131 条 JavaScript 静态类型诊断，忽略位置后内容与基线一致。没有运行新增程序、连接相机或写卡。
