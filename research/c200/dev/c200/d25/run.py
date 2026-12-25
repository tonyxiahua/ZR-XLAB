"""Isolated, cardless D2.5 experiment. Only an authenticated MAIN can start the menu path."""

import argparse
import json
import os
import subprocess
import sys
import time
from dataclasses import replace
from pathlib import Path

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from dev.c200.d25 import archive, compat, navigation, profile, stage, verify
from dev.c200.native import host, inputs, screen, vision
from dev.c200.native import source as s
from dev.c200.resources import board


def arguments(args=None):
    parser = argparse.ArgumentParser(
        description="ZR C 2.00 八项菜单实验。默认先核对，资料齐备后才会启动。",
        allow_abbrev=False,
    )
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument(
        "--check", action="store_true", help="只读检查。输入不完整时返回 2。"
    )
    modes.add_argument(
        "--stage-only", action="store_true", help="仅在临时目录核对文件和启动选项。"
    )
    modes.add_argument(
        "--run", action="store_true", help="先核对，资料齐备时尝试进入菜单。"
    )
    modes.add_argument(
        "--menu-check",
        action="store_true",
        help="尝试进入设定菜单，移动一行并返回，不进子菜单。",
    )
    modes.add_argument(
        "--lab", action="store_true", help="只运行自写 ARM 对照和加载检查。"
    )
    modes.add_argument(
        "--dialog", action="store_true", help="只用自写程序核对模式、电池应答和按键。"
    )
    modes.add_argument(
        "--order-check", action="store_true", help="用同一构建交叉验证首个发送时机。"
    )
    modes.add_argument(
        "--compare", action="store_true", help="核对本地历史源码与公开示例图。"
    )
    parser.add_argument(
        "--repeat-build",
        action="store_true",
        help="用独立重编版本复跑 --lab 或 --dialog。",
    )
    parser.add_argument(
        "--bridge", action="store_true", help="以新版机身控制器的默认时序作对照。"
    )
    parser.add_argument(
        "--tx-first",
        action="store_true",
        help="在电池和时钟之间等待程序首次发送。需独立登记的顺序控制构建。",
    )
    parser.add_argument(
        "--local-build",
        action="store_true",
        help="使用 qualify.py 在本机编译并通过测试的版本。",
    )
    parser.add_argument(
        "--stock-orientation",
        action="store_true",
        help="保持其他设置，关闭姿态 NACK 假设。",
    )
    sources = parser.add_mutually_exclusive_group()
    sources.add_argument(
        "--prepared",
        action="store_true",
        help="使用已准备的 zr-gui 配套输入，单独测试八项格式兼容性。",
    )
    sources.add_argument(
        "--default09",
        action="store_true",
        help="旧档缺少 09 时，核对清单与七项成品，临时使用独立 MAIN 的原始内屏默认项。",
    )
    parser.add_argument("--main", type=Path, help="已有合法独立 C 2.00 MAIN。")
    parser.add_argument(
        "--folder",
        type=Path,
        help="已有旧版清单和八项文件的目录，或 --prepared 配套目录。",
    )
    parser.add_argument("--no-view", action="store_true", help="不显示实时 LCD 窗口。")
    parser.add_argument("--json", action="store_true", help="只显示匿名记录。")
    a = parser.parse_args(args)
    if a.repeat_build and not (a.lab or a.dialog):
        parser.error("独立构建对照需使用 --lab 或 --dialog。")
    if a.tx_first and (a.bridge or a.local_build):
        parser.error("首个发送时机实验单独选用已登记的顺序控制构建。")
    if a.local_build and (a.repeat_build or a.compare or a.order_check):
        parser.error("本机构建不与第二套构建或历史资料核对混用。")
    if (a.lab or a.compare or a.dialog or a.order_check) and (
        a.main
        or a.folder
        or a.bridge
        or a.no_view
        or a.prepared
        or a.default09
        or a.stock_orientation
        or a.tx_first
    ):
        parser.error("实验及公开资料核对不接收相机输入或启动选项。")
    return a


