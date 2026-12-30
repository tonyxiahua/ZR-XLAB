# ZR C 2.00 主程序与原生菜单的跨启动核对

2026-12-30 UTC · [主程序文件名历史](zr-main-names.md) · [目标文件和检查数据](../dev/c200/menu-review/verification.json) · [语言记录](zr-language-review.md) · [设置回放](zr-settings-replay.md)

**仍缺获授权的 MAIN 和同源机身输入，尚未进入尼康原生菜单。** 本次只比对公开项目、原有宿主和离线复核页源码。没有执行客体、浏览器页面或自写程序，没有读取相机或生成安装件。

## 新出现的 ZR 记录能否提供主程序

| 线索 | 直接核对结果 |
| --- | --- |
| [Zf 双曲线项目](https://github.com/QHXWL/zf-log/blob/56b902fcb3cc919b292d0323801354a26d534256/README.zh-CN.md#L19-L27) | 对象是 Zf C 3.01。第 21 行将 `zr-c200.eg.bin` 用在可选的 Log3G10 图标示例，需使用者自行持有。仅凭此行无法确认它与 `eg2210_0200i0.b` 一致。[两次发行](https://github.com/QHXWL/zf-log/releases)各列一个 Zf 模块。未取得附件，未发现 ZR 直录样本或 C 2.00 菜单启动证据。 |
| [Z50II 说明](https://github.com/BCLWC/z502-fenestra/blob/77e02957412b07425a411766b529b44f1371e838/README.md#L25) | 以 Z50II C 1.03 为默认目标，并保留 `zr-c200`。同一提交的[验证限制](https://github.com/BCLWC/z502-fenestra/blob/77e02957412b07425a411766b529b44f1371e838/docs/validation.md#L41-L46)对 ZR 只列 C 1.10。[初始提交](https://github.com/BCLWC/z502-fenestra/blob/4b9e6931592d85e1de69297dd363a11df064a077/targets/zr-c200.json#L7-L11)、[主分支](https://github.com/BCLWC/z502-fenestra/blob/77e02957412b07425a411766b529b44f1371e838/targets/zr-c200.json#L7-L11)、[菜单刷新分支](https://github.com/BCLWC/z502-fenestra/blob/a8d0234cddc9d7ed5e7e450d6710c44a64e11eeb/targets/zr-c200.json#L7-L11)、[另一分叉](https://github.com/yghzui/z502-fenestra/blob/40544ab85ae7d10fc540c938f5017d11103b95b6/targets/zr-c200.json#L7-L11)的 ZR C 2.00 描述都是 `03f3d7fe…`，验证说明也共用同一文件对象。 |
| [Fenestra 主线](https://github.com/WonderLantern/Fenestra/tree/21a88ca87c81d110f94344d7178009bca3796913/targets)和[原生 SDK 分支](https://github.com/WonderLantern/Fenestra/tree/2bbea75282b7a56d6855a33b303b35ce6f3d23d1/targets) | 这两棵树与 [ExitCode139 的 Z8 试验树](https://github.com/ExitCode139/fenestra-z8/tree/6439bda82523887f2af6ad0126e6f91cc766e195/targets)在 targets 目录中只有一份 ZR 配置，文件对象均为 `65172370…`，对应 C 1.10。另一个[发行分支](https://github.com/WonderLantern/Fenestra/tree/560cc5bb86fde3d26621f9e254af46b09037b1a2/targets)有独立 C 2.00 配置。[验证表](https://github.com/WonderLantern/Fenestra/blob/560cc5bb86fde3d26621f9e254af46b09037b1a2/docs/validation.md#L46-L49)仍将 C 2.00 列在通用虚拟板试验下，完整相机启动记录列 ZR C 1.10 和 Z9 C 5.32。 |
| [Z8 的 ZR 移植请求](https://github.com/XinmiaoZhao/NikonFirmwarePatch/issues/75) | 04:26 UTC 查询时仍开放，公开评论为 0。不能由此推断作者的私下开发情况。 |

从发行分支 `560cc5b` 往前按 `targets/zr-c200.json` 查询历史，核对三次提交的文件尺寸、Git 文件对象及内容摘要。最早的一份与 Z50II 仓库的同名文件完全一致。三份配置都标为 Nikon ZR、C 2.00，均要求 **89,067,221 字节**、SHA-256 为 `3816aedfb282d43a789621a7ace741ef3c2696ea318c35a29f2fdac214682978` 的已有输入。这里复算的是三个配置文件的摘要。未取得主程序，无法核验其实际内容。

| 提交时间 UTC | 描述文件字节 | Git 文件对象前缀 |
| --- | ---: | --- |
| [12 月 25 日 00:20:41](https://github.com/WonderLantern/Fenestra/blob/a11239eea421b39cf7a7b2034745ed44fd5bff64/targets/zr-c200.json#L7-L11) | 31,739 | `03f3d7fe` |
| [12 月 27 日 08:49:02](https://github.com/WonderLantern/Fenestra/blob/e275e12f31e3bca95821553a3be3b3a3336cf958/targets/zr-c200.json#L7-L11) | 31,486 | `41364f08` |
| [12 月 27 日 09:30:43](https://github.com/WonderLantern/Fenestra/blob/125334bbaae733da85601806def5f09692b7a0c1/targets/zr-c200.json#L7-L11) | 31,440 | `c894391c` |

Z50II 的[主分支网站作业](https://github.com/BCLWC/z502-fenestra/actions/runs/52663805440)有一个名为 `github-pages` 的归档。[同提交的源码检查](https://github.com/BCLWC/z502-fenestra/actions/runs/52663805354)和菜单分支的[推送](https://github.com/BCLWC/z502-fenestra/actions/runs/52675705939)、[合并请求](https://github.com/BCLWC/z502-fenestra/actions/runs/52675712565)共 6 个合成测试作业，在查询时均记录为测试步骤失败，3 次源码检查均无归档。没有据此判断 ZR 启动成败。分支和归档可能变化，复核时请按提交号和作业号查找。

[原厂更新件](https://downloadcenter.nikonimglib.com/zh-cn/download/fw/611.html)与上述 MAIN 的身份不同。[zr-gui 输入说明](https://github.com/kaconAh/zr-gui/blob/5d6c120dba52b3dd1d20010b188c6033467cc36e/docs/firmware-files.md#L1-L38)和 [zr-airdrop 构建说明](https://github.com/kaconAh/zr-airdrop/blob/59548f2c22db7ca12cb0c7918e92a7ac5ad0c055/BUILD.md#L5-L15)都从已有程序开始。缺少同源输入时，保持[原始十项资源要求](zr-six-inputs.md)，避免把其他机身或早期版本的参数当成已验证配置。

## 同一次服务内的画面序号

[服务建立](https://github.com/kaconAh/zr-gui/blob/5d6c120dba52b3dd1d20010b188c6033467cc36e/zrui/server.py#L4547)后，[画面序号初始为零](https://github.com/kaconAh/zr-gui/blob/5d6c120dba52b3dd1d20010b188c6033467cc36e/zrui/server.py#L601-L611)。模拟器进程重启时，[服务保留画面序号并清空上一张图，同时清零本次合成与交付计数](https://github.com/kaconAh/zr-gui/blob/5d6c120dba52b3dd1d20010b188c6033467cc36e/zrui/server.py#L1687-L1705)。必须在相同 `boot_id` 内比较。这是 GUI 服务的随机标识，无法标识真实机身。

- [共享内存路径](https://github.com/kaconAh/zr-gui/blob/5d6c120dba52b3dd1d20010b188c6033467cc36e/zrui/scanout_shm.py#L189-L211)只交付最新变化。服务[发布画面](https://github.com/kaconAh/zr-gui/blob/5d6c120dba52b3dd1d20010b188c6033467cc36e/zrui/server.py#L1763-L1805)时还会考虑跳过中间画面后像素又相同的情形。同一次启动的两次取样之间，服务序号增加量不能超过共享内存报告的画面变化数量。文件路径使用本次文件采集数量作上界。
- [上游计数用例](https://github.com/kaconAh/zr-gui/blob/5d6c120dba52b3dd1d20010b188c6033467cc36e/tests/test_zrui_frame_accounting.py#L73-L101)从合成序号 10 开始给出 4 个输入，其中 1 个重复，最后的合成计数为 13，服务发布 3 张，客户端只取 1 张。另一段[跳帧用例](https://github.com/kaconAh/zr-gui/blob/5d6c120dba52b3dd1d20010b188c6033467cc36e/tests/test_zrui_frame_accounting.py#L117-L124)从变化计数 1 跳到 4，只交付一次新图。二者是用例源码中的条件，本次没有运行。
- 跨启动只比较同一服务的画面序号与主机单调时间。若前次最后的服务序号为 380，下次首张为 381、合成计数为 12，并不矛盾。若下次首张也为 380，不能合并为重启证据。这是手算说明。第 4 版还要求前次所有截图的后一次模型回读已经开始，才可收到新进程的设置回放报告。没有据此推断每次回读完成的时间。[第 5 版](zr-boot-registration.md)会记录两次回读的完整时间，前一次启动的所有回读都须在后一次设置回放前结束。

[复核源码](../dev/c200/menu-review/review.ts)拒绝无法自洽的单次采样组合。不同启动之间有冲突时保留各次独立记录，停止关联受影响的前后两次。序号差不能说明操作者按过哪些键，缺失的中间画面仍然未知。

## 一张画面同时记录列表和实选

1. 先按照[七步版本复核](zr-language-review.md#离线核对原生菜单)记录两次 C 2.00 标题和返回后的焦点。每次启动分别从顶到底、留出相邻重叠行，按原文抄录语言名称。
2. 同一张图同时看见列表和实选标记时，在「本页实选标记」里选对应的可见原名。默认留空，修改抄录后重新选择。只有焦点框时保持未确认。连续浏览中的实选名称必须一致。也可另用「已选语言标记」记录切换。
3. 使用「下一张相同画面」对照相同 RGB 的截图。相同像素出现矛盾的焦点、标题、行名、边界或实选记录时，先核对原图。不同语言下的共用图标不能充当翻译证据。保存重启后按[原有要求](zr-menu-storage.md)核对实选、四类显示和切回。
4. [离线页](../dev/c200/menu-review/screen.ts)仍可读取第 1 版人工标注。有同屏实选时保存第 2 版标注，防止旧版读入时忽略选择。标注版本与第 4、5 版宿主回执分别管理。所有原图、回执、机身数据和私人标注均留本地。

GUI29、Main10、Grid14、HEVC 四套宿主的画面发布代码与固定上游 `server.py` 第 1687 至 1826 行逐字节一致。复核页通过严格编译、语法、HTML、CSS、33 个元素引用及内嵌内容摘要检查。没有运行页面或导入相机截图。实测语言总数仍未知，未验证机内 S-Log3、全高录制、分享或安全升级。
