# ZR C 2.00 在没有旧启动记录时复用机身资料

**目前仍未进入尼康原生菜单。** 本机有原厂升级件，缺获准使用的独立 MAIN 和同一台机身的六项资料。本页说明在已有这些输入的情况下，怎样把旧研究工具的准备能力接到 GUI29 菜单流程。没有生成固件，不能刷写。

## 原始记录和今天的差别

核对 [zr-gui 到 12 月 29 日的提交](https://github.com/kaconAh/zr-gui/commits/5d6c120dba52b3dd1d20010b188c6033467cc36e/)共 17 个。前 12 个在该路径下没有 `tools/prepare_firmware.py`。从 [12 月 15 日首版](https://github.com/kaconAh/zr-gui/blob/4fe4c789905744196f6d0845e966e6e23e1db326/tools/prepare_firmware.py#L129-L166)到 [12 月 29 日版本](https://github.com/kaconAh/zr-gui/blob/5d6c120dba52b3dd1d20010b188c6033467cc36e/tools/prepare_firmware.py#L129-L166)，后五个提交的这份文件 SHA-256 都是 `ccdee65ea27241821de5e3bbb38f607d7d78e58c0d6457fd4e186d53c4fcb883`。五版都要求先有独立 MAIN。[原作者的 11 月 29 日清单](https://github.com/tonyxiahua/ZR-XLAB/blob/f80ad885131dbbaabd9d6292f7b83b951af68157/docs/zr-qemu-c200-inputs.md#L114-L127)也从本机已有文件开始。没有找到作者获得 MAIN 的可复现步骤。

旧流程仅在临时目录中[重建文件并核对参数](../dev/c200/native/inputs.py)。目录随旧流程结束清理。GUI29 的原生菜单服务每次启动都需要重新读取 `launch.json`。[新增入口](../dev/c200/native/menu_set.py)在另一个私有目录保留同一份启动配置，供同一组语言切换、保存和重启复核。原文件不写回，MAIN 只按原路径引用。

| 手中的材料 | 可做的事 |
| --- | --- |
| 仅原厂更新件 | 核对更新件身份。其长度为 118,069,856 字节，无法满足独立 MAIN 的 89,067,221 字节和整文件摘要要求。 |
| 仅 [上游示例](https://github.com/kaconAh/zr-gui/blob/5d6c120dba52b3dd1d20010b188c6033467cc36e/tests/launch-fixture.json) | 26 个参数，零个资源加载项。示例缺少完整配置所需的十对参数。 |
| 现成 MAIN 和已有启动记录、十项资源及色条 | 按[已有目录流程](zr-gui-dec29.md#p0-先关掉英语偏好)检查原记录。不要删除已有记录或重新生成清单来回避不匹配。 |
| 现成 MAIN 和同机身的六个已准备文件，缺启动记录 | 可使用下文的新入口。须确认授权、版本和同机来源。无需再提供整份机身镜像。 |

## 六项指已准备的完整文件

[上游的资源定义](https://github.com/kaconAh/zr-gui/blob/5d6c120dba52b3dd1d20010b188c6033467cc36e/tools/prepare_firmware.py#L88-L113)包含固定尾部和填充。请保留文件原名。不能用原始局部数据、登记表、空文件或其他机身的文件补齐。

| 文件 | 字节数 |
| --- | ---: |
| `device-parameters.bin` | 1,265,664 |
| `resource-13.bin` | 131,072 |
| `resource-56.bin` | 786,432 |
| `resource-5a.bin` | 917,504 |
| `resource-0c.bin` | 2,490,368 |
| `resource-43.bin` | 256 |
| **合计** | **5,591,296** |

[11 月的八项配置](https://github.com/tonyxiahua/ZR-XLAB/blob/11b78ca18fc61a0556a8e0de6d7a674ddcaabf5e/research/c200/dev/c200/d25/compat.py#L15-L25)和这六项的计数口径不同。旧 `64` 包含设备参数段和固定尾段，当前分为两个加载项。旧配置还缺 `0c`，`56` 的取材范围也有差异。不能只换文件名。是否有机身项可以省略，需要另做原生启动对照。

本入口只补缺失的三项固定数据、所选 MAIN 对应的默认设置和固定色条。已有的同名文件须通过复核。检查包含文件长度、适用的头部、非单值正文及尾部和确定性内容。`5a` 和 `0c` 缺少可区分来源的固定开头。全部通过也无法证明六项资料来自同一台相机。

## 复核流程

以下命令只适用于有获准输入的本地环境。本次未执行。使用 [GUI29](zr-gui-dec29.md) 及[菜单启动增量](zr-menu-boot.md)已准备好的可信副本。令 `ROOT` 指向本研究目录，`GUI` 指向该宿主目录，`MAIN` 指向原版独立程序，`GROUP` 指向同机资料目录。保留本地文件、输出和记录的私密性。先只检查输入。

```sh
python3.12 -I -S -B "$ROOT/dev/c200/native/menu_set.py" \
    --gui "$GUI" --main "$MAIN" --resources "$GROUP"
```

检查通过后才在本机创建全新目录。使用支持硬链接和 Unix 权限的本地临时存储，避开同步目录、版本库和存储卡。失败时保留原件，不使用任何不完整的输出。

```sh
PRIVATE=$(mktemp -d) &&
python3.12 -I -S -B "$ROOT/dev/c200/native/menu_set.py" \
    --gui "$GUI" --main "$MAIN" --resources "$GROUP" --stage-in "$PRIVATE" &&
BUNDLE="$PRIVATE/bundle" &&
python3.12 -I -B "$GUI/zrui/c200_inputs.py" \
    --record "$BUNDLE/launch.json" --main "$MAIN" --directory "$BUNDLE"
```

十个加载项合计 7,995,648 字节，加色条共 56,316,192 字节，不含 MAIN 和记录。入口在写完副本后再查完整性、输入变化和目录身份，最后以独占方式建立记录。记录中的摘要只供本地一致性核对，不能替代来源证明。宿主再次检查通过后，按[冷启动步骤](zr-gui-dec29.md#p0-先关掉英语偏好)核对原生 C 2.00 版本页、光标和返回，再按[原厂语言流程](zr-language-review.md)逐项检查菜单、实选标志及重启保持。

## 验证边界

GUI29、Main10、Grid14 应用相同的菜单增量后，准备工具、输入检查器、服务、菜单回执模块和示例记录分别逐字节一致。GUI29 在准备工具的主入口增加私有核对清单，主入口之前的声明与上游一致。本地核对了十个文件的顺序和长度总和。三个 Python 模块通过 Python 3.12 语法编译、Ruff 和 Pyright。未运行新增程序，未用机身数据进行端到端验证，也未观察尼康菜单、录像、安装或恢复。
