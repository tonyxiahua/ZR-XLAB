"""Nikon ZR C 2.00 public source comparison, simulator tests and isolated MAIN trial."""

import argparse
import json
import os
import subprocess
import sys
from copy import copy
from pathlib import Path

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from dev.c200.five import layout, live
from dev.c200.native import guide, inputs
from dev.c200.native import source as s

LAB = s.ROOT / "build/checks/zr-model"
ITEMS = tuple(f"{i:02X}" for i in layout.FIVE)


def arguments(argv=None):
    p = argparse.ArgumentParser(
        allow_abbrev=False, description="ZR C 2.00 五项参数对照。默认只读预检。"
    )
    mode = p.add_mutually_exclusive_group()
    for option, help_text in (
        ("check", "检查独立 MAIN 和本地模拟器。缺主程序返回 2。"),
        ("stage-only", "在临时目录核对加载片段，不启动 QEMU。"),
        (
            "load-only",
            "仅让 QEMU 暂停装载，核对 MAIN 与配套文件登记后退出，不运行机内代码。",
        ),
        ("menu", "尝试进入设定菜单，移动一行再返回。"),
        ("compare-five", "在首轮菜单成功后逐项对照，并再做一次基线。"),
        ("version", "另验固件版本页和返回。"),
        ("verify", "离线复核先前的实验记录。"),
        ("authors", "从本机缓存核对公开来源和前端设置。"),
        ("public", "从固定公开修订重做来源和前端设置核对。"),
        ("lab", "只用自写程序重做 152 组外设实验。"),
        ("boundary", "只用自写程序验证 43 的两个候选位置和 0D 定时器。"),
        ("frontend", "用自写程序复跑六组前端对照。"),
        ("blank", "用自写程序核对空屏被拒绝。正常等待至少 130 秒。"),
        ("span-test", "自写等长 ARM 程序检查 QEMU 装载和末字节反例。不使用相机文件。"),
    ):
        mode.add_argument("--" + option, action="store_true", help=help_text)
    mode.add_argument(
        "--languages",
        nargs="?",
        const="auto",
        choices=("auto", *guide.TITLES),
        help="先核对 C 2.00，再只读观察语言列表首页。参数只选识字模型，不设置机身语言。",
    )
    mode.add_argument(
        "--survey-languages",
        nargs="?",
        const="auto",
        choices=("auto", *guide.TITLES),
        help="同一进程内检查菜单往返、C 2.00 和语言列表逐行回环。只移动高亮，不选定语言。",
    )
    main = p.add_mutually_exclusive_group()
    main.add_argument(
        "--main", type=Path, help="合法持有、获准在模拟器使用的独立 C 2.00 MAIN。"
    )
    main.add_argument(
        "--main-dir",
        type=Path,
        help="仅在指定的本地目录中按完整指纹查找获授权的独立 MAIN，可改名。",
    )
    p.add_argument(
        "--only09",
        action="store_true",
        help="按旧项目最初的输入清单，仅加载 MAIN 和默认 09。",
    )
    p.add_argument(
        "--prepared", type=Path, help="基线对照。另行核对五项同机现版成品所在目录。"
    )
    p.add_argument(
        "--simulate",
        choices=ITEMS,
        type=str.upper,
        help="基线对照中仅将这一项改为公开片段。",
    )
    p.add_argument(
        "--omit",
        choices=ITEMS,
        type=str.upper,
        action="append",
        default=[],
        help="从公开片段中去掉一项，可重复。不适用于基线对照。",
    )
    p.add_argument(
        "--level", choices=layout.LEVELS, help="开关对焦分组和取景分组。默认 off。"
    )
    p.add_argument(
        "--plain", action="store_true", help="不装计数插件，比较计数对时序的影响。"
    )
    p.add_argument("--no-view", action="store_true", help="不显示实时 LCD 窗口。")
    p.add_argument("--json", action="store_true", help="输出匿名 JSON。")
    a = p.parse_args(argv)
    if a.survey_languages:
        a.languages = a.survey_languages
    a.self_test = (
        a.verify
        or a.authors
        or a.public
        or a.lab
        or a.boundary
        or a.frontend
        or a.blank
        or a.span_test
    )
    if a.self_test and (
        a.level
        or a.main
        or a.main_dir
        or a.prepared
        or a.omit
        or a.simulate
        or a.plain
        or a.no_view
        or a.only09
    ):
        p.error("资料复核和自写程序实验不接收相机文件或启动参数。")
    if a.simulate and not a.prepared:
        p.error("只替换一项需指定 --prepared 目录。")
    if a.compare_five and (a.only09 or a.omit or a.simulate or a.plain):
        p.error("五项对照从完整基线开始，并需要启用计数。")
    if a.only09 and (a.prepared or a.omit or a.level not in (None, "off")):
        p.error("早期 09 对照不接收其他加载项或可选分组。")
    if len(set(a.omit)) != len(a.omit) or (a.omit and a.prepared):
        p.error("不得重复排除同一项或在基线对照中排除项目。")
    a.level = a.level or "off"
    return a


