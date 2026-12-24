# Nikon ZR C 2.00　复查 11 月 29 日的版本页

2026-12-23 本机复验 · 分支 `zr-d25-ui` · 无卡、无真机

**本机还没进入尼康原生菜单。** 目前可以重编模拟器，校验历史八项配置，在独立 ARM64 程序中复现实验性的姿态应答、机身初始化和按键接收。两条输入路径都缺可直接加载的 C 2.00 MAIN 和配套机身资料。已核对[原厂更新文件](https://downloadcenter.nikonimglib.com/zh-cn/download/fw/611.html)，没有把它当作可执行镜像。机内 S-Log3、语言和 Open Gate 均待实测。

## 找到的原始线索

| 阶段 | 记录中实际报告的结果 | 仍然不能推出的结论 |
|---|---|---|
| [首次 C 2.00 启动](https://github.com/tonyxiahua/ZR-XLAB/blob/f80ad885131dbbaabd9d6292f7b83b951af68157/docs/zr-qemu-c200-boot.md#L16-L49) | MAIN 和 `09` 经过四核、语言及显示初始化。第 14 次姿态写入后，下一次访问令 QEMU 在约 4.0477 虚拟秒暂停 | 只装 `09` 能进菜单 |
| [重新编译](https://github.com/tonyxiahua/ZR-XLAB/blob/f80ad885131dbbaabd9d6292f7b83b951af68157/notes/sessions/2026-11-29-c200-opengate-toolchain.md#L32-L34) | 笔记写明修改了 `zr_orientation_transfer()`，重新编译后到达 10.0058 虚拟秒，有 5,975 次写入、5,948 次静止样本读取 | 原修改使用的确切返回值、读取长度或源码 |
| [D1 全量](https://github.com/tonyxiahua/ZR-XLAB/blob/f80ad885131dbbaabd9d6292f7b83b951af68157/notes/sessions/2026-11-29-c3-and-d1-qemu-boot.md#L26-L33) 与 [D2.4 取景](https://github.com/tonyxiahua/ZR-XLAB/blob/f80ad885131dbbaabd9d6292f7b83b951af68157/notes/sessions/2026-11-29-d2-4-shooting-ui.md#L21-L41) | `09` 开启视频选项时走外显。恢复默认值后内屏已开启，全 12 项仍无可见像素。改用 8 项，报告 1280 × 800、315 帧和 318 次时钟计数 | 只撤去 `0C` 就能解决。12 到 8 还同时撤去了 `0A、0B、0D` |
| [D2.5 版本页](https://github.com/tonyxiahua/ZR-XLAB/blob/f80ad885131dbbaabd9d6292f7b83b951af68157/notes/sessions/2026-11-29-d2-5-firmware-version-page.md#L13-L24) | 八项 `ui`，主机 54.303 秒，虚拟 19.847845 秒，550 帧、553 次计数。记录了日文版本页、C 2.00 和 PPM 指纹 | 本机已经复现，或当时的完整命令、二进制与配置仍可取得 |

我核对了 [ZR-XLAB 公共版本](https://github.com/tonyxiahua/ZR-XLAB/blob/f80ad885131dbbaabd9d6292f7b83b951af68157/README.md)的三次提交。首个快照后仅 README 发生变更。三棵树均未包含 D2.5 原始 JSON、最终 PPM、旧资源清单、MAIN 或模拟器板级 C 文件。笔记所列早期提交 `777d734`、`5f957b9`、`6f0cca0` 在此次公开仓库查询中均未解析到，当前提交能解析。没有证据说明旧文件现在还可访问。历史笔记和后来代码里重复出现的同一张图片的摘要，只算一条历史线索。

### MAIN 怎么交给模拟器

[输入笔记](https://github.com/tonyxiahua/ZR-XLAB/blob/f80ad885131dbbaabd9d6292f7b83b951af68157/docs/zr-qemu-c200-inputs.md#L32-L42)列出了 `eg2210_0200i0.b`，另在[路径记录](https://github.com/tonyxiahua/ZR-XLAB/blob/f80ad885131dbbaabd9d6292f7b83b951af68157/docs/zr-qemu-c200-inputs.md#L112-L119)中写了 `payloads/official-2.00/`。文件为 **89,067,221 字节**，完整 SHA-256 与[现版工具](https://github.com/kaconAh/zr-gui/blob/fb2815b6c8a584e8e0d8a00fe18af24964ebd915/tools/prepare_firmware.py)约定一致。本机 `ZR__0200.bin` 是 118,069,856 字节的更新文件。

[旧调用端](https://github.com/tonyxiahua/ZR-XLAB/blob/f80ad885131dbbaabd9d6292f7b83b951af68157/tools/zr_mcu_peer.py#L1864-L1884)要求单独的 `--firmware`、资源目录和清单。[会话对象](https://github.com/tonyxiahua/ZR-XLAB/blob/f80ad885131dbbaabd9d6292f7b83b951af68157/tools/zr_qemu_session.py#L309-L346)用 `-kernel` 传入主程序，另按十六进制编号升序过滤资源，并为每项创建独立加载器。D2.5 没有附当次实际命令或 MAIN 全文件摘要。这条调用路径有源码支持，具体那次加载的字节仍不能独立确认。

### 姿态模型的可验证范围

[问题分析](https://github.com/tonyxiahua/ZR-XLAB/blob/f80ad885131dbbaabd9d6292f7b83b951af68157/docs/open-gate-c200-plan.md#L8-L17)提出缺少 I²C 失败应答。比较了 [zr-qemu](https://github.com/WonderLantern/zr-qemu/blob/a188b3726b91eab6ae7ea217d0550f62887d10cf/qemu/nikon-z9-lab.c#L6099-L6162) 到 [zr-gui](https://github.com/kaconAh/zr-gui/blob/fb2815b6c8a584e8e0d8a00fe18af24964ebd915/qemu/nikon-z9-lab.c) 历史上修改过共享板文件的 7 个版本，相关函数文本相同。没有从这些版本找到旧机本地修订。

新写的 [orientation-nack.diff](../dev/c200/d25/orientation-nack.diff) 只改 QEMU 外设，默认关闭。实验入口显式开启。仅在零号寄存器组选中、指针随之移到 `0x77`、无待处理收发且有合法长度时，按控制器现有规则置 NACK。没有替设备填写接收字节、补写采样值或声称成功。客体决定如何清除状态、重试或退出。相邻位置与异常请求仍按严格模式处理。用 `--stock-orientation` 可以在同一机型上单独关掉这个假设。

### 机身控制器与按键

- [旧控制器调用](https://github.com/tonyxiahua/ZR-XLAB/blob/f80ad885131dbbaabd9d6292f7b83b951af68157/tools/zr_mcu_peer.py#L1258-L1303) 的顺序是电源、电池、时钟、初始按键。默认启动等待为 20 秒，电源后另等 1 秒。[计时函数](https://github.com/tonyxiahua/ZR-XLAB/blob/f80ad885131dbbaabd9d6292f7b83b951af68157/tools/zr_mcu_deliver.py#L83-L100)用主机时间。旧版[时钟及拨杆初值](https://github.com/tonyxiahua/ZR-XLAB/blob/f80ad885131dbbaabd9d6292f7b83b951af68157/tools/zr_mcu_frames.py#L104-L165)在默认调用下分别为 0、0。
- [新版控制器](https://github.com/kaconAh/zr-gui/blob/fb2815b6c8a584e8e0d8a00fe18af24964ebd915/qemu/nikon-z9-lab.c#L10943-L10984)默认相应值为 1、2。[新版定时器](https://github.com/kaconAh/zr-gui/blob/fb2815b6c8a584e8e0d8a00fe18af24964ebd915/qemu/nikon-z9-lab.c#L11096-L11190)使用 200 毫秒和 50 毫秒的虚拟时间。改写的 [peer-timing.diff](../dev/c200/d25/peer-timing.diff) 用首次活动时钟及第一帧通道释放来近似旧脚本的两个起点。原脚本按应用运行进度同步，两个起点未证明等价。本轮没有接入旧固件调试器或修改应用。
- D2.5 记录的路径为 **MENU ×4 → 左 → 下 ×4 → 右 → 上 → 右**。成功前最多尝试六次。后来的[公开实现](https://github.com/tonyxiahua/ZR-XLAB/blob/f80ad885131dbbaabd9d6292f7b83b951af68157/tools/zr_mcu_peer.py#L1537-L1597)已改成最多十次。当前取六次，识别到高亮立即停，延迟到第六次也会再取样。仅在内屏与双向通信有效、扫描和合成持续推进、曝光信息清晰、未录制且无菜单高亮时重试。取景稳定等待用 1.5 秒主机时间，按住时长参考[旧按键循环](https://github.com/tonyxiahua/ZR-XLAB/blob/f80ad885131dbbaabd9d6292f7b83b951af68157/tools/zr_mcu_peer.py#L1446-L1466)的 0.35 秒虚拟时间，另设主机超时。
- 真正验收需要同一进程的实时画面、可响应的设定菜单、高亮固件版本行、两次读到标题及 C 2.00、最后返回同一行。保存匿名按键、焦点、行号与帧计数。是否与旧 12 键吻合、是否与旧 PPM 摘要吻合单独记录。未启用录像、快门、确认或升级操作。

## 不装 0x0C 的两种输入

按[旧表](https://github.com/tonyxiahua/ZR-XLAB/blob/f80ad885131dbbaabd9d6292f7b83b951af68157/tools/zr_c200_resources.py)和[现版机身准备工具](https://github.com/kaconAh/zr-gui/blob/fb2815b6c8a584e8e0d8a00fe18af24964ebd915/tools/prepare_firmware.py)逐段对过，旧八区总长 **5,505,280 字节**。两条路径都先按长度和完整 SHA-256 核对独立 MAIN。对机身资料能查格式、声明和字节范围，不能凭这些证明其来源、所属机身和与历史数据的一致性。

| 旧项 | 旧区字节数 | 用已准备的现版文件做兼容实验时 |
|---|---:|---|
| `09` | 131,072 | 来自匹配的 MAIN。核对 `0x124` 原值为 0，异常则停止，不改值 |
| `13` | 131,072 | 需要 `resource-13.bin` |
| `43` | 256 | 需要 `resource-43.bin` |
| `50` | 131,072 | 公开固定项 |
| `56` | 786,432 | 需要完整的 `resource-56.bin`。新版主体 282,620 字节，另有规定尾部。旧表列的内容区长 786,428，不能只给主体或任意补齐 |
| `5A` | 917,504 | 需要 `resource-5a.bin` |
| `62` | 2,097,152 | 公开固定项 |
| `64` | 1,310,720 | 需要 `device-parameters.bin` 的 1,265,664 字节。新版 `resource-64.bin` 只覆盖其后 45,056 字节的固定尾部 |

- **旧格式**由 [stage.py](../dev/c200/d25/stage.py) 读取 `build/c200-roms/c200-roms-manifest.json` 与同目录的八个已准备文件。清单就算列出十二项，也只按八项核对文件名、地址、长度、摘要和边界。忽略清单中的命令，只用固定配置重建参数。`0A、0B、0C、0D` 都不打开。
- **现版格式**由 [compat.py](../dev/c200/d25/compat.py) 在 `--prepared` 下从同级 `zr-gui/firmware` 取上表五份已准备且同一机身的文件。经校验的公开固定项可由上游规则提供。仅在临时目录组装八区。这里的“五份”是该兼容实验的输入清单。没有证据说明它们在启动过程中逐一必需或合在一起就充分。原来的标准十项入口仍要求六份机身文件。
- 两种方式都允许明确指定 `--main 文件 --folder 目录`。若未指定主程序，按旧路径、已准备目录、同级工具目录和下载目录约定文件名核对，独立 MAIN 的完整 SHA-256 为 `3816aedfb282d43a789621a7ace741ef3c2696ea318c35a29f2fdac214682978`。`--check` 只检查输入，`--stage-only` 再验证临时文件和最终命令。两者均不开始客体执行。
- 现有资料不满足任一方式的输入要求。[尼康公开的开源组件](https://imaging.nikon.com/imaging/oss/en/download/ZR_v2.00.html)及[开发者资料](https://sdk.nikonimaging.com/information/en/)中，此次没有查到供这套模拟器直接使用的完整 MAIN 及同机配套资料。没有使用更新文件替代、拼造机身标定、借用 Z8 参数或连接机身。

## 板级实测

固定 [zr-qemu](https://github.com/WonderLantern/zr-qemu/blob/a188b3726b91eab6ae7ea217d0550f62887d10cf/README.md) 和 [zr-gui](https://github.com/kaconAh/zr-gui/blob/fb2815b6c8a584e8e0d8a00fe18af24964ebd915/README.md) 的版本。三组各有四个基础构建，另各有一个先发后收实验构建。`stock` 仅做主机构建适配，`nack` 加入可选姿态模型，`bridge` 采用新版内置机身控制器与可选姿态模型，`timed` 再加旧时序假设。四核、1,024 MiB、无卡，无网络服务和持久设置。新控制器遇到未建模的访问就暂停。旧启动脚本的 27 个基础属性和 18 个界面属性在现版 192 项中值均相符，控制器、触控和自动时钟来自新版。没有恢复旧虚拟机。

每组的 `--lab` 包含以下 80 次独立 QEMU 进程。

| 次数 | 测了什么 | 观察 |
|---:|---|---|
| 4 | 八个短文本标记，缺主程序 | 四个构建均在缺内核处退出，退出码 1 |
| 4 | 暂停启动，登记八个短标记和自写空闲程序 | 八个加载位置和顺序正确，无 `0C`。虚拟时钟 0，没有加载八个真实资源区 |
| 2 | 暂停加载公开的 `50、62` | 两项共 2,228,224 字节。另核对 `64` 固定尾部，不加载其机身内容 |
| 63 | 自写 [姿态测试](../dev/c200/d25/retry.S) 和单步对照 | 选择寄存器组后的目标读取收到 NACK，可清状态和重试。1、6、32 字节请求，最多十次重试。相邻位置等反例仍暂停。逐个改变六个取样字节中的一个，接收端均识别差异 |
| 7 | 自写 [按键接收程序](../dev/c200/d25/receiver.S) | 4 次初始化和 24 次按下或松开按预期到达。分别改错第 1、5、10、12 键时均未通过。以旧预期接收新时钟，在第三帧停止确认 |

| 构建组 | 80 次总耗时 | 旧时序首次收到电源 | 电池相对延迟 | 12 次按住的虚拟时长 |
|---|---:|---:|---:|---:|
| 首组 | 48.065 秒 | 20.064 秒 | 1.017 秒 | 350.94–362.11 毫秒 |
| 独立重编 | 52.730 秒 | 20.080 秒 | 1.011 秒 | 352.20–364.48 毫秒 |
| 源码重新登记 | 46.308 秒 | 20.065 秒 | 1.000 秒 | 353.55–367.84 毫秒 |

时钟从主机启动测试的采样点开始，包含进程及观察开销。整组耗时不能当成相机启动时长。上述实验中姿态取样计数也用于自写接收程序的进度回报。它不代表机身实际姿态。

### 旧记录中的 6 和 30 怎样解释

[D2.4](https://github.com/tonyxiahua/ZR-XLAB/blob/f80ad885131dbbaabd9d6292f7b83b951af68157/notes/sessions/2026-11-29-d2-4-shooting-ui.md#L31-L39) 单独报告模式 9 已确认、一次电池查询应答和收 6 发 21。[D2.5](https://github.com/tonyxiahua/ZR-XLAB/blob/f80ad885131dbbaabd9d6292f7b83b951af68157/notes/sessions/2026-11-29-d2-5-firmware-version-page.md#L15-L23) 报告收 30 发 22。这是两次运行，不能直接当成连续日志。对照了[旧脚本](https://github.com/tonyxiahua/ZR-XLAB/blob/f80ad885131dbbaabd9d6292f7b83b951af68157/tools/zr_mcu_peer.py#L784-L815)和[新版模型](https://github.com/kaconAh/zr-gui/blob/fb2815b6c8a584e8e0d8a00fe18af24964ebd915/qemu/nikon-z9-lab.c#L10986-L11052)的应答逻辑。

每组另跑 8 次 `--dialog`。自写的[测试端](../dev/c200/d25/dialog.S)只在虚拟控制器上发送固定请求，逐字比较两个应答的每一字节。先做四个初始化事件，若请求匹配再做十二次按键。测试顺序为本次设计。

| 对照 | 从测试程序发出 | 模拟器给程序的总事件 | 程序确认数 |
|---|---:|---:|---:|
| 不查询 | 0 | 28 | 28 |
| 仅查模式、仅查电池，各一次 | 1 | 29 | 29 |
| 两次都查，先模式、先电池、旧时序先模式，各一次 | 2 | 30 | 30 |
| 只改期望的模式值或电池值，各一次 | 1 | 5 | 4，未发送按键 |

这说明四个初始事件、两个应答、二十四个按键变化足以在公开模型上产生 30 个接收事件。两种查询顺序都能得到这个数。**没有恢复历史的 22 次发送或其先后次序**。以上两项实验三组共记录 264 次独立进程对照，相机应用启动 0 次，相机 LCD 实测 0 帧。旧图的亮暗判据在三张公开插图上都会通过，加入曝光信息、菜单和录制判别后，只有取景示例符合重试 MENU 的静态画面条件。插图只作识别测试。

### 电池后先由哪一端发送

这个差异在总数里看不出来。[旧脚本初始化](https://github.com/tonyxiahua/ZR-XLAB/blob/f80ad885131dbbaabd9d6292f7b83b951af68157/tools/zr_mcu_peer.py#L721-L730)先邀请应用发送，[电池事件之后的代码](https://github.com/tonyxiahua/ZR-XLAB/blob/f80ad885131dbbaabd9d6292f7b83b951af68157/tools/zr_mcu_peer.py#L1274-L1299)把时钟和按键留在待收队列里。[发送完成处理](https://github.com/tonyxiahua/ZR-XLAB/blob/f80ad885131dbbaabd9d6292f7b83b951af68157/tools/zr_mcu_peer.py#L1032-L1051)再启动接收。[现版控制器](https://github.com/kaconAh/zr-gui/blob/fb2815b6c8a584e8e0d8a00fe18af24964ebd915/qemu/nikon-z9-lab.c#L11096-L11147)在有待收消息时优先交付。若两端都等另一方先发，模拟器可以在运行，通信却没有进展。

新增独立构建 [tx-first.diff](../dev/c200/d25/tx-first.diff)，只在电源和电池已经发出、程序尚未发送第一帧时改变调度。没有伪造首条请求。开关默认关闭，`--tx-first` 在已复验的专用构建中开启。旧的程序观察点用外设收发计数近似。旧笔记没有注明原程序第一帧的种类。

| 程序何时准备发送 | 电池后控制器先邀请发送 | 控制器先交付时钟 |
|---|---|---|
| 第二条初始化之后 | 完成。先查模式或先查电池均为收 30 发 2 | 收 2 发 0，控制器邀请程序接收，余 1 条排队 |
| 第四条初始化之后 | 收 2 发 0，控制器邀请程序发送，余 2 条排队 | 完成。收 30 发 2 |

同一个构建开关交叉测试，每组 5 次。首轮开发测试未在主机超时前达到虚拟时长阈值。改为间隔轮询后保持原判据，两次采样之间至少经过 250 毫秒虚拟时间，方向、队列和计数需保持不变。六个交叉等待实测为 252.49–267.84 毫秒。三组五次顺序对照分别耗时 130.798、131.013、131.850 秒。实际入口退出前也会观察同一状态，只报告方向。**这只能说明自写程序可以重现相互等待。未确认原厂应用在这里等待。**

三组各记录 80＋8＋5 次，共 **279 次**。发送次数比旧记录少 20 次，不能据此确认历史请求的内容。旧记录的 550 帧和本机的 0 帧要分开看。

## 本机怎样复验

工作区的 `outputs/ZR-D25-八项启动.command` 和项目中的入口相同。双击先核对输入，满足条件才尝试菜单。仅复核可用下列命令。每行独立运行，当前缺少输入的检查返回 2，依赖错误或异常返回 1。

```sh
dev/c200/d25/launch.command --check
dev/c200/d25/launch.command --prepared --check
dev/c200/d25/launch.command --tx-first --check
dev/c200/d25/launch.command --lab
dev/c200/d25/launch.command --dialog
dev/c200/d25/launch.command --order-check
dev/c200/d25/launch.command --compare
.venv/bin/python -I -B dev/c200/d25/verify.py build/checks/zr-d25/evidence
```

- `--lab` 和 `--dialog` 可加 `--repeat-build` 选择第二组或 `--local-build` 选择本机重新登记的第三组。`--order-check` 在同一个已登记构建里切换先后的顺序。三类板级测试均不接受任何相机资料。
- `--compare` 从本机公开 Git 历史和三个公开示例图重做核对。需已有 `build/checks/zr-d25/ZR-XLAB.git`、`build/checks/zr-authors/work/zr-gui.git` 的历史对象和同级公开仓库。八项配置和自写实验本身无需两个历史缓存。离线验证九份记录时不需要任何 Git 仓库、影像或 QEMU。
- 确有授权的完整资料时，先用 `--tx-first --stage-only`，再用 `--tx-first --run --json`。旧格式和现版格式各自保持 `--folder`、`--main` 和 `--prepared` 取值一致。先固定八项，单独去掉 `--tx-first` 比较时序，再用 `--stock-orientation` 关闭 NACK 假设。`--bridge` 用于新版控制器参考，不能和 `--tx-first` 同时使用。只读查看时不下发相机操作。应用会话仅允许 MENU 和方向键，输出不含原始画面、机身内容或主机路径。
- 若能进版本页，后续应固定相同条件，单独对照 `0C`，再核对各语言及重启保留。S-Log3 要看机内的曲线、色域和实拍，不以菜单名为证。Open Gate 还要看 3∶2 主片上下视角、实际帧和机内录放。此次未接机、改原厂包、刷写或恢复电脑转码。

### 在另一套开发环境重编

本轮为 Apple Silicon macOS、Python 3.12，需本机 Apple 命令行工具、Git、Homebrew LLVM 和[上游构建工具](https://github.com/kaconAh/zr-gui/blob/fb2815b6c8a584e8e0d8a00fe18af24964ebd915/README.md#L39-L48)，包括 Ninja、Meson、pkgconf、GLib、Pixman、DTC、jpeg-turbo、x264、x265 与 FFmpeg。实时画面另用系统 Swift/Vision、`/opt/homebrew/bin/tesseract` 及英、日、简中、繁中语言数据，显示窗口需 ffplay。直接运行脚本要求项目自有 `.venv/bin/python`。链接器提示本机 GnuTLS 按 macOS 27.2 编译，本次目标为 27.0。实测可运行，其他系统未验证。

1. 使用含本分支源码和 [ZR-XLAB 历史提交](https://github.com/tonyxiahua/ZR-XLAB/blob/f80ad885131dbbaabd9d6292f7b83b951af68157/README.md)的完整项目，同级仓库中要有 [zr-qemu 固定提交](https://github.com/WonderLantern/zr-qemu/blob/a188b3726b91eab6ae7ea217d0550f62887d10cf/README.md) 和 [zr-gui 固定提交](https://github.com/kaconAh/zr-gui/blob/fb2815b6c8a584e8e0d8a00fe18af24964ebd915/README.md)。在临时目录按哈希核对公开脚本和无卡修订，保留原始检出。
2. 在新环境的项目根目录按需执行下列命令。脚本使用[官方 QEMU 10.2.4 源码](https://download.qemu.org/qemu-10.2.4.tar.xz)，固定 SHA-256 为 `821b545b92f165e57dddccac5077d76d4d436a226595b8813ad59306bbfd0746`。首次联网准备源码和上游依赖后可本机重建，脚本不会覆盖已经登记的构建。

```sh
.venv/bin/python -I -B dev/c200/d25/qualify.py
.venv/bin/python -I -B dev/c200/d25/qualify.py --order
dev/c200/d25/launch.command --lab --local-build
dev/c200/d25/launch.command --dialog --local-build
dev/c200/d25/launch.command --order-check
```

3. 新环境的二进制摘要可能不同。只有本地编译、跑完测试、检查来源及文件状态后才可选择。`--local-build` 与 `--tx-first` 使用各自的独立目录。登记结果不代表已运行原厂应用。

有一次 `--compare` 的本机文字识别结果不完整，程序按预期停止。单独检查以及随后两次正式入口复跑均与收录的 `comparison.json` 一致。该次异常的根因未确认。编译期间变更自写程序也触发过源码摘要检查，保留检查并从一致的版本重新编译、登记。以上失败尝试不计入表内的正式对照。

本次完整离线回归 849 项及 52 个子测试通过，4 项因旧 Lima 虚拟机回执缺失或旧预检条件未满足跳过。压缩包含本轮源码、测试与九份匿名记录，未包含相机资料、历史画面、模拟器二进制或虚拟机。
