"""Offline replay checks. No Git, simulator, camera files or network required."""

import json
import math
import sys
from pathlib import Path

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from dev.c200.d25 import build, profile
from dev.c200.native import inputs
from dev.c200.native import source as s

COMPARISON = "04990d507336500ea149b52850e98b113d95e02fd7b0fb3d8b2bb4f8d99a3a4c"
IDS = ["09", "13", "43", "50", "56", "5A", "62", "64"]
BOARDS = ("timed", "stock", "nack", "bridge")
ORDER_BINARIES = (
    "68d396a28b9235805e0fe2508ebeca3b5adb55902cd4e67fc8f76ce21edb3505",
    "93f5941219450fc0ff93b9eccc8f400099d304e6a7863551a101b45c0e617676",
    "6da40d56a0a8e923a772780ec235a1d031c02104aff3c3ede51ec6c7f1b0898a",
)


def encode(value):
    return json.dumps(
        value, sort_keys=True, separators=(",", ":"), allow_nan=False
    ).encode()


def exact(actual, expected):
    s.need(encode(actual) == encode(expected), "对照记录不匹配。")


def comparison(value):
    s.need(s.sha(encode(value)) == COMPARISON, "历史源码或公开界面识别结果与本次不同。")


def sample(seconds):
    s.need(
        type(seconds) in (float, int) and 0 < seconds < 3600 and math.isfinite(seconds),
        "主机计时不符。",
    )
    return seconds


def tick(ns):
    s.need(type(ns) is int and 0 < ns < 3600 * 10**9, "虚拟时钟记录不符。")
    return ns


def registry(kind):
    return {
        "board": kind,
        "kernel_absent": {
            "loaders": 8,
            "exit": 1,
            "stopped_at": "no_kernel",
            "lcd": False,
        },
        "paused_markers": 8,
        "marker_bytes_each": 15,
        "virtual_ns": 0,
    }


def observations():
    for kind in BOARDS:
        yield kind, False, "pose", None, 0, 2, 2
        for name in ("pointer", "single"):
            yield kind, False, name, None, 0, 0, 1
        if kind == "stock":
            continue
        yield kind, True, "pose", None, 0, 2, 2
        yield kind, True, "pointer", None, 1, 0, 1
        for name, n in (
            ("single", 1),
            ("twice", 2),
            ("six", 1),
            ("long", 1),
            ("ten", 10),
        ):
            yield kind, True, name, None, n, 2, 3
        for name in ("empty", "wrong_bank", "no_select", "neighbor"):
            yield kind, True, name, None, 0, 0, 1
        for flip in range(6):
            yield kind, True, "twice", flip, 2, 1, 2


def sensor(row, case):
    board, enabled, program, flip, nacks, reads, writes = case
    stopped = not (nacks or reads)
    return {
        "board": board,
        "enabled": enabled,
        "program": program,
        "flip": flip,
        "nacks": nacks,
        "reads": reads,
        "samples": reads,
        "writes": writes,
        "status": "debug" if stopped else "running",
        "unknown_lines": int(stopped),
        "virtual_ns": tick(row["virtual_ns"]),
    }


def buttons(row, index, *, hold_count=12):
    timed = index == 6
    cross = index == 5
    wrong = (None, 0, 4, 9, 11, None, None)[index]
    sent = list(profile.TRACE)
    totals = list(range(6, 29, 2))
    acks = rx = 28
    if cross:
        sent, totals, acks, rx = [], [], 2, 3
    elif wrong is not None:
        sent = sent[:wrong] + ["up"]
        acks = 4 + wrong * 2
        rx = acks + 1
        totals = totals[:wrong] + [acks]
    first = sample(row["power_wall_s"])
    gap = None
    holds = []
    if timed:
        gap = sample(row["battery_gap_s"])
        holds = row["held_ns"]
        s.need(
            first >= 20
            and gap >= 0.9
            and type(holds) is list
            and len(holds) == hold_count
            and all(350_000_000 <= tick(v) < 2_000_000_000 for v in holds),
            "电源、电池或按键时序与预期不符。",
        )
        s.need(sum(holds) < row["virtual_ns"], "按住时间超过会话时长。")
    return {
        "board": "timed" if timed else "bridge",
        "cross": cross,
        "power_wall_s": first,
        "battery_gap_s": gap,
        "held_ns": holds,
        "wrong_index": wrong,
        "sent": sent,
        "ack_totals": totals,
        "composed": 0,
        "orientation_counts_are_test_signals": True,
        "samples": acks,
        "display_on": False,
        "sleep_out": False,
        "mcu_tx": 0,
        "mcu_rx": rx,
        "scan_frames": 0,
        "nacks": 0,
        "virtual_ns": tick(row["virtual_ns"]),
        "unknown_lines": 0,
        "continued_lines": 0,
    }


DIALOG_CASES = (
    (None, 0, True),
    ("mode", 1, True),
    ("battery", 1, True),
    ("both", 2, True),
    ("reverse", 2, True),
    ("historic", 2, True),
    ("expect_mode_8", 1, False),
    ("expect_other_battery", 1, False),
)


def answered(row, name, requests, accepted):
    result = buttons(row, 6 if name == "historic" else 0)
    if name is not None:
        result["dialog"] = name
    result["mcu_tx"] = requests
    if accepted:
        result["mcu_rx"] += requests
        result["samples"] += requests
        result["ack_totals"] = [v + requests for v in result["ack_totals"]]
    else:
        result.update(sent=[], ack_totals=[], samples=4, mcu_rx=5)
    return result


