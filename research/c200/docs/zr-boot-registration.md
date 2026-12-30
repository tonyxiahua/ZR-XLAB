# ZR C 2.00 冷启动时，QEMU 读到了什么

2026-12-30 UTC · [源码与构建校验](../dev/c200/boot-registration/verification.json) · [输入来源](zr-main-names.md) · [原生语言复核](zr-language-review.md) · [16∶9 主片的线性采样](zr-area14.md) · [尼康公开组件与MAIN 输入](zr-public-components.md)

**原厂 MAIN 和配套机身输入仍缺，原生菜单尚未启动。** 本次完成的是 Mac 模拟器加载检查和第 5 版截图回执。没有运行固件、取得截图或验证刷写。下文的计数要求来自源码。

## 公开渠道能提供什么

- [尼康 ZR 产品页](https://downloadcenter.nikonimglib.com/zh-cn/products/659/ZR.html)列出 C 2.00。[更新说明](https://downloadcenter.nikonimglib.com/zh-cn/download/fw/611.html)列出的起始版本为 C 1.01–1.11，已安装 C 2.00 的用户无需再次安装。该页确认 H.265 10 位 MOV 新增 Log3G10。未列出 S-Log3。
- [2.00 补充说明](https://onlinemanual.nikonimglib.com/zr/zh-cn/80-01.html)与[固件版本菜单](https://onlinemanual.nikonimglib.com/zr/zh-cn/09-06-35.html)列出电脑下载、SnapBridge 和尼康云创。后两者依赖厂商更新通知。页面没有给出可下载的独立 MAIN、第三方签名服务、同版重装或失败恢复流程。[公开 SDK](https://sdk.nikonimaging.com/apply/)和[支持记录](https://sdk.nikonimaging.com/information/en/)涉及相机遥控与图像读取。
- 对[文件名研究的七个仓库](../dev/c200/airdrop/filename-history.json)和[全高研究仓库](https://github.com/Anasshlaibi/nikon-zr-opengate-lab)的 Wiki 入口做匿名复核，八个均从 `/wiki` 跳回仓库首页。六位相关作者的公开 Gist 索引中，14 条记录的说明与 18 个文件名未命中所查机型、固件与 MAIN 关键字。范围仅限本次可见的索引，不能排除其他资料。
- [zr-gui 准备入口](https://github.com/kaconAh/zr-gui/blob/5d6c120dba52b3dd1d20010b188c6033467cc36e/tools/prepare_firmware.py#L141-L158)先核对已有的独立 MAIN，再接受机身数据。[六项输入方案](zr-six-inputs.md)适用于已有同源资料的情况。它仍需 89,067,221 字节的原厂 MAIN。[zr-airdrop 的另一个文件名](zr-airdrop-main.md)没有补齐这一步。旧记录中的八项配置与本次十项配置不同。本次没有删掉 `0x0C`，也没有填充缺失资料。

## 从磁盘到首次系统复位

旧版启动前后核对选中的磁盘文件，仍会漏掉读取时选错文件或缓冲区内容不同的情况。新增两处核对均限于原生 PHOTO 菜单模式。

1. [启动侧](../dev/c200/boot-registration/boot_registration.py)在服务改写启动参数之后重读原厂 MAIN、十个加载文件和一份固定色条。复核主程序身份、先前选定的资源组、无卡启动参数、姿态开关和取景模型。十项资源共 7,995,648 字节。色条是独立的统计输入，长度 48,320,544 字节。
2. [QEMU 侧](../dev/c200/boot-registration/nikon-xlab-registration.h)在[原有重叠检查之后](https://gitlab.com/qemu-project/qemu/-/blob/v10.2.4/hw/core/loader.c#L1310-1343)与[首次系统复位之前](https://gitlab.com/qemu-project/qemu/-/blob/v10.2.4/hw/core/machine.c#L1806-1827)，读取加载器已持有的文件缓冲区。主程序和资源可能走不同地址空间，分别核对目标空间后，再把 11 项按地址排序，检查长度、溢出和跨空间重叠。不读取客体内存，不改变登记队列。

两端对照角色、目标地址、长度、绝对路径摘要及内容摘要。每行用一个空格分隔，首行是 `ZR-XLAB-menu-roms/1`，每行以 LF 结束。角色为 `K` 或 `R`，地址与长度各 16 位小写十六进制，摘要为 SHA-256 小写十六进制。对整段再做一次 SHA-256。预期值只传给这次启动的子进程，完整环境及身份记录须留在私有目录。

启用核对后，如有不符，加载器返回失败。只有通过才在当前机器上增加只读属性 `xlab-zr-registered-v1`。它表示本进程在首次复位前的本地输入比对结果。它不能证明文件的授权、机身归属、后续内存写入或固件执行。旧程序或伪造的回执没有可信证明能力。

## 姿态模型和第 5 版菜单截图

- [上游姿态模型](https://github.com/kaconAh/zr-gui/blob/5d6c120dba52b3dd1d20010b188c6033467cc36e/qemu/nikon-z9-lab.c)将姿态开关、成功读取、返回静止样本分开统计。普通配置读取也会使读取总数增加。采样为零时仅能记录模型已开。不能据此判断传感器型号或真实姿态。
- 在一次新 LCD 合成前后分别读取 18 项公开属性。两次都需登记通过、统计输入摘要和 24,160,256 个采样点符合固定色条、姿态模型已开。仅保存采样等累计计数和布尔结果。检查采样增量不超过读取增量，计数不倒退。实时取景段结构的补充标记允许从未补变为已补。未见补充也不能断定存在真实机身资料。
- [离线页](../dev/c200/menu-review/capture.ts)仍可独立复核旧回执。第 5 版要求配套模拟器摘要、两次回读完整时间、同一进程截图不重叠。前一进程的回读须在后一次设置回放前结束。第 4、5 版不能混合证明重启保持。回读结果不能替代人工核对尼康菜单标题、C 2.00 读数和语言实选标记。[尼康的语言说明](https://onlinemanual.nikonimglib.com/zr/zh-cn/09-06-04.html)明确可用选项取决于原销售地。

## 从已公开的宿主源码复核

以 [zr-gui 固定版本](https://github.com/kaconAh/zr-gui/tree/5d6c120dba52b3dd1d20010b188c6033467cc36e)的独立工作树为起点，按 [HEVC 版](zr-hevc-levels.md)完成 GUI29、Main10、Grid14、菜单启动和 HEVC 五层改动，再加[第 4 版设置回放](zr-settings-replay.md)。最后应用下列改动。已有第 5 版的目录可直接核对清单。

本次复建发现，把上游归档展开在另一个 Git 仓库的子目录时，`git apply` 会跳过部分 Git 格式补丁中的全部文件并返回成功。请在独立克隆根目录操作。检查原始树的 240 个文件，逐层核对目标数量。七份补丁分别涉及 16、4、5、2、3、2、2 个路径，另有按各层说明复制的文件。下列片段使用绝对路径 `ROOT` 指向含 `dev/c200` 的研究根目录，`GUI` 指向待复核的独立克隆。

```sh
(
  set -eu
  D="$ROOT/dev/c200/boot-registration"
  cd "$GUI"
  test "$(git rev-parse --show-toplevel)" = "$(pwd -P)"
  test "$(git rev-parse HEAD)" = 5d6c120dba52b3dd1d20010b188c6033467cc36e
  jq -r '.provenance.base_sha256 | to_entries[] | .value + "  " + .key' "$D/verification.json" | shasum -a 256 -c -
  git apply --check --whitespace=error-all "$D/gui.patch"
  git apply --whitespace=error-all "$D/gui.patch"
  cp "$D/nikon-xlab-registration.h" "$D/registration.patch" qemu/
  cp "$D/boot_registration.py" zrui/
  jq -r '.provenance.after_sha256 | to_entries[] | .value + "  " + .key' "$D/verification.json" | shasum -a 256 -c -
)
```

QEMU 的[加载检查增量](../dev/c200/boot-registration/registration.patch)由[构建准备阶段](../dev/c200/boot-registration/gui.patch)放入 10.2.4 源码。该阶段检查原版及改动后的文件摘要。普通构建复用上游流程，工具可因补丁变化重建缓存，宜使用单独的构建目录。不同工具链的可执行文件摘要可能不同。离线复核页只接受已登记的本地构建，不能直接给其他构建补写相同摘要。

### 本次验证的边界

- 从上游快照重新应用七份增量及配套文件，全部 259 个源码树文件与本地副本一致，其中 QEMU 目录 144 个。源码清单不含 Git 元数据、构建产物或本地资料。
- 先复现旧模拟器，再分别增量链接和重编 563 个直接参与链接的目标文件、18 个 C++ 图像处理单元。两套配置复用了已生成的源码、工具库、编解码库和系统依赖。两份 macOS ARM64 命令行宿主均为 16,963,744 字节，逐字节一致。保留了上游八条编译告警。本地签名与 13 个外部依赖的架构检查只覆盖 Mac 端。
- 新加载器通过 Clang 静态分析。两个 Python 模块通过语法、Ruff 和 Pyright 检查。复核页通过 TypeScript、脚本语法、HTML、CSS 和嵌入内容检查。未运行新增程序或启动 QEMU。是否能进入菜单、保留语言、录制主片或在真机安装和恢复仍待验证。
