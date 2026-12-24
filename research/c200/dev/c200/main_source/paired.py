"""Test the two real loader plans with a pair of numeric patterns only.

An early exit in the guest must agree with the independent TCG read counts.
The companion is not a display setting. No application file is accepted.
"""

import json
import sys
from array import array
from pathlib import Path

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from dev.c200.d25 import profile, qualify
from dev.c200.five import frontend, lab, layout, live, watch
from dev.c200.main_source import registration, span
from dev.c200.native import host, inputs
from dev.c200.native import source as s
from dev.c200.resources import board

KERNEL = (
    "bc59d2fa43e98ada66caca597db74e68c64482dd7235edaca6e01132e0e8bdb6",
    "5368fe38cec60a6ba794c59dc4608a3b13b0cf07982e3328439ea4538681387b",
)
SLOT = 131072
SLOT_PIN = "84f78777594e605d3cfded9b4d2e284c16d701b1b9286a586fa7c3a7238633a1"
CASES = ("unchanged", "program_last", "slot_first", "slot_last")


def pattern(case):
    s.need(case in CASES, "未知的双文件对照。")
    data = bytearray(array("Q", range(SLOT // 8, 0, -1)))
    s.need(len(data) == SLOT and s.sha(data) == SLOT_PIN, "第二个计数文件不符。")
    if case in ("slot_first", "slot_last"):
        data[0 if case == "slot_first" else -1] ^= 1
    return bytes(data)


def observations(case, access, pose):
    """Do not confuse reaching the last word with passing the comparison."""
    expected = {
        "unchanged": SLOT,
        "program_last": 0,
        "slot_first": 8,
        "slot_last": SLOT,
    }
    size = expected[case]
    first = access["09_main"]
    s.need(
        first == {"loads": size // 8, "bytes": size, "unique": size, "stores": 0}
        and all(
            values == dict.fromkeys(watch.FIELD_NAMES, 0)
            for label, values in access.items()
            if label != "09_main"
        )
        and pose
        == dict.fromkeys(("reads", "writes", "samples"), int(case == "unchanged")),
        "第二份文件的访问计数或模拟设备完成信号与预期不符。",
    )
    return first


def paused(root, mod, pr, mapping, fw, kernel):
    """The clean pair is first registered in a distinct paused VM, with no plugin."""
    work = root / "paused"
    work.mkdir(mode=0o700)
    args, sock, _, ppm = profile.argv(
        pr, "timed", True, work, kernel, fw, pr.banks, paused=True
    )
    s.need(
        host.value(args, "-kernel") == str(kernel)
        and host.value(args, "-nic") == "none"
        and "-drive" not in args
        and "-S" in args
        and s.digest(kernel, length=s.MAIN_SIZE) == KERNEL[0],
        "暂停对照只允许未改动的两个计数文件。",
    )
    with board.process(work, mod, args, sock, ppm) as q:
        return registration.inspect_paused(q, mapping, fw, kernel, pr.banks, ppm)


def trial(local, code, header, *, only09, case):
    second = pattern(case)
    with s.dependencies() as (root, prepare, specs), host.isolated(root):
        mapping = layout.read(specs, prepare=prepare)
        plan = live.plan(mapping, 0 if only09 else 31, only09=only09)
        slot = plan[0]
        s.need(slot.number == 9 and slot.length == SLOT, "第二个文件长度变化。")
        mod = s.load(root / "zrui/server.py", "zr_paired_frontend")
        machine = host.machine(mod, root / "work")
        fw = root / "firmware"
        fw.mkdir(mode=0o700)
        kernel = fw / "counter-test.img"
        bad = case == "program_last"
        pin = span.pattern(kernel, code, bad)
        s.need(pin == KERNEL[bad] and pin != s.MAIN, "计数测试程序与登记内容不符。")
        inputs.private_file(fw / slot.name, second)
        live.parts(fw, plan[1:])
        pr = lab.prepared_profile(mapping, plan, local, "off")
        plugin = watch.compile_counter(root, mapping, header)

        def check():
            s.need(
                s.digest(kernel, length=s.MAIN_SIZE) == pin
                and s.read(fw / slot.name, length=SLOT) == second
                and all(
                    s.read(fw / b.name, length=b.length) == b.data for b in plan[1:]
                ),
                "自测输入在准备后发生变化。",
            )

        def build(work):
            check()
            return live.command(pr, work, kernel, fw, plugin)

        def verify(q):
            return registration.inventory(q, mapping, fw, kernel, plan)

        initial = None
        if case == "unchanged":
            check()
            initial = paused(root, mod, pr, mapping, fw, kernel)
        record = {}
        live.bind(machine, fw, build)
        frontend.check_machine(machine, fw, pr, record, verify_registration=verify)
        device = record["device_observation"]
        frames = record["panel"]["scan_frames"]
        s.need(
            record["closed"]
            and record["process_created"]
            and record["board_options_checked"]
            and not record["peripheral_log"]["unknown_lines"]
            and frames == 0
            and device["status"] == "observed"
            and device["loaders_confirmed"] == sorted(b.name for b in plan)
            and (initial is None or record["registration"] == initial),
            "前端未能确认登记、空屏或退出。",
        )
        check()
        access = watch.record(root, mapping.regions)
        count = observations(case, access, device["orientation"])
        return {
            **record["registration"],
            "configuration": "only09" if only09 else "public",
            "case": case,
            "paused_registration_also_checked": initial is not None,
            "counter_sha256": pin,
            "slot_pattern_sha256": s.sha(second),
            "slot_cpu": count,
            "completion_samples": device["orientation"]["samples"],
            "closed": record["closed"],
            "lcd_frames": frames,
        }


def run():
    local = qualify.read(qualify.ORDER, order=True)
    with s.dependencies() as (root, prepare, specs), host.isolated(root):
        mapping = layout.read(specs, prepare=prepare)
        slot = mapping.pr.banks[0]
        code = span.header(root, slot_offset=slot.address - mapping.entry)
    header = watch.header()
    return {
        "schema": "zr-paired-loader/1",
        "board_sha256": local[1]["timed"],
        "camera_files": 0,
        "camera_program_started": False,
        "native_menu_confirmed": False,
        "real_display_defaults": False,
        "cases": [
            trial(local, code, header, only09=mode, case=case)
            for mode in (True, False)
            for case in CASES
        ],
    }


if __name__ == "__main__":
    if len(sys.argv) != 1:
        raise SystemExit("双文件自测不接收外部输入。")
    print(json.dumps(run(), indent=2, sort_keys=True))
