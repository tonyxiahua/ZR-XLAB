"""Exercise the paused-to-live transition using only our two numeric patterns."""

import json
import sys
import time
from pathlib import Path

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from dev.c200.d25 import navigation, profile, qualify
from dev.c200.d25 import run as menu
from dev.c200.five import frontend, lab, layout, live, watch
from dev.c200.main_source import cold, paired, span
from dev.c200.native import host, inputs, probe
from dev.c200.native import source as s
from dev.c200.resources import board

PLANS = ("only09", "public", "eight_slots")
CHANGES = ("unchanged", "program", "second", "last_loader")


class Changed(s.Stop):
    """A staged numeric fixture changed at one of the two observation points."""


def numbers(length):
    return (bytes(range(256)) * ((length + 255) // 256))[:length]


def flip(path):
    # This is confined to one of the freshly generated test files.
    path.chmod(0o600)
    try:
        with path.open("r+b") as f:
            f.seek(-1, 2)
            byte = f.read(1)
            f.seek(-1, 2)
            f.write(bytes([byte[0] ^ 1]))
    finally:
        path.chmod(0o400)


def trial(local, code, header, mode, change, *, late=False):
    s.need(
        mode in PLANS
        and change in (*CHANGES, "blank")
        and not (late and change == "blank")
        and not (mode == "only09" and change == "last_loader"),
        "自测计划不符。",
    )
    with s.dependencies() as (root, prepare, specs), host.isolated(root):
        mapping = layout.read(specs, prepare=prepare)
        only = mode == "only09"
        plan = live.plan(
            mapping, 0 if only else 31, prepared=mode == "eight_slots", only09=only
        )
        s.need(
            plan[0].number == 9
            and plan[0].length == paired.SLOT
            and all(r.number in profile.UI for r in plan),
            "自测槽位不符。",
        )
        machine = host.machine(
            s.load(root / "zrui/server.py", "zr_cold_control"), root / "work"
        )
        fw = root / "firmware"
        fw.mkdir(mode=0o700)
        kernel = fw / "counter-test.img"
        pin = span.pattern(kernel, code, False)
        s.need(pin == paired.KERNEL[0] and pin != s.MAIN, "自测主程序不符。")
        files = {kernel: (s.MAIN_SIZE, pin)}
        for i, slot in enumerate(plan):
            data = (
                paired.pattern("unchanged")
                if i == 0
                else slot.data
                if isinstance(slot, layout.Piece)
                else numbers(slot.length)
            )
            path = fw / slot.name
            inputs.private_file(path, data)
            files[path] = (slot.length, s.sha(data))
        pr = lab.prepared_profile(mapping, plan, local, "off")
        plugin = watch.compile_counter(root, mapping, header)
        receipt = {
            "mode": mode,
            "case": change,
            "native_menu_confirmed": False,
            "responsive_menu_confirmed": False,
            "menu_check": True,
            "configuration": mode,
        }
        target = {
            "program": kernel,
            "second": fw / plan[0].name,
            "last_loader": fw / plan[-1].name,
        }.get(change)

        def check():
            for path, (length, digest) in files.items():
                if s.digest(path, length=length) != digest:
                    if path == target:
                        raise Changed("登记后的自测文件发生变化。")
                    raise s.Stop("计数测试输入变化。")

        def build(work):
            check()
            return live.command(pr, work, kernel, fw, plugin, hold=True)

        def recheck():
            running = machine.qmp.cmd("query-status") == board.READY
            if target is not None and running == late:
                flip(target)
            try:
                check()
            except Changed:
                if late:
                    s.need(
                        running
                        and board.elapsed(machine.qmp) >= 110_000_000
                        and machine.composed_frames == 0,
                        "结束复核必须在计数程序完成后进行。",
                    )
                    receipt["rejected_at_end"] = True
                    raise
                s.need(
                    machine.qmp.cmd("query-status") == probe.PAUSED
                    and board.elapsed(machine.qmp) == machine.composed_frames == 0,
                    "自测文件变化后客体仍在执行。",
                )
                receipt["stopped_before_execution"] = True
                raise

        live.bind(machine, fw, build)
        gate = cold.Start(mapping, fw, kernel, plan, recheck)
        if change == "blank":
            wall = time.monotonic()
            try:
                menu.observe(
                    machine,
                    root,
                    pr,
                    "timed",
                    receipt,
                    True,
                    fragments=plan,
                    start=gate,
                )
            except navigation.LCDTimeout:
                s.need(
                    time.monotonic() - wall >= 130
                    and receipt.get("stage") == "waiting_for_lcd"
                    and not receipt.get("live_lcd")
                    and not receipt.get("version_c200_read_twice"),
                    "空屏等待或版本判定异常。",
                )
                receipt["timeout_reached"] = True
            else:
                raise s.Stop("自测空屏被记为菜单。")
        else:
            try:
                frontend.check_machine(machine, fw, pr, receipt, start=gate)
            except Changed:
                s.need(target is not None, "意外的自测输入变化。")
        parked = target is not None and not late
        transition = receipt["cold_start"]
        s.need(
            receipt["process_created"]
            and receipt["closed"]
            and not receipt.get("key_trace")
            and not receipt["native_menu_confirmed"]
            and not receipt["responsive_menu_confirmed"]
            and transition["paused_verified"]
            and transition["running_confirmed"] is not parked
            and transition["resume_requested"] is not parked
            and transition["staged_files_rechecked"] is not parked
            and transition["same_process_at_end"] is (change == "unchanged")
            and receipt.get("stopped_before_execution", False) is parked
            and receipt.get("rejected_at_end", False) is (target is not None and late)
            and receipt["final_inputs_rechecked"] is (change == "unchanged"),
            "计数自测启动记录不完整。",
        )
        result = {
            "mode": mode,
            "case": change,
            "closed": True,
            "registration": receipt["registration"],
            "transition": transition,
            "stopped_before_execution": parked,
            "buttons": 0,
        }
        access = watch.record(root, mapping.regions)
        if late:
            slot = access["09_main"]
            s.need(
                slot
                == {
                    "loads": paired.SLOT // 8,
                    "bytes": paired.SLOT,
                    "unique": paired.SLOT,
                    "stores": 0,
                },
                "计数程序未完成整段读取。",
            )
            return {
                **result,
                "slot_bytes_read": slot["unique"],
                "final_inputs_rechecked": receipt["final_inputs_rechecked"],
                "rejected_at_end": receipt.get("rejected_at_end", False),
            }
        if parked:
            s.need(
                all(not any(row.values()) for row in access.values()),
                "拒绝执行的计数程序仍读取了测试槽。",
            )
            return {**result, "slot_bytes_read": 0}
        check()
        device = receipt["device_observation"]
        s.need(
            receipt["board_options_checked"]
            and receipt["panel"]["scan_frames"] == 0
            and not receipt["peripheral_log"]["unknown_lines"]
            and device["status"] == "observed"
            and device["loaders_confirmed"] == sorted(b.name for b in plan),
            "前端自测记录不符。",
        )
        count = paired.observations("unchanged", access, device["orientation"])
        return {
            **result,
            "slot_bytes_read": count["unique"],
            "lcd_frames": 0,
            "completion_samples": device["orientation"]["samples"],
            "full_lcd_timeout": receipt.get("timeout_reached", False),
        }


def run(*, blank=False, late=False):
    s.need(not (blank and late), "两种自测必须分别运行。")
    local = qualify.read(qualify.ORDER, order=True)
    with s.dependencies() as (root, prepare, specs), host.isolated(root):
        mapping = layout.read(specs, prepare=prepare)
        code = span.header(
            root, slot_offset=mapping.pr.banks[0].address - mapping.entry
        )
    header = watch.header()
    trials = [
        trial(local, code, header, mode, change, late=late)
        for mode in PLANS
        for change in (("blank",) if blank else CHANGES)
        if not (mode == "only09" and change == "last_loader")
    ]
    return {
        "schema": "zr-final-numeric/1" if late else "zr-cold-numeric/1",
        "board_sha256": local[1]["timed"],
        "test_program_sha256": paired.KERNEL[0],
        "camera_files": 0,
        "camera_program_started": False,
        "native_menu_confirmed": False,
        "trials": trials,
    }


if __name__ == "__main__":
    if sys.argv[1:] not in ([], ["--blank"], ["--late"]):
        raise SystemExit("冷启动自测不接收外部文件。")
    print(
        json.dumps(
            run(blank="--blank" in sys.argv, late="--late" in sys.argv),
            indent=2,
            sort_keys=True,
        )
    )
