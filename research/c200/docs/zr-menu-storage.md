# ZR C 2.00 语言列表和设置恢复

2026-12-30 UTC · [逐版来源和摘要](../dev/c200/airdrop/menu-sources.json) · [原生选择接口](../dev/c200/integrated/zr_native_menu.h) · [主程序与模拟器](zr-language-review.md) · [名称与标识分开保存](zr-language-names.md)

**先读本次冷启动的机内实选项，再讨论设置恢复。** 载入设置后出现的语言不能单独证明重启保持，能恢复一个选项也不能证明机身允许选择所有语言。尚未取得授权 MAIN 和同源机身资料，没有观察到本机的菜单、语言数量或重启结果。

## 哪些设置能保存

复核[原先的保存表结果](zr-nov28.md)，33 个版本的保存页摘要和语言行有无均与[原清单](https://github.com/tonyxiahua/ZR-XLAB/blob/b512828240114f6e4c8b450cc0e1782733a9670c/research/c200/evidence-nov28/guide-tables.json)一致。这次对[官方指南](https://onlinemanual.nikonimglib.com/zr/)逐版补查「重设所有设定」，合计核对 66 页。只查正文，页面侧栏有同名菜单。原记录统计整个表体，以下只计设定菜单分组。

| 核对项 | 包括简体中文版的 32 版 | 日文版 |
| --- | --- | --- |
| 保存表中设定菜单所占行数 | 26 | 25 |
| 管理用户设定与时区和日期之间 | [有语言行](https://onlinemanual.nikonimglib.com/zr/zh-cn-prc/09-06-33.html) | [没有该行](https://onlinemanual.nikonimglib.com/zr/ja/09-06-33.html) |
| 重设时保留 | [语言、时区和日期](https://onlinemanual.nikonimglib.com/zr/zh-cn-prc/09-06-34.html) | [仅列时区和日期](https://onlinemanual.nikonimglib.com/zr/ja/09-06-34.html) |

逐页在正文表格中核对设定组、前后行和语言单元格，再读重设页的首段。29 版的首个加粗标签与保存表语言名一致。哈萨克语、波兰语和葡萄牙语各有用词或词形差异。日文版的第二个加粗标签来自备份建议，不属于保留项。电源指示灯节能项在日文版另用一组编辑编号，直接比较编号会多算一处功能差异。页面编辑编号不能用作机身标识。

[尼康说明](https://onlinemanual.nikonimglib.com/zr/zh-cn-prc/09-06-04.html)明确指出原销售地影响可用语言。[日本支持页](https://nij.nikon.com/support/faq/products/article?articleNo=000060296)提到当地 ZR 默认仅有日语及服务中心的多语言变更服务。指南未说明跨地区载入会改变可选范围。销售地未知时应保留未知，固定语言也可以是有效观察。32 版指南、32 套新增文案和机身可选列表要分别计数。

## 先分清文件和操作

- [机身菜单设定](https://onlinemanual.nikonimglib.com/zr/en/09-06-33.html)以 `NCSET***` 保存，双卡按照片主插槽选择，限同型号，改名后不能载入。可能含图像注释、版权、IPTC 和最近使用项目，应仅在本地保留。视频文件类型、画面尺寸和帧频、图像区域及 ISO 设定列在表内。表格不能证明存在机内 S-Log3、3:2 读出或双增益融合。
- [U1 至 U4](https://onlinemanual.nikonimglib.com/zr/en/18-03.html#18-03_015)的当前值和「管理用户设定」中保存的值都会进入备份。载入会覆盖各位置的设定。之后「放弃更改」回到备份中的已存值，不能找回载入前的本机状态。重设所有设定还会清除用户信息，不应用于验证语言。
- [NX MobileAir 导入](https://nikonimglib.com/nxmoba/onlinehelp/en/10_menu_01.html)列出 ZR，Android 可存最多 20 组，所查帮助页说明 iOS 暂不支持此功能。[导出](https://nikonimglib.com/nxmoba/onlinehelp/en/10_menu_02.html)到手机文件夹可得到 BIN 格式菜单文件。导出到相机会覆盖卡上已有的菜单设定，仍需机内另行载入。扩展名相同不能把它当作主程序、机身参数镜像或固件更新包。
- [SnapBridge 的 ZR 支持表](https://nikonimglib.com/snbr/onlinehelp/en/compatible_cameras_44.html#zr)分别列出了简易拍摄设定和固件传输。[简易拍摄设定](https://nikonimglib.com/snbr/onlinehelp/en/easily_create_settings_and_apply_35.html)重置范围限该功能可配置的项目。[固件传输](https://nikonimglib.com/snbr/onlinehelp/en/downloading_new_firmware_to_the_camera_33.html)要求插卡、电量至少 80%、已配对且连接蓝牙，通过 Wi-Fi 传送后仍需机内确认。帮助页所述从 0% 重新开始只针对下载和传输，不是写入中断后的修复手段。
- [原厂版本页](https://onlinemanual.nikonimglib.com/zr/zh-cn-prc/09-06-35.html)列出下载中心、SnapBridge 和尼康云创。[C 2.00 发布说明](https://downloadcenter.nikonimglib.com/en/download/fw/611.html)列明起始版本为 C 1.01 至 1.11。这些资料没有提供在 C 2.00 上安装同版本自定义包、签名或救援恢复的方法。

## 独立库怎样保留本次选择依据

1. 每次冷启动新建会话，串行使用同一个控制器。空闲或回放时调用 `zr_language_read_native`。还要保留名称和方向时改用 `zr_language_read_names`，一次读数同时决定新增文案和显示列表。只接受适配器已确认生效的选项。启动偏好和当前光标不算。
2. 传入空存储可询问容量。`SPACE` 只给出所需指针数和字节数，清空输出视图，不写两块缓冲区，旧选择失效。再次调用会取得新读数，所需容量可能变化。调用者需设合理内存上限，空间不足时不截断、不猜选项。
3. 在 `FOLLOWING` 或 `UNMAPPED` 时才使用副本。当前标识和每个列表标识分别按原拼写复制，顺序和一基序号均保留。固定语言只复制当前标识。无草译时仍可显示原生选项，需另验字形。缓冲区由调用方独占，不能与适配器、状态或输出结构重叠。
4. 从显示到选择返回，保持副本和存储不变。只有明确选中某行且控制器空闲才将 `&copy.view` 和行号交给 `zr_language_select_native`。先重新读取比对，再由适配器原子核对并请求一次。请求后再读完整列表，同时对照显示副本，避免共享缓冲区复用掩盖选项变化。结果不确定时重新观察，禁止自动重试。
5. 外部设定可能已变时，在空闲或回放调用 `zr_language_forget` 使旧选择和新增文案失效，成功后再读。繁忙时延后处理，不能继续沿用旧显示。该接口本身不载入文件、不写机身。冷启动须另建会话。

## 将来怎样验收

| 阶段 | 需要单独记录的事实 |
| --- | --- |
| 原生菜单冷启动 | 同一会话观察版本、菜单往返和实选项。记录来源、顺序、可否选择，确认观察前没有载入备份或应用拍摄设定。 |
| 逐项切换 | 对每个原厂可选项记录切换前后读数、字形、截断、回退路径和再次冷启动的结果。只读语言和有草译但本机不可选的语言分列。 |
| 设置恢复 | 若有独立获准的恢复测试，分别记录主卡、用户设定位置、载入前后读数和冷启动读数。保留前一次结果，不能用恢复后结果补空。 |

[菜单取证工具](../dev/c200/menu-review/capture.ts#L175-L184)的现有基线要求两次观察均关闭虚拟 SD 卡。该流程的设置日志不能证明读过 `NCSET`，也不能覆盖真机存储、更新或恢复测试。这次只做了公开资料核对、编译期检查与静态分析，没有运行客体或接触相机。 另见[同屏标记和跨启动核对](zr-menu-continuity.md)。