def check_ui(no_view, ocr="auto"):
    s.need(no_view or os.access(screen.VIEWER, os.X_OK), "缺少实时 LCD 播放器。")
    languages = subprocess.check_output(
        [screen.TESS, "--list-langs"],
        timeout=10,
        env=s.CLEAN,
        text=True,
        stderr=subprocess.DEVNULL,
    ).splitlines()
    s.need(set(screen.LANGS[ocr].split("+")) <= set(languages), "本地识字语言不完整。")
    return frozenset(languages)


def check_optional_models(q, pr):
    """Read board settings back. Never force a language or a video boot."""
    props = host.properties(["-M", pr.machine])
    disabled = (
        "zr-ui-english-model",
        "zr-no-standby-model",
        "zr-boot-video",
        "zr-lens-af",
        "zr-extended-shutter-model",
        "zr-lens-attached",
    )
    for key in disabled:
        s.need(board.get(q, key) is False, "与隔离实验无关的机身选项意外开启。")
    for key in ("zr-pdaf-model", board.LV):
        s.need(
            board.get(q, key) is (props.get(key, "off") == "on"), "分组模型开关不符。"
        )


def observe(
    machine,
    root,
    pr,
    kind,
    report,
    no_view,
    *,
    fragments=None,
    start=None,
):
    # Normal D2.5 sessions always require exactly eight banks. The independent
    # sparse model supplies its exact ordered loader tuple instead.
    if fragments is not None:
        s.need(
            kind == "timed"
            and pr.tx_first
            and fragments == pr.banks
            and (
                3 <= len(fragments) <= 11
                or (len(fragments) == 1 and report.get("configuration") == "only09")
            )
            and fragments[0].number == 9,
            "实验加载列表不匹配。",
        )
    required = 8 if fragments is None else len(fragments)
    probe = report.get("language_probe")
    ocr = probe["ocr"] if probe else "auto"
    available_models = check_ui(no_view, ocr)
    folder = root / "firmware"
    report["stage"] = "local_ocr"
    reader = vision.worker(root, language=ocr) if probe else vision.worker(root)
    with reader as recognize:
        notices = host.PeripheralNotices(machine.stderr_log)
        try:
            report["stage"] = "starting"
            machine.start()
            report["process_created"] = True
            timed = kind == "timed"
            if timed:
                machine.selector57 = 0
            deadline = time.monotonic() + 18
            while machine.state == "starting" and time.monotonic() < deadline:
                time.sleep(0.05)
            q = machine.qmp
            s.need(
                machine.proc
                and machine.proc.poll() is None
                and machine.state == "running"
                and q
                and len(q.cmd("query-cpus-fast")) == 4
                and q.cmd("query-block") == []
                and board.get(q, profile.NACK)
                is (not report.get("stock_orientation", False))
                and board.get(q, board.NONSTOP) is False
                and (not timed or board.get(q, profile.TIMING) is True)
                and (not pr.tx_first or board.get(q, profile.TX_FIRST) is True)
                and len(host.registered_loaders(q, folder, pr.banks)) == required,
                "控制器、四核或加载清单未确认。",
            )
            if fragments is not None:
                check_optional_models(q, pr)
                report["board_options_checked"] = True
            if start is not None:
                start.release(machine, report)
            with screen.display(machine, not no_view):
                io = navigation.Live(machine, ocr, recognize)
                nav = navigation.Walk(io, report)
                if report.get("menu_check"):
                    nav.row_trip()
                elif probe and probe.get("scan_cycle"):
                    io.available_models = available_models
                    nav.survey_languages()
                else:
                    if start is not None:
                        nav.row_trip()
                        nav.version_from_setup()
                    else:
                        nav.version()
                    if probe:
                        nav.observe_languages()
            if start is not None:
                start.confirm(machine, report)
        finally:
            try:
                report["device_observation"] = host.session_summary(
                    machine, folder, pr.banks
                )
                if machine.qmp and machine.proc and machine.proc.poll() is None:
                    try:
                        report["panel"] = navigation.counters(machine.qmp)
                        report["initial_wait"] = navigation.initial_wait(machine.qmp)
                    except (
                        OSError,
                        RuntimeError,
                        EOFError,
                        ValueError,
                        KeyError,
                        TypeError,
                    ):
                        report.setdefault("panel", None)
            finally:
                host.stop(machine)
            report["closed"] = True
            report["peripheral_log"] = notices.result()
    early = report.get("menu_check") is True
    s.need(
        (
            report["stage"] == "setup_round_trip"
            if early
            else report.get("native_menu_confirmed")
        )
        and report["device_observation"]["status"] == "observed"
        and report["peripheral_log"]["unknown_lines"] == 0,
        "菜单会话证据不完整。",
    )
    if early or start is not None or (probe and probe.get("scan_cycle")):
        report["responsive_menu_confirmed"] = True


