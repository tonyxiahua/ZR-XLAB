"""Seven independent cold starts, anchored by two successful setup-menu visits."""

from copy import copy

from dev.c200.d25 import navigation
from dev.c200.native import source as s

from . import layout, live


def compare(a, report):
    """Compare markers only unless a complete prepared set is supplied."""
    initial = None
    reference_rows = None

    def same_inputs(value):
        nonlocal initial
        if initial is None:
            initial = value
        s.need(value == initial, "对照期间输入或模拟器发生变化。")

    report.update(
        schema="zr-five-series/1",
        prepared=a.prepared is not None,
        complete=False,
        trials=[],
        process_created=False,
        responsive_menu_confirmed=False,
        native_menu_confirmed=False,
    )
    for i, item in enumerate((None, *layout.FIVE, None)):
        variant = copy(a)
        variant.menu = True
        variant.compare_five = False
        label = f"{item:02X}" if item else "baseline" if not i else "repeat"
        if item:
            if a.prepared:
                variant.simulate = label
            else:
                variant.omit = [label]
        result = {"trial": label}
        report["trials"].append(result)
        try:
            code = live.camera(variant, result, same_inputs=same_inputs)
            if code:
                result["outcome"] = "missing_input"
                return code
            s.need(
                result.get("responsive_menu_confirmed") is True
                and result.get("stage") == "setup_round_trip",
                "未确认相邻行往返。",
            )
            samples = result.get("menu_samples", [])
            rows = [k["row"] for k in samples]
            s.need(
                len(rows) == 3 and rows[0] == rows[2] and abs(rows[0] - rows[1]) == 1,
                "菜单高亮的往返记录不匹配。",
            )
            if i == 0:
                reference_rows = rows
            if item is None:
                s.need(reference_rows == rows, "首尾基线的设定行不同，无法比较。")
            result["same_rows_as_baseline"] = reference_rows == rows
            outcome = "round_trip"
        except navigation.LCDTimeout:
            result["outcome"] = "lcd_timeout"
            if not item:
                raise
            outcome = "lcd_timeout"
        finally:
            report["process_created"] |= result.get("process_created") is True
        s.need(
            initial is not None
            and result.get("process_created") is True
            and result.get("main") == "verified_main"
            and result.get("counter_status") == "completed"
            and result.get("board_options_checked") is True
            and result.get("closed") is True
            and result.get("device_observation", {}).get("status") == "observed"
            and result.get("peripheral_log", {}).get("unknown_lines") == 0,
            "单次观测不完整，已停止对照。",
        )
        result["outcome"] = outcome
    report["groups"] = {
        f"{n:02X}": {
            "outcome": trial["outcome"],
            "observed_unique_bytes": [
                r["cpu_access"][f"{n:02X}_unknown"]["unique"]
                for r in (report["trials"][0], trial, report["trials"][-1])
            ],
        }
        for n, trial in zip(layout.FIVE, report["trials"][1:-1], strict=True)
    }
    report["complete"] = True
    report["responsive_menu_confirmed"] = True
    return 0