def dialogue(data, replay=False, *, local_pins=None):
    rows = data["cases"]
    s.need(type(rows) is list and len(rows) == 8, "双向对照缺项。")
    exact(
        data,
        {
            "schema": "zr-d25-dialog/1",
            "rebuild": replay,
            "binary_sha256": local_pins
            if local_pins
            else build.REBUILT
            if replay
            else build.TESTED,
            "cases": [
                answered(row, *case)
                for row, case in zip(rows, DIALOG_CASES, strict=True)
            ],
            "processes": 8,
            "elapsed_s": sample(data["elapsed_s"]),
            "camera_files_opened": 0,
            "camera_application_started": False,
            "native_menu_confirmed": False,
            "recovered_historical_exchange": False,
        },
    )


ORDER_CASES = (
    (True, "early", None),
    (False, "early", 2),
    (True, "historic", 5),
    (False, "historic", None),
    (True, "early_reverse", None),
)


def order_row(row, first, program, waiting):
    if waiting is None:
        value = answered(row, "historic", 2, True)
    else:
        value = buttons(row, 6, hold_count=0)
        t = tick(row["stalled_ns"])
        s.need(
            250_000_000 <= t < row["virtual_ns"], "方向交叉观察窗口过短或超出会话范围。"
        )
        value.update(
            sent=[],
            ack_totals=[],
            samples=2,
            mcu_rx=2,
            waiting_state=waiting,
            stalled_ns=t,
            queued=2 if first else 1,
        )
    return dict(value, dialog=program, tx_first=first)


def order_checks(data, *, local_pins):
    rows = data["cases"]
    s.need(
        type(rows) is list and len(rows) == 5 and set(local_pins) == {"timed"},
        "通信顺序对照缺项。",
    )
    exact(
        data,
        {
            "schema": "zr-d25-order/1",
            "binary_sha256": local_pins,
            "cases": [
                order_row(row, *case)
                for row, case in zip(rows, ORDER_CASES, strict=True)
            ],
            "processes": 5,
            "elapsed_s": sample(data["elapsed_s"]),
            "camera_files_opened": 0,
            "camera_application_started": False,
            "native_menu_confirmed": False,
            "recovered_historical_exchange": False,
        },
    )


def lab(data, replay=False, *, local_pins=None):
    seen = data["orientation"]
    signals = data["key_transport"]
    s.need(len(seen) == 63 and len(signals) == 7, "缺少机身对照。")
    expected = {
        "schema": "zr-d25-laboratory/2",
        "rebuild": replay,
        "public_checks": [
            {
                "board": kind,
                "public_banks": ["50", "62"],
                "registered": 2,
                "bytes": 2_228_224,
                "virtual_ns": 0,
                "tail_64_matched": True,
                "body_64_loaded": False,
            }
            for kind in ("nack", "timed")
        ],
        "binary_sha256": local_pins
        if local_pins
        else build.REBUILT
        if replay
        else build.TESTED,
        "profile": IDS,
        "loader_checks": [registry(k) for k in BOARDS],
        "orientation": [
            sensor(row, case) for row, case in zip(seen, observations(), strict=True)
        ],
        "key_transport": [buttons(row, i) for i, row in enumerate(signals)],
        "processes": 80,
        "elapsed_s": sample(data["elapsed_s"]),
        "camera_files_opened": 0,
        "camera_application_started": False,
        "native_menu_confirmed": False,
        "camera_features_verified": [],
    }
    exact(data, expected)


def missing(kind):
    return {
        "schema": "zr-d25-preflight/1",
        "board": kind,
        "main": "missing",
        "download": "official_update",
        "manifest": "missing",
        "banks": dict.fromkeys(IDS, "not_listed"),
        "binary_verified": True,
        "can_stage": False,
        "process_created": False,
        "native_menu_confirmed": False,
        "stage": "preflight",
    }


def read(root, name):
    return json.loads(
        s.read(root / name, limit=96 * 1024), object_pairs_hook=inputs.unique
    )


def verify(root):
    comparison(read(root, "comparison.json"))
    for kind in ("timed", "bridge"):
        exact(read(root, kind + "-check.json"), missing(kind))
    prepared = missing("timed")
    prepared.update(
        schema="zr-d25-prepared/1",
        manifest="prepared",
        historical_bank_identity_proven=False,
        banks={
            k: (
                "public"
                if k in ("50", "62")
                else "need_main"
                if k == "09"
                else "missing"
            )
            for k in IDS
        },
    )
    exact(read(root, "prepared-check.json"), prepared)
    lab(read(root, "lab.json"))
    lab(read(root, "rebuild.json"), True)
    fresh = read(root, "qualified.json")
    s.need(
        s.sha(encode(fresh["binary_sha256"]))
        == "c2080d5cf078ba4f93a496f08306f677f21dc3656fa7708ffb42c8f97703f478",
        "第三组从源码重建的模拟器指纹不匹配。",
    )
    lab(fresh, local_pins=fresh["binary_sha256"])
    dialogues = read(root, "dialogs.json")
    s.need(type(dialogues) is list and len(dialogues) == 3, "缺少三组双向对照。")
    dialogue(dialogues[0])
    dialogue(dialogues[1], True)
    dialogue(dialogues[2], local_pins=fresh["binary_sha256"])
    order = read(root, "order.json")
    s.need(
        set(order) == {"groups", "checks"} and len(order["groups"]) == 3,
        "通信顺序复验缺项。",
    )
    for group, pin in zip(order["groups"], ORDER_BINARIES, strict=True):
        order_checks(group, local_pins={"timed": pin})
    exact(
        order["checks"],
        [
            dict(v, tx_first=True, local_build=True)
            for v in (missing("timed"), prepared)
        ],
    )


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("请指定本次九份检查记录所在目录。")
    verify(Path(sys.argv[1]))
    print("九份记录通过，三组各 80 次板级、8 次双向和 5 次顺序对照。未运行尼康主程序。")