def camera(a, report, *, local=None):
    if a.menu_check:
        report.update(menu_check=True, responsive_menu_confirmed=False)
    kind = "bridge" if a.bridge else "timed"
    pr = replace(profile.read(), local=local, tx_first=a.tx_first)
    default = inputs.DEFAULT if a.prepared else stage.DEFAULT
    folder = a.folder.expanduser().absolute() if a.folder else default
    explicit = a.main.expanduser().absolute() if a.main else None
    adapter = compat if a.prepared else archive if a.default09 else None
    if adapter:
        with s.dependencies() as (_, prepare, specs):
            state, main, chosen = adapter.inspect(
                pr, prepare, specs, folder, explicit, kind
            )
    else:
        state, main, chosen = stage.inspect(pr, folder, explicit, kind=kind)
    report.update(state, stage="preflight")
    if a.stock_orientation:
        report["stock_orientation"] = True
    if pr.tx_first:
        report["tx_first"] = True
    if local:
        report["local_build"] = True
    if not state["can_stage"]:
        return 2
    if a.check:
        return 0
    with s.dependencies() as (root, prepare, specs):
        report["stage"] = "staging"
        if adapter:
            adapter.stage_copy(pr, prepare, specs, root, folder, main, chosen)
        else:
            stage.prepare(pr, root, folder, main, chosen)
        with host.isolated(root):
            module = s.load(root / "zrui/server.py", "zr_d25_ui")
            machine = host.machine(module, root / "work")
            stage.bind(
                machine, pr, root, chosen, kind, enable_nack=not a.stock_orientation
            )
            report["stage"] = "command_validated"
            if not a.stage_only:
                observe(machine, root, pr, kind, report, a.no_view)
    return 0


