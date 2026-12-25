# Nikon ZR C 2.00　11 月 28 日的版本对照和同进程启动

2026-12-24（美国太平洋时间）

**仍未找到公开可复现且获许可的独立 `eg2210_0200i0.b` 或同版托管运行环境。** 两处本地目录只匹配到机身更新件。尼康应用进程 0 个，原生菜单 0 帧，C 2.00 版本页和语言列表均未在本机确认。没有改动更新包、写卡、接机或刷写。

## 能从 11 月 28 日确认什么

[ZR-XLAB 上一轮核对](zr-nov28.md)定位到标注 11 月 28 日的一条记录，同一行写了更新件 `ZR__0200.bin` 和结果文件 `eg2210_0200i0.b`。该日记录另有 MAIN 长度。日期来自作者笔记，不代表文件当日已公开。没有从中核实到独立 MAIN 的完整指纹。

这次增加了另一个项目同日的[文件清单](https://github.com/Anasshlaibi/nikon-zr-opengate-lab/blob/277bdd9fb9dbd8d6fca6e6cc9bea92609c8cc02c/firmware/original/MANIFEST.json#L28-L49)。从 `d83e1bf` 到 `277bdd9`，9 个可达提交的清单均为同一个 Git 文件对象 `571cf205`。这是一份声明的 9 个版本位置，不能当作 9 次独立测量。仓库创建时间为 11 月 28 日 01:07 UTC，首个提交的时间戳为 00:05 UTC，无法据此证明谁先完成、谁提供过文件或首次上线时间。

| 输入 | 长度（字节） | 11 月 28 日新增清单的记录 | 另行交叉核对 |
| --- | ---: | --- | --- |
| ZR C 2.00 机身更新件 | 118,069,856 | 第 31–32 行有长度和完整 SHA-256 | 本机原厂件检查前后一致 |
| ZR C 2.00 独立 MAIN | 89,067,221 | 第 35 行有长度，该版本条目缺 MAIN 指纹 | [ZR-XLAB 11 月 29 日表格](https://github.com/tonyxiahua/ZR-XLAB/blob/f80ad885131dbbaabd9d6292f7b83b951af68157/docs/zr-qemu-c200-inputs.md#L30-L35)与 [zr-gui](https://github.com/kaconAh/zr-gui/blob/fb2815b6c8a584e8e0d8a00fe18af24964ebd915/docs/firmware-files.md#L5-L12)对其长度和完整指纹的声明相同 |
| ZR C 1.11 独立 MAIN | 88,157,349 | 第 46、48 行的长度和指纹属于旧版 | [上游 zr-qemu](https://github.com/WonderLantern/zr-qemu/blob/a188b3726b91eab6ae7ea217d0550f62887d10cf/docs/zr-inputs.md#L5-L10)、[11 月 28 日分支的同一表格](https://github.com/admbe/zr-qemu/blob/657f22fc52c54bb28ffb70e2ed33b17811f35a92/docs/zr-inputs.md#L5-L10)和 ZR-XLAB 旧版列均匹配 |
| Z8 C 3.11 独立 MAIN | 81,807,709 | 无 | [Z8 模拟器输入表](https://github.com/WonderLantern/z8-qemu/blob/c24e33460ab311b8b120b19ba25f532ccef1b391/docs/firmware.md#L3-L16)与 Z8 原厂对照报告对应 |

这排除了两种误读。清单第 32 行的 SHA-256 对应整个更新件，第 48 行的 SHA-256 对应旧程序。两者都不能拿来验证 C 2.00 MAIN。六份材料中有两份文档逐字节相同，详见[行号、提交和文件指纹](../evidence-portable/documents.json)。文档中的相同声明仍不能证明 28 日与 29 日使用了同一份文件。

[11 月 29 日存放说明](https://github.com/tonyxiahua/ZR-XLAB/blob/f80ad885131dbbaabd9d6292f7b83b951af68157/docs/zr-qemu-c200-inputs.md#L114-L128)将 MAIN 列作本地已有的输入。[当时的版本页记录](https://github.com/tonyxiahua/ZR-XLAB/blob/f80ad885131dbbaabd9d6292f7b83b951af68157/notes/sessions/2026-11-29-d2-5-firmware-version-page.md#L13-L28)还涉及机身输入与控制器时序。zr-gui 读入已备好的主程序，校验完整指纹后再处理配套资料。Z8 的[两批菜单报告](zr-main-input.md#z8-记录能证明到哪一步)分别记录更新件、独立程序和画面。本轮按照含 10 个标签的索引重读验证记录，按内容去重有 20 份，重算结果和归档一致。两批共八组，涉及七对不同的更新件与独立程序，同一动作对应的画面指纹完全相同。故本次把输入身份、实际装载、执行状态和屏幕响应分别核对。

## 公开途径

- [尼康下载中心](https://downloadcenter.nikonimglib.com/zh-cn/download/fw/611.html)提供机身更新件。[开源披露](https://imaging.nikon.com/imaging/oss/en/download/ZR_v2.00.html)和[开发套件目录](https://sdk.nikonimaging.com/apply/)中未找到可直接启动的 ZR C 2.00 独立程序或厂商托管的同版模拟器。SDK 目录列出的远程控制和图片处理用途不能证明存在固件运行环境。
- [Z8 项目的八次发行](https://github.com/XinmiaoZhao/NikonFirmwarePatch/releases)有 23 个附件，GitHub 对 23 个都列出了 SHA-256。完整附件的指纹均不等于本次两份 C 2.00 目标文件的指纹。未下载或展开附件，不推断其内部文件。[ZR 请求](https://github.com/XinmiaoZhao/NikonFirmwarePatch/issues/75)在检查时仍开放，回复数为 0。
- 同日新增清单所在仓库的固定版本共有 38 个文件，最大的为 1,001,979 字节。另一个 zr-qemu 分支相对上游改动四个文件，输入说明的内容不变。两处都没有找到单独发行的目标程序。详见[公开元数据快照](../evidence-portable/channels.json)。结论限于核过的公开材料。

## 从登记到菜单

[新版启动入口](../dev/c200/five/live.py)在同一个 QEMU 进程内做以下核对。此前的 `--load-only` 仍只做暂停登记并退出。

1. 自动查找下载目录时，核对 `eg2210_0200i0.b` 和 `main-c200.bin` 两个专用文件名。通用文件名 `main.bin` 仅在项目的专用位置、显式文件或指定目录中检查。显式指定文件或目录时不向其他目录回退。只有完整长度和指纹匹配的独立 C 2.00 MAIN 可以继续，C 1.11 和机身更新件分别提示并排除。
2. 仅在输入和本地构建通过核对后，在临时目录准备无卡、无网络、不保存设置的配置。应用入口请求 QEMU 暂停启动。zr-gui 显示 `running` 只说明前端连接成功，还需 QMP 报告 `prelaunch`、虚拟时间为零、内屏零帧，以及独立程序和配套文件的路径、长度和登记范围符合计划。
3. [同进程检查](../dev/c200/main_source/cold.py)在暂停后再次核对临时文件内容，再允许继续执行。观察结束时复核进程对象、控制连接、运行状态、虚拟时间推进和登记表。登记检查只涉及文件与地址范围，不读取客体内存。
4. `--menu` 只验设定列表高亮移至相邻行再回到原标签。`--version` 在同一会话中增加版本页两次 C 2.00 读数与返回。`--survey-languages auto` 在上述步骤通过后仅观察可见语言选项。任何一步失败都不记作已通过完整验收。

## 实测范围

[自写 ARM64 程序](../dev/c200/main_source/paired.S)读取自写的数字序列，文件与目标 MAIN 等长。三个布局都不装入 `0C`。第一种只装一个 131,072 字节的计数槽，第二种再加载 10 个公开片段，第三种用自写数字占据原先八个登记位置。八个位置只复验加载表和执行顺序，不含原厂机身记录，也没有模拟五项机身资料的语义。

| 在每套模拟器上独立运行 | 只用 `09` 槽 | 另加公开片段 | 八个测试槽 |
| --- | ---: | ---: | ---: |
| 登记的配套字节 | 131,072 | 3,010,593 | 5,505,280 |
| 正常对照完成，同一进程复核通过 | 1 | 1 | 1 |
| 登记后改变一位，执行前停止 | 2 | 3 | 3 |
| 正式内屏等待到期，零帧、零按键 | 1 | 1 | 1 |

正常对照各读满 131,072 字节，完成信号 1 次。变化对照分别针对测试程序、第二个文件和有额外加载项时的最后一个文件，均未发出继续执行请求。空屏对照等满至少 130 秒，只能确认未看到内屏和菜单。第一套[冷启动](../evidence-portable/first-cold.json)和[空屏](../evidence-portable/first-blank.json)与第二套[冷启动](../evidence-portable/cold.json)和[空屏](../evidence-portable/blank.json)除构建指纹外相同。两套共 28 次虚拟机进程，全部用于自写程序。

[本机十项预检](../evidence-portable/retry.json)与上述实验分开。下载目录和工作区分别匹配一份原厂更新件。显式把下载件交给启动器时，结果为 `official_update`。其余七项都核实了模拟器，因缺独立 MAIN 停下，全部十项都返回 2，没有创建相机进程。完整配置还缺 `13`、`43`、`56`、`5A`、`64` 的同机资料。两种不带真实机身资料的布局能否启动原厂应用仍未知。

## 复验方法

在本目录的上一级使用 Python 3.12。第一行不联网、不启动模拟器。第二行只重取六份固定文档和清单的 Git 历史。第三行运行离线测试，需要 pytest。

```sh
python3.12 -I -B dev/c200/main_source/verify_cold.py evidence-portable
python3.12 -I -B dev/c200/main_source/verify_cold.py evidence-portable --online
python3.12 -I -B -m pytest -q tests/test_zr_cold_start.py
```

[本机独立编译](zr-five-model.md#独立复验包中保留本机构建)后可用[启动器](../dev/c200/main_source/launch.command)。无参数、一个文件或一个目录均只做核对。`--verify-cold` 离线复核七份记录。`--public-inputs` 另行重读六份文档及清单历史。`--cold-test` 跑 11 项自写程序实验。`python3.12 -I -B dev/c200/main_source/cold_controls.py --blank` 另测三个正常等待期限，需约七分钟，均不接收相机文件。

只有已持有独立文件且获准用于模拟器时，才使用 `--version --main 本机文件` 尝试菜单和版本。可加 `--only09` 对照初期布局，或单独加 `--prepared 同机资料目录` 对照现版完整输入。工具校验内容身份，使用许可须另行确认。公开报告不包含更新件、独立 MAIN、机身资料、私有路径或可刷写包。

仍需独立验证 P0 全部原厂语言的销售地区覆盖、字形、切换、重启保持及切回。模拟器上的一次成功也无法确认机身升级、录放和恢复。
