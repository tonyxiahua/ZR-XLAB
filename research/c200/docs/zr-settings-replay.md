# ZR C 2.00 设置回放与原生语言核对

2026-12-30 UTC · [启动条件](zr-six-inputs.md) · [采集改动](../dev/c200/menu-replay/menu-replay.patch) · [回放核对](../dev/c200/menu-replay/settings_replay.py) · [静态检查](../dev/c200/menu-replay/verification.json)

**未启动尼康 MAIN，未验证任何地区的语言保持。** 第 4 版截图回执将模拟器收到的设置、确实报告的回放条数和屏幕上的实选标记分开记录。原厂升级包、验算用例和本页工具均不能用来进入原生菜单或刷写。

[第 5 版](zr-boot-registration.md)保留本页全部设置回放核对，并在加载器内核对首次复位前的输入。复核重启保持时使用同一版回执。

## 最近分叉能否补齐 MAIN

- [zr-qemu 的公开分叉](https://github.com/WonderLantern/zr-qemu/forks)本次只列出 zr-gui。其[输入说明](https://github.com/kaconAh/zr-gui/blob/5d6c120dba52b3dd1d20010b188c6033467cc36e/docs/firmware-files.md)仍要求自备 C 2.00 主程序和机身资料。zr-airdrop 的主分支仍在 [59548f2](https://github.com/kaconAh/zr-airdrop/tree/59548f2c22db7ca12cb0c7918e92a7ac5ad0c055)，公开分叉列表为空。
- Z8 作者的 [Fenestra 配置](https://github.com/XinmiaoZhao/Fenestra/blob/beb374009575e62a4461f9b25e18cd9a7ac10208/targets/nikon-zr.json)标的是 C 1.10 更新件，另列不支持 C 1.11。[验证说明](https://github.com/XinmiaoZhao/Fenestra/blob/beb374009575e62a4461f9b25e18cd9a7ac10208/docs/validation.md#L35)也只列旧 ZR。另查 J-X-C-Z 的四份独立目录树，五份共同的 ZR 目标均为 Git 对象 `65172370dd04dc44bb7cdbbe44e6a7f42d7b36a7`。新增 [C 2.01](https://github.com/J-X-C-Z/Fenestra/blob/0e16d534876b45909196e7c65f95fec4c981319f/docs/validation.md#L45) 对应 Z6III。
- [TianyiTwT](https://github.com/TianyiTwT/Fenestra-EXPEED6/tree/4e375cd96538760515b5cf560018fb4674b5008c) 和 [ZacharyHu0](https://github.com/ZacharyHu0/Fenestra/tree/4e375cd96538760515b5cf560018fb4674b5008c) 的发行分支指向同一旧提交。后者的 Zf 移植分支也指向它。上游 [560cc5b](https://github.com/WonderLantern/Fenestra/blob/560cc5bb86fde3d26621f9e254af46b09037b1a2/docs/validation.md#L46-L49)报告了通用虚拟机检查，完整相机验证仍是 ZR C 1.10 与 Z9 C 5.32。[输入要求](https://github.com/WonderLantern/Fenestra/blob/560cc5bb86fde3d26621f9e254af46b09037b1a2/README.md#L35-L42)从已有 MAIN 开始。

这些检查限于可公开读取的版本、引用及说明。没有找到获准分发、可直接用于 ZR C 2.00 整机模拟的输入。没有取回第三方固件、机身资料或发布请求。

## 为什么文件相同仍需核对回放

[宿主保存过程](https://github.com/kaconAh/zr-gui/blob/5d6c120dba52b3dd1d20010b188c6033467cc36e/zrui/settings_save.py#L189-L285)等待客体自行关机并验证保存。新进程随后要把模拟器的追加记录重放到本次虚拟介质。以往只检查保存件摘要与新进程的启动输入是否一致。[模型的回放代码](https://github.com/kaconAh/zr-gui/blob/5d6c120dba52b3dd1d20010b188c6033467cc36e/qemu/nikon-z9-lab.c#L2295-L2330)会报告回放操作数，也会报告没有旧文件。[安静模式](https://github.com/kaconAh/zr-gui/blob/5d6c120dba52b3dd1d20010b188c6033467cc36e/qemu/nikon-z9-lab.c#L307-L386)默认过滤这两行。新入口只额外保留这个前缀，其他模式不变。

1. 原生菜单服务从空的私有目录开始。首轮要求没有旧设置文件。每次启动前，采集器读取本地设置日志，核对记录边界、条数和 SHA-256。再次启动时，验证上次启动读入的全部内容仍是新日志的完整前缀。
2. 只接收本次进程、本次目录和预期文件对应的报告。先收回放信息，再观察模型和 LCD。没有旧日志也必须看到对应报告。缺失、重复、计数不同或启动变化时，不能据此出具完整回执。不会把报告中的私有路径、设置区地址、代数或数据写入截图回执。
3. 保存关联必须来自原生关机保存并重启的同一任务。额外核对保存件、实际新增字节、前次输入、程序实例及新启动的输入摘要。普通手动重启可保留画面，不能自动建立这条关联。
4. [离线复核页](zr-language-review.md#离线核对原生菜单)同时核对前后两个进程、回放与取样的时间顺序、输入组、列表和实选记录。第 1 至 3 版回执仍可查看，不计入第 4 版重启保持。若抄录了切换且关机保存没有新写完的设置区，保留两次屏幕判读，不计作保存后保持。

回放条数表示模拟器处理的操作数。一次写入可能拆成多条，而且部分记录与语言无关。即使关机时有新的完整设置区，也不能只凭数量判断其中的语言。录入实选标记、检查字形、切回和地区取证仍然必要。报告来自本地进程，不能证明真机写入或抵抗伪造。

### 一个有用的反例

按上游[格式和保存算例](https://github.com/kaconAh/zr-gui/blob/5d6c120dba52b3dd1d20010b188c6033467cc36e/tests/test_zrui_settings_save.py#L17-L65)手工计算。每条操作有 16 字节头，只有编程操作另计数据。大设置区为 12 条 712 字节，小设置区为 6 条 616 字节，关机头为 11 条 692 字节，时钟为 1 条 80 字节。

| 算例 | 已有条数 | 新增条数 | 新增字节 | 累计条数 | 累计字节 | 本次完成的设置区 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 新写两个设置区 | 6 | 30 | 2,100 | 36 | 2,716 | 2 |
| 仅关机头和时钟 | 29 | 12 | 772 | 41 | 2,792 | 0 |
| 仅时钟 | 29 | 1 | 80 | 30 | 2,100 | 0 |

首例新增长度恰好等于末例的累计长度。末例能通过上游的完整保存检查。把新增字节当成累计值，或者只看保存成功，都可能误判。这里仅核对上游测试源码的长度与预期，未运行这些算例。

## 仅在宿主源码副本上复建

从 [GUI29](zr-gui-dec29.md) 加[拍照启动](zr-menu-boot.md)后的干净副本开始。亦可使用已包含这两层的 Main10、Grid14 或 HEVC 组合。`ROOT` 为含 `dev/c200` 的研究目录，`GUI` 为要验证的副本。先按[清单](../dev/c200/menu-replay/verification.json)核对基线文件。已经有第 4 版时不要再次叠加。

```sh
D="$ROOT/dev/c200/menu-replay"
git -C "$GUI" apply --check --whitespace=error-all "$D/menu-replay.patch"
git -C "$GUI" apply --whitespace=error-all "$D/menu-replay.patch"
cp "$D/settings_replay.py" "$GUI/zrui/"
make -C "$ROOT/dev/c200/menu-review" -f build.mk OUT="$(mktemp -d)"
```

四套副本都检查了正向应用、重复拒绝、反向还原原文件、静态编译、QEMU 模型源码和原有 macOS 构建清单。额外复制的模块单独核对，反向应用补丁不会删除它。采集端两个模块的 Pyright、Ruff 结果为零。服务文件原有 29 项 Pyright 和 43 项 Ruff 诊断，去掉位置后种类和内容不变。当时的页面检查了编译、语法、28 个元素引用和嵌入内容。[后续版本](zr-menu-continuity.md)在 33 个元素引用上复核，并检查同一服务的画面序号。没有运行自写程序、模拟器、页面或接机。
