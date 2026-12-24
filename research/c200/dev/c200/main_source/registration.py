"""Compare QEMU's file registration with the staged input plan.

Only fixed, read-only metadata queries are sent. There is no guest memory read,
monitor command from a user, guest path lookup or CPU resume in this module.
"""

import json
import re
from itertools import pairwise

from dev.c200.d25 import controls, profile
from dev.c200.native import host, probe
from dev.c200.native import source as s
from dev.c200.resources import board

ENTRY = re.compile(
    r'addr=(?:0x)?([0-9a-f]+)\s+size=(?:0x)?([0-9a-f]+)\s+mem=ram\s+name="([^"]+)"'
)
WINDOW = re.compile(r"([0-9a-f]+)-([0-9a-f]+) \(prio 0, romd\): z9\.main-image\b")


def reconcile(tree, rows, mapping, folder, kernel, banks):
    """Check the whole mapping, including byte counts, paths and overlap."""
    windows = WINDOW.findall(tree)
    s.need(len(windows) == 1, "板级存储区缺失或不唯一。")
    lo, hi = (int(v, 16) for v in windows[0])
    s.need(lo == mapping.base and hi + 1 - lo == 128 * 1024**2, "板级存储范围不符。")
    plan = [(str(kernel), mapping.entry, s.MAIN_SIZE)]
    plan.extend((str(folder / b.name), b.address, b.length) for b in banks)
    expected = {name: (a, n) for name, a, n in plan}
    s.need(
        len(expected) == len(plan)
        and all(n > 0 and lo <= a and a + n <= hi + 1 for _, a, n in plan)
        and all(a + n <= b for (_, a, n), (_, b, _) in pairwise(plan)),
        "主程序或资源登记范围重复、重叠或越界。",
    )
    lines = rows.splitlines()
    s.need(len(lines) == len(plan), "登记数量不符。")
    for line in lines:
        item = ENTRY.fullmatch(line.strip())
        s.need(
            item is not None
            and expected.pop(item[3], None) == (int(item[1], 16), int(item[2], 16)),
            "主程序或资源的文件、起点、登记长度不符。",
        )
    s.need(not expected, "缺失登记项。")
    return {
        "kernel_registered_bytes": plan[0][2],
        "other_files": len(banks),
        "other_registered_bytes": sum(b.length for b in banks),
        "in_bounds_without_overlap": True,
    }


def inventory(q, mapping, folder, kernel, banks):
    def info(name):
        return q.cmd("human-monitor-command", {"command-line": "info " + name})

    return reconcile(info("mtree -f"), info("roms"), mapping, folder, kernel, banks)


def inspect_paused(q, mapping, folder, kernel, banks, ppm):
    controls.initial(q, "timed", True)
    host.registered_loaders(q, folder, banks)
    result = inventory(q, mapping, folder, kernel, banks)
    frames = json.loads(board.get(q, "engine1548-scanout-state"))["frames"]
    s.need(
        q.cmd("query-status") == probe.PAUSED
        and board.get(q, profile.TX_FIRST) is True
        and board.elapsed(q) == frames == 0
        and not ppm.exists(),
        "暂停登记检查中出现了执行、显示或时序异常。",
    )
    return result


def paused(module, root, pr, mapping, folder, kernel, report):
    """Used after staging a verified, authorized MAIN. Never forward a stored command."""
    work = root / "prelaunch"
    work.mkdir(mode=0o700)
    argv, sock, _, ppm = profile.argv(
        pr, "timed", True, work, kernel, folder, pr.banks, paused=True
    )
    s.need(
        argv.count("-S") == argv.count("-kernel") == 1
        and host.value(argv, "-kernel") == str(kernel)
        and host.value(argv, "-serial") == host.value(argv, "-nic") == "none"
        and "-drive" not in argv
        and s.digest(kernel, length=s.MAIN_SIZE) == s.MAIN,
        "不允许未核对的主程序或非暂停配置。",
    )
    with board.process(work, module, argv, sock, ppm) as q:
        report["process_created"] = True
        result = inspect_paused(q, mapping, folder, kernel, pr.banks, ppm)
    return {**result, "prelaunch": True, "virtual_ns": 0, "lcd_frames": 0}