def describe(report):
    print("Nikon ZR C 2.00　八项菜单实验")
    if "banks" in report:
        print(
            "配置    "
            + ("旧时序试验" if report["board"] == "timed" else "新版时序对照")
            + ("，电池后先等待发送" if report.get("tx_first") else "")
            + "，均不加载 0x0C"
        )
        print("模拟器  " + ("构建匹配" if report["binary_verified"] else "构建未核实"))
        if report["download"] == "official_update":
            print("下载件  原厂更新包已匹配，仅核对文件身份")
        print(
            "MAIN    "
            + {
                "missing": "缺少独立主程序",
                "verified_main": "主程序匹配",
                "official_update": "所选文件是原厂更新包",
                "legacy_c111_main": "所选文件是 C 1.11 旧版主程序，不能用于 C 2.00",
            }.get(report["main"], "文件未通过核对")
        )
        print(
            "清单    "
            + {
                "prepared": "已选择 zr-gui 文件格式，历史内容未确认",
                "complete": "已列出八项",
                "missing": "未找到 c200-roms-manifest.json",
                "incomplete": "缺项",
            }.get(report["manifest"], "目录或清单无效")
        )
        missing = [
            k
            for k, v in report["banks"].items()
            if v not in ("matched", "present", "from_main", "public", "need_main")
        ]
        if missing:
            print(
                ("机身项  " if report["manifest"] == "prepared" else "待核对  ")
                + " ".join(missing)
            )
        if report["banks"]["09"] == "not_default_lcd":
            print("0x09    与默认内屏条件不同，保留原文件")
        if report.get("main_from_record_basename"):
            print(
                "来源    按标准清单中的文件名找到了同目录的独立 MAIN，已核对完整指纹。"
            )
        if report.get("default09"):
            print(
                "0x09    "
                + {
                    "from_main": "已核对默认内屏和旧笔记摘要",
                    "already_supplied": "发现现有 09，已停止。请去掉 --default09 核对原档。",
                }.get(report["banks"]["09"], "待核对独立 MAIN 和清单中的七个机身成品")
            )
    if report.get("schema") == "zr-d25-order/1" and not report.get("error"):
        print("5 次顺序对照通过。三次完整收发，两次相反方向均等在第二个事件后。")
    elif report.get("schema") == "zr-d25-dialog/1" and not report.get("error"):
        print("8 次双向对照通过。两次查询均有应答，加上初始化和按键共接收 30 个事件。")
    elif report.get("processes") and not report.get("error"):
        print(
            f"通过 {report['processes']} 次 QEMU 对照。自写程序接收了 4 帧初始化和 24 个按键事件。"
        )
    if report.get("reference_only") and not report.get("error"):
        print("已核对历史资料、45 项共同板级设置与 3 张公开界面示例。")
    if report.get("initial_wait"):
        direction = (
            "发送" if report["initial_wait"]["invitation"] == "transmit" else "接收"
        )
        print(f"机身控制器  收 2 发 0，持续等待程序{direction}。仅能确认等待方向。")
    if report.get("native_menu_confirmed"):
        print("同一会话已确认菜单响应、C 2.00 版本页两次读数和返回原行。")
    elif report.get("responsive_menu_confirmed"):
        print("同一会话已确认设定菜单高亮移至相邻行并返回。尚未核对版本页。")
    elif report.get("process_created"):
        print("创建了模拟器进程，尚未确认原生菜单。")
    else:
        print("未启动尼康主程序，未进入原生菜单。")
    if report.get("error"):
        print("停止原因  " + report["error"])


def main():
    a = arguments()
    report = {"stage": "setup", "native_menu_confirmed": False}
    try:
        local = None
        if a.local_build or a.order_check or a.tx_first:
            from dev.c200.d25 import qualify

            local = (
                qualify.read()
                if a.local_build
                else qualify.read(qualify.ORDER, order=True)
            )
        if a.order_check:
            from dev.c200.d25 import controls

            report = controls.order_checks(local)
            verify.order_checks(report, local_pins=local[1])
            code = 0
        elif a.dialog:
            from dev.c200.d25 import controls

            report = controls.dialogue(a.repeat_build, local=local)
            verify.dialogue(
                report, a.repeat_build, local_pins=local[1] if local else None
            )
            code = 0
        elif a.lab:
            from dev.c200.d25 import controls

            report = controls.run(a.repeat_build, local=local)
            verify.lab(report, a.repeat_build, local_pins=local[1] if local else None)
            code = 0
        elif a.compare:
            from dev.c200.d25 import comparison

            report = comparison.run()
            verify.comparison(report)
            code = 0
        else:
            code = camera(a, report, local=local)
    except s.Stop as exc:
        report.update(error=str(exc), native_menu_confirmed=False)
        code = 1
    except (
        RuntimeError,
        OSError,
        EOFError,
        ValueError,
        TypeError,
        KeyError,
        subprocess.SubprocessError,
    ):
        report.update(
            error="依赖、输入或运行状态未通过核对。", native_menu_confirmed=False
        )
        code = 1
    if code and report.get("menu_check"):
        report["responsive_menu_confirmed"] = False
    if a.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        describe(report)
    return code


if __name__ == "__main__":
    raise SystemExit(main())