def execute(a, report):
    if a.languages:
        report["language_probe"] = {
            "ocr": a.languages,
            "status": "not_started",
            "candidate_codes": [],
            "complete_inventory_confirmed": False,
            "change_requested": False,
            "persistence_verified": False,
        }
        if a.survey_languages:
            report["language_probe"].update(scan_cycle=True, cycle_returned=False)
    if a.self_test:
        if a.span_test:
            from dev.c200.main_source import span

            report.update(span.run())
            return 0
        from dev.c200.five import boundary, frontend, lab, provenance, verify

        if a.verify:
            report.update(verify.all_files(LAB / "evidence"))
        elif a.authors or a.public:
            value = provenance.fresh() if a.public else provenance.run()
            verify.authors(value)
            report.update(value)
        elif a.lab:

            def progress(i):
                if not a.json:
                    print(f"已完成 {i} / 152 组", file=sys.stderr, flush=True)

            value = lab.run(progress=progress)
            verify.experiment(value, board=value["board_sha256"])
            report.update(value)
        elif a.boundary:
            value = boundary.run()
            verify.timers(value, board=value["board_sha256"])
            report.update(value)
        else:
            value = frontend.run(negative=a.blank)
            verify.front(value, negative=a.blank, board=value["board_sha256"])
            report.update(value)
        return 0
    if a.main_dir is not None:
        from dev.c200.five import main_folder

        selected, search = main_folder.locate(a.main_dir)
        report["directory_check"] = search
        if selected is None:
            report.update(
                schema="zr-main-folder/1",
                stage="directory_check",
                can_stage=False,
                process_created=False,
                native_menu_confirmed=False,
                responsive_menu_confirmed=False,
            )
            return 1 if search["incomplete"] else 2
        a = copy(a)
        a.main = selected
    if a.main is not None:
        # A clean checkout can identify an explicit input even before the
        # locally qualified emulator and zr-gui have been installed. The live
        # path still verifies the actual file again at selection and staging.
        status = inputs.classify(Path(os.path.abspath(a.main.expanduser())))
        if status != "verified_main" or not a.compare_five:
            report.update(
                schema="zr-main-identity/1",
                stage="main_identity"
                if status != "verified_main"
                else "checking_runtime",
                main=status,
                can_stage=False,
                process_created=False,
                native_menu_confirmed=False,
                responsive_menu_confirmed=False,
            )
        if status != "verified_main":
            return 2
    if a.compare_five:
        from dev.c200.five import series

        return series.compare(a, report)
    return live.camera(a, report)


