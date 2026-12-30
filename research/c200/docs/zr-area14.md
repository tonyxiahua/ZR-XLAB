# ZR H.265 10 位主片在缩小前如何取样

2026-12-30 UTC · [模拟器改动](../dev/c200/area14/area14.patch) · [逐点计算](../dev/c200/area14/zr_area14.inc) · [独立对照](../dev/c200/area14/area14_contract.inc) · [核验清单](../dev/c200/area14/verification.json)

**尚无机内 S-Log3 主片或可刷写文件。** 本次在 Mac 模拟器的主片模型中加入可选的 16∶9 采样方法，已完成静态核对和构建。未启动模拟器或运行尼康程序，未录制影片。仍须先取得获准使用的独立 MAIN 和配套输入，完成[原生菜单冷启动](zr-boot-registration.md)和[原厂语言检查](zr-language-names.md)。

## 4K 画面中有多少个不同的采样位置

[上游坐标表](https://github.com/kaconAh/zr-gui/blob/5d6c120dba52b3dd1d20010b188c6033467cc36e/qemu/nikon-raw-pixels.h#L421-L451)在每个方向上选一个偶数起点。[原有转换](../dev/c200/color/zr_main10.inc)把 2×2 RGGB 单元合成一组 RGB。对宽度为 W 的裁切区和宽度为 w 的输出，旧映射在横向选中 `min(W/2, w)` 个不同起点。纵向同理。下表只统计坐标，不代表光学分辨率或可辨细节。

| 有效输入 | 输出 | 旧映射的不同单元起点 | 输出亮度位置 |
| --- | --- | ---: | ---: |
| 3840×2160 | 3840×2160 | 2,073,600 | 8,294,400 |
| 5376×3024 | 3840×2160 | 4,064,256 | 8,294,400 |
| 6048×3402 | 3840×2160 | 5,143,824 | 8,294,400 |
| 6048×3402 | 1920×1080 | 2,073,600 | 2,073,600 |

最后一行虽没有重复起点，仍会跳过输入单元。新方法先在裁切区内对每个 RGGB 位置补足另外两种颜色，再在线性光下按覆盖面积加权。边缘镜像保持 Bayer 相位，分块边界沿用同一裁切区的邻居。最后才调用已有的 S-Gamut3.Cine、S-Log3、4∶2∶0 色度和 10 位打包逻辑，向宿主软件编码路径提交数据。它与[独立库的缩小实验](zr-scaled-main10.md)使用不同的输入模型。

- 每块处理 32 列和两行。单轴步长约分后最大分子为 63，白点为 Q20 的 1,048,576。最坏累加值加舍入偏置为 4,161,800,128，低于无符号 32 位上限。
- 仅支持上表和清单中的九种组合。输入裁切区可为 6048×3402、5376×3024、3840×2160 或 1920×1080。输出只取后三种，禁止放大。这些组合用于模型测试，未确认原厂实际读出。6048×3402 只是 16∶9 裁切，不能据此认定 [3∶2 Open Gate](zr-gate14.md)。
- [上游的中间图像](https://github.com/kaconAh/zr-gui/blob/5d6c120dba52b3dd1d20010b188c6033467cc36e/qemu/nikon-z9-lab.c#L20384-L20400)可能已经过[按单元缩放及电平归一化](https://github.com/kaconAh/zr-gui/blob/5d6c120dba52b3dd1d20010b188c6033467cc36e/qemu/nikon-raw-pixels.h#L504-L524)。新路径同时检查原场景和中间图像的黑位 0、白位 16383。早先丢弃的采样无法恢复，元数据也不能证明输入确实符合声明的线性 sRGB 色域。

## 何时使用

默认关闭。只有选择现有的 `ZR_XLAB_MAIN10=slog3-linear-srgb14`，另选 `ZR_XLAB_AREA14=linear-16x9`，并满足原有的冷启动及软件 H.265 10 位条件时，才尝试该路径。不要在验证原生菜单时选择录像实验。没有改动原厂 Log3G10 或 RAW。

- 只接受与当前场景一致的第二路 Bayer 图像。时间序列输入还需帧号一致。解码输入、未知来源、2048×1152 测试卡、越界或奇相位裁切、放大和完整 3∶2 输出均不能进入该路径。启动器拒绝同时启用 GRID10 或请求硬件编码。
- 先检查本次输入，再检查缓存。编码任务保留采样方式，符合条件的 `XLAB_GRID14` 记录将标明 `sampling=area`。它不能替代 `sampling=sites` 的全画幅检查，也不能套用[已有 10 位阶梯图](zr-main10-chart.md)的判据。
- [离线复核页](../dev/c200/menu-review/capture.ts)为这一版宿主单独标名。两种登记过的宿主都要求第 5 版回执，重启前后必须来自同一版。宿主摘要只能说明所用构建，不能证明选择了录像实验。

## 公开的机内调色入口能否直接录 S-Log3

尼康提供[视频自定义优化校准](https://onlinemanual.nikonimglib.com/zr/zh-cn/09-04-11.html)和[灵活颜色](https://onlinemanual.nikonimglib.com/zr/zh-cn/18-07.html)。NX Studio 的[曲线编辑](https://nikonimglib.com/nxstdo/onlinehelp/en/the_picture_controls_flexible_color_23.html)及[复制说明](https://nikonimglib.com/nxstdo/onlinehelp/en/copy_custom_picture_controls_50.html)描述的是优化校准文件。[SDR](https://onlinemanual.nikonimglib.com/zr/zh-cn/19-01.html)有其自身的色彩要求。[C 2.00 的 Log3G10](https://onlinemanual.nikonimglib.com/zr/zh-cn/80-04.html)不允许设置优化校准。[HDMI LUT](https://onlinemanual.nikonimglib.com/zr/zh-cn/80-05.html)属于监看。上述说明均未给出把 S-Gamut3.Cine 和 S-Log3 写入 10 位主片的原厂接口。仅调曲线不能证实机内直录。

## 复核源码

先按[冷启动核对文档](zr-boot-registration.md)在独立的 zr-gui 工作树完成前七层和配套文件。应用下列第八层前，应是 259 个源文件的版本。`ROOT` 指向含 `dev/c200` 的研究目录，`GUI` 指向专用工作树。以下步骤只处理源码和编译期检查，不启动相机或模拟器。

```sh
(
  set -eu
  D="$ROOT/dev/c200/area14"
  cd "$GUI"
  test "$(git rev-parse --show-toplevel)" = "$(pwd -P)"
  test "$(git rev-parse HEAD)" = 5d6c120dba52b3dd1d20010b188c6033467cc36e
  jq -r '.provenance.base_sha256 | to_entries[] | .value + "  " + .key' "$D/verification.json" | shasum -a 256 -c -
  git apply --check --whitespace=error-all "$D/area14.patch"
  git apply --whitespace=error-all "$D/area14.patch"
  cp "$D/nikon-xlab-area14.h" "$D/zr_area14.inc" qemu/
  jq -r '.provenance.after_sha256 | to_entries[] | .value + "  " + .key' "$D/verification.json" | shasum -a 256 -c -
  cd "$ROOT"
  clang++ -std=c++17 -Wall -Wextra -Werror -Wconversion -Wshadow -pedantic-errors \
    -fsyntax-only -DZR_AREA14_EXTENDED -fconstexpr-steps=9000000 \
    -Idev/c200/gate14 -Idev/c200/color -Idev/c200/area14 \
    -x c++ dev/c200/area14/area14_contract.inc
)
```

## 本次结果与限制

1. 从固定上游的 240 个文件重建八层，逐层改动 16、4、5、2、3、2、2、8 个路径，另复制各层的新增文件。最终 261 个文件逐字节一致，其中 QEMU 目录 146 个。最后一层还核对了反向应用、恢复原树和重复应用被拒绝。
2. 两套 Clang 均通过 C11 接口、C++17 基础和扩展编译期检查。对七种比例各取小图首、中、尾两行，用独立的输出坐标算法对照 1,896 个线性 RGB 和亮度位置、474 对色度。颜色变换和色度平均复用原实现，不能当作独立色彩标定。两套工具链各自拒绝全部 37 个单点缺陷变体。
3. 重新编译板级模型和 18 个 C++ 图像单元，复用另 562 个直接链接的目标文件、生成源码和依赖库。在相同的链接相对路径下，两次生成的 macOS ARM64 宿主均为 16,964,208 字节且逐字节相同。Mac 本地签名检查不涉及相机签名。保留 6 条原有编译告警。
4. 三个改动的 Python 文件通过语法和 Ruff E9、F 检查。用对应模块搜索路径时，Pyright 从原来的 26 条诊断降到 24 条，按文件和消息对照没有新增。离线复核页检查了 33 个元素、内容安全策略、内嵌样式、脚本和两版登记摘要。未执行应用程序，未获取原生菜单截图，也没有实测性能或图像质量。
