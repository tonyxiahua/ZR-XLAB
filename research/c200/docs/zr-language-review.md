# ZR C 2.00 主程序来源与原生语言复核

2026-12-29 UTC · [文件名、版本与构建核验](../dev/c200/menu-review/verification.json) · [语言接口](../dev/c200/integrated/zr_language.h) · [集成状态](zr-airdrop-main.md)

**尚不能刷写。** 本轮查到一条早于 zr-airdrop 的同名记录，仍缺有明确使用许可的独立 MAIN 和同源机身资料。尚未在模拟器中进入尼康原生菜单。原厂语种总数、机内 S-Log3 录制、真机安装和恢复都未验证。

## zr-c200-main.bin 在哪里先出现

下表只比较 Git 提交时间。它能说明公开历史中各版本的先后，无法确定文件的创建时间、作者取得它的时间或仓库首次公开的时刻。

| 时间（UTC） | 公开文档 | 可核对的事实 |
| --- | --- | --- |
| 12 月 27 日 11:55:18 | [直接父提交的目录](https://github.com/WonderLantern/Fenestra/tree/b9353b91a8ca5ec8f59355f7ce930e54803f6a10) | 19 份 Markdown 均未出现该文件名。 |
| 12 月 27 日 12:00:46 | [Fenestra 的目标表](https://github.com/WonderLantern/Fenestra/blob/50c7150fdd1252d64e5e872a7103f8af2818dada/README.md#L19-L20) | ZR C 2.00 这一行声明原生菜单支持。同一提交有两份文档把同名文件当作已有输入。 |
| 12 月 28 日 09:46:37 | [zr-airdrop 初始说明](https://github.com/kaconAh/zr-airdrop/blob/a8cefaffd859432387c9d1de49768a1a6f9bb577/BUILD.md#L5-L15) | 比上述提交晚 21 小时 45 分 51 秒。使用者要另备 MAIN。不能凭同名推断两个作者之间有过文件交接。 |
| 12 月 28 日 17:31:05 | [Fenestra 目标身份](https://github.com/WonderLantern/Fenestra/blob/4e375cd96538760515b5cf560018fb4674b5008c/targets/zr-c200.json#L7-L12) | 从 12 月 26 日基线前进 88 个提交后，仍指向 [89,067,221 字节的同一摘要](zr-airdrop-main.md)。[发布范围](https://github.com/WonderLantern/Fenestra/blob/4e375cd96538760515b5cf560018fb4674b5008c/docs/publication.md#L17)要求原始相机文件留在本地。 |

以 `release/v1.0` 的 `4e375cd` 为终点，检查可达的 338 个提交（第一父链 337 个），逐树列出 21 个 Markdown 路径上的 6,298 个文件记录。按 Git 对象去重得到 329 份文档版本，忽略大小写比较三个完整文件名。15 份中共出现 35 次 `zr-c200-main.bin`，分布在 5 个路径。共有 52 个提交的目录树保留了这个名字。`eg2210_0200i0.b` 和 `main-c200.bin` 在此范围内均未命中。未将代码、历史之外的讨论或其他分支计入，也未将这些数字解释成独立启动次数。

[验证记录](https://github.com/WonderLantern/Fenestra/blob/4e375cd96538760515b5cf560018fb4674b5008c/docs/validation.md#L46-L49)在通用虚拟平台报告 5 个目标通过。完整系统只列 ZR C 1.10（81.93 秒）和 Z9 C 5.32（122.49 秒）。[同次 CI](https://github.com/WonderLantern/Fenestra/actions/runs/52348189065)的 Linux 与 Windows 两项为合成检查，查询时没有归档件。[原作者保留实机未验证标记](https://github.com/WonderLantern/Fenestra/blob/4e375cd96538760515b5cf560018fb4674b5008c/docs/validation.md#L5)。现有记录无法复核 ZR C 2.00 本次冷启动的屏幕、操作与输入身份。

## 全部原厂语言如何计数

[尼康说明](https://onlinemanual.nikonimglib.com/zr/zh-cn/09-06-04.html)指出原销售地影响可选语言。[通用简中指南](https://onlinemanual.nikonimglib.com/zr/zh-cn/03-06.html)首次设定包含语言选择，[中国大陆版](https://onlinemanual.nikonimglib.com/zr/zh-cn-prc/03-06.html)直接核对时区和日期，但仍有[语言章节](https://onlinemanual.nikonimglib.com/zr/zh-cn-prc/09-06-04.html)。[尼康日本 FAQ](https://nij.nikon.com/support/faq/products/article?articleNo=000060296)将当地销售的 ZR 列入日文单语机型，并说明付费多语言服务及海外机型限制。不能从界面或手册用语推定一台机器的销售地。

上游 [zr-gui 早期注释](https://github.com/kaconAh/zr-gui/blob/4fe4c789905744196f6d0845e966e6e23e1db326/qemu/nikon-z9-lab.c#L13562)和[12 月 29 日版本](https://github.com/kaconAh/zr-gui/blob/5d6c120dba52b3dd1d20010b188c6033467cc36e/qemu/nikon-z9-lab.c#L14877)提到 30 项，未逐项列明语言。[zr-qemu 旧记录](https://github.com/WonderLantern/zr-qemu/blob/a188b3726b91eab6ae7ea217d0550f62887d10cf/tools/zr/zr_ui_language_input.py#L22-L27)只涉及 C 1.10 和 C 1.11。本项目的 [32 套草译](zr-menu-main10.md)覆盖新增文案。以上三处资料都无法给出 C 2.00 各销售版本原生语言的全集。

逐一记录同一机身配置实际可选的名称、顺序、选中状态、各页显示和重启保持。单列固定语言、没有看见语言项、滚动未到底、名称或文字系统不确定的情况。跨地区合并之前保留每一组的原始自称与销售版本依据。仅在能独立确认全集和完成对照后再算覆盖率。

## 回读和切换

[语言逻辑](../dev/c200/integrated/zr_language.inc)已编入独立 ARM64 库。尚无机身驱动绑定，未改地区、字库或原有语言项。

1. 每个控制器每次冷启动新建清零的 `zr_language_session`。调用方串行操作。在空闲或回放时，以空目标调用 `zr_language_follow` 读取实际选中项。每次读取都要提供更新的序号。启动偏好、焦点、缺失或矛盾的选中项不可用。固定语言可以只读，不要求有列表。
2. 显式选择只在空闲且已有一致回读时进行。适配器必须提供本次启用的菜单项，列表、顺序或权限变化时更换目录编号。只匹配唯一的目标，允许大小写和连字符、下划线差异。文案别名不参与匹配。没有对应译稿时保留未识别状态。
3. `choose_if_current` 在确认现场视图仍一致后至多请求一次。再读时核对同次开机、目录、选项、位置、实选值和新序号。结果不确定时清除旧文案，先重新观察，禁止自动重试和回滚。成功回读仍需查看屏幕和重启结果。
4. [编译期检查](../dev/c200/integrated/zr_language_contract.inc)覆盖 32 套草译、只读情形、拒绝选择和选择后无法确认等情况。分别改动 12 条判断，两套编译器各拒绝了 12 个副本。[记录](../dev/c200/airdrop/verification.json)列出判断和源码摘要。没有运行这些目标文件。

## 离线核对原生菜单

[上阶段的 GUI29](https://github.com/tonyxiahua/ZR-XLAB/blob/f63317b9497fa8ce58cd740c4468cf858392ee02/research/c200/docs/zr-gui-dec29.md)负责在原生菜单模式下采集画面。复核页只读取该版、[主片测量版](zr-main10-chart.md)和[全高采样版](zr-gate14.md)的原生模式截图与回执。每次切换与重启复核都要求使用同一构建。复核页不连接相机、启动模拟器或生成菜单。用 TypeScript 5.9.3、Node.js 26.15.1、Make 和 OpenSSL 在含有 `dev/c200` 的研究根目录构建。

```sh
out=$(mktemp -d)
make -C dev/c200/menu-review -f build.mk OUT="$out"
```

在支持 Web Crypto、Canvas 与 `createImageBitmap` 的本地浏览器中使用输出的 `review.html`。仅选 `screenshots` 中同名的 PNG 和 JSON，可分批追加。不要选设置、身份文件、机身输入或固件。

- [文件检查](../dev/c200/menu-review/capture.ts)核对指定主机与 MAIN 摘要、10 项输入记录、无英语覆盖、无预设、PNG 及解码后的 RGB。对照使用原始纳秒时间。输入组摘要相同仍不能确认机身来源。回执未经第三方签证，需要保留原始来源和操作者记录。
- [人工判读](../dev/c200/menu-review/review.ts)按同一次启动的帧序、合成计数和像素变化核对七步。依次标记版本行、相邻行、版本行、版本页、版本行、版本页、版本行。版本页分两行照抄标题和 C 2.00。重复画面、计数停滞或两次标题不符时保留疑点。
- 从顶部逐页向下抄录语言，每行一个原名。相邻页保留至少一行连续重叠，并且要有新行。标清两端。切换前后另录实际选中标记。分别查设置、拍摄、回放和提示画面，标明缺字、方向或截断。光标停留不能证明已选中。
- 保存后重启，在新的进程重复七步，先记录实选再做更改。只沿相同模拟器版本、同一主机会话、相同输入组、时间有序且有 `save_link` 的两次记录比对前次末项与重启首次实选。最后一项和第一次相同会单独提示，不能凭两个相同名称宣称切换成功。
- [页面](../dev/c200/menu-review/screen.ts)可按回执摘要保存单独标注。原图、回执、抄录与备注均留本地。标注可含私人信息。重开页面时先载入原始配对文件，再载入标注。

本次只做 TypeScript 严格编译、脚本语法检查、HTML 与 CSS 检查、28 个元素引用和嵌入内容摘要复核。未运行页面、客体或真实截图导入。页面记录人工观察，不自动判定原生启动成功、语言全部可用或可刷写。