def describe(report):
    print("Nikon ZR C 2.00　五项机身参数对照")
    if report.get("schema") == "zr-loader-span/1":
        print(
            "两组直接装载和一组前端自测均读到末尾，三次仅改末字节的反例均被识别。自测没有使用相机文件。"
        )
    if "directory_check" in report:
        status = report["directory_check"]
        print(
            f"指定目录  C 2.00 MAIN {status['verified_main']}  原厂更新件 {status['official_update']}  同长度但指纹不同 {status['same_size_other']}"
        )
        if status.get("legacy_c111_main"):
            print(f"另有旧版 C 1.11 MAIN {status['legacy_c111_main']} 份，已排除。")
        if status["incomplete"]:
            print("部分目录或候选文件未能本地读取，不能视为完整检查。")
        if not status["verified_main"]:
            print("未找到可用的独立 MAIN，未回退到其他目录。")
    if "trials" in report:
        print(
            "单项操作  " + ("替换成公开片段" if report["prepared"] else "去掉公开片段")
        )
        for trial in report["trials"]:
            label = {"baseline": "首次基线", "repeat": "复测基线"}.get(
                trial["trial"], trial["trial"]
            )
            status = {
                "round_trip": "设定列表相邻行往返",
                "missing_input": "缺少合格输入",
                "lcd_timeout": "等待内屏超时",
            }.get(trial.get("outcome"), "记录不完整")
            print(label + "  " + status)
        for group, values in report.get("groups", {}).items():
            print(
                group
                + "  未知区去重读取字节数（首轮、单项、复测）  "
                + " / ".join(map(str, values["observed_unique_bytes"]))
            )
        if not report["complete"]:
            print("未形成可比较的两次基线和五次单项结果。")
    elif "history" in report:
        print(
            "公开来源核对通过。两位作者登记的 MAIN 指纹相同。原版的 16 组路径对照均未生成 MAIN。"
        )
        print("五项共 2,494,687 字节没有公开内容。没有启动固件。")
    elif report.get("schema") == "zr-five-boundary/1":
        print("26 组分组边界对照通过。采用加载表的 43 位置，未使用笔记里的组起点。")
    elif "records" in report:
        print(
            "152 组自写 ARM 对照通过。128 组全量比较，7 组缺件，14 组姿态，1 组空闲，2 组跨界。"
        )
    elif "cases" in report:
        print(
            "自写程序的空屏被菜单检测拒绝。"
            if len(report["cases"]) == 1
            else "6 组自写程序前端对照通过。"
        )
    elif "verified_files" in report:
        print(f"已离线复核 {report['verified_files']} 份记录。")
    if "main" in report:
        print(
            "主程序  "
            + {
                "verified_main": "完整指纹匹配",
                "missing": "缺少独立的 eg2210_0200i0.b",
                "official_update": "选择的是机身更新件，不能作为独立 MAIN 装载",
                "legacy_c111_main": "完整指纹匹配 C 1.11 旧版，已排除，不能用于 C 2.00",
                "other_size": "文件长度与已登记的 C 2.00 MAIN 不符",
                "other_fingerprint": "长度相符，完整文件指纹与 C 2.00 MAIN 不符",
                "unreadable": "无法核对，请使用可读的本地普通文件",
            }.get(report["main"], "文件不匹配")
        )
        if report.get("download") == "official_update":
            print("下载件  ZR__0200.bin 完整指纹匹配，只用于核对身份")
        if report.get("configuration") == "only09":
            print("输入对照  仅 MAIN 和默认 09，保持本机时序假设")
        if "partial_groups" in report:
            print(
                "机身项  "
                + (
                    "仅有公开片段或复位值  " + " ".join(report["partial_groups"])
                    if report["partial_groups"]
                    else "另验同机成品"
                )
            )
        if report["stage"] == "main_identity":
            print("尚未检查模拟器和机身资料。")
        elif report["stage"] == "checking_runtime":
            print("主程序身份通过，本机模拟器检查未完成。")
        else:
            print(
                "启动前  "
                + (
                    "独立输入预检通过"
                    if report["can_stage"]
                    else "缺少合格输入，停在预检"
                )
            )
        if report["stage"] == "command_validated":
            print("已在私有临时目录核对加载参数。")
        if "cpu_access" in report:
            print(
                "虚拟 CPU 读过的未知区字节数  "
                + "  ".join(
                    f"{k[:2]}={v['unique']}"
                    for k, v in report["cpu_access"].items()
                    if k.endswith("_unknown")
                )
            )
        if report.get("counter_status") == "incomplete":
            print("计数记录不完整，不能据此判定是否读取。")
    if "cold_start" in report:
        boot = report["cold_start"]
        if boot["same_process_at_end"]:
            print("同一进程通过暂停登记、文件复核、运行和观察后的再次核对。")
        elif not boot["resume_requested"]:
            print("模拟器停在暂停检查，没有请求执行主程序。")
        elif not boot["running_confirmed"]:
            print("已请求执行，尚未确认运行状态。")
        else:
            print("同一进程从暂停进入执行，未完成观察后的核对。")
    if report.get("stage") == "paused_verified":
        data = report["registration"]
        print(
            f"QEMU 暂停登记通过  主程序 {data['kernel_registered_bytes']:,} 字节，另有 {data['other_files']} 个输入。未运行尼康程序。"
        )
    elif report.get("load_only"):
        print("暂停装载检查没有完成，未运行尼康程序。")
    elif report.get("native_menu_confirmed"):
        print("已确认同一会话中的菜单、C 2.00 版本页和返回。")
    elif report.get("responsive_menu_confirmed"):
        print("已确认设定列表中相邻行往返，未核对版本页。")
    elif report.get("process_created"):
        print("已创建模拟器进程，未确认原生菜单响应。")
    elif "history" not in report:
        print("未启动尼康主程序，未进入原生菜单。")
    if "language_probe" in report:
        probe = report["language_probe"]
        print(
            ("本次配置语言列表巡检  " if probe.get("scan_cycle") else "语言列表首页  ")
            + {
                "not_started": "未开始",
                "searching": "未能核实入口",
                "not_observed": "未观察到语言项",
                "disabled": "未确认该项可用",
                "opening": "未确认列表",
                "inconclusive": "语言页、行序或回环证据不足",
                "observed": "两次读到的候选项  " + " ".join(probe["candidate_codes"]),
            }.get(probe["status"], "未核实")
        )
        print("没有切换语言，完整列表及重启保持未验。")
    if "error" in report:
        print("停止原因  " + report["error"])


def main(argv=None):
    a = arguments(argv)
    report = {}
    try:
        code = execute(a, report)
    except (
        s.Stop,
        RuntimeError,
        OSError,
        EOFError,
        ValueError,
        KeyError,
        TypeError,
        IndexError,
        subprocess.SubprocessError,
    ) as exc:
        code = 1
        probe = report.get("language_probe")
        if probe and probe["status"] == "observed":
            # A late failure, including closing the session, invalidates the survey.
            probe.update(status="inconclusive", candidate_codes=[])
            if probe.get("scan_cycle"):
                probe["cycle_returned"] = False
        report.update(
            error=str(exc)
            if isinstance(exc, s.Stop)
            else "依赖、文件或运行状态未通过核对。",
            native_menu_confirmed=False,
            responsive_menu_confirmed=False,
        )
    if a.json:
        print(json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True))
    else:
        describe(report)
    return code


if __name__ == "__main__":
    raise SystemExit(main())
