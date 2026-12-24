"""Check this dated set of records. Never infer that the camera ran from a test."""

import argparse
import json
import sys
from pathlib import Path

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from dev.c200.d25.verify import exact
from dev.c200.main_source import span
from dev.c200.native import inputs
from dev.c200.native import source as s

PINS = {
    "discovery": "fc750668b5b5e603e5d16ebe14e6dda2305f38926d2119d3e763ea03b4e6fc69",
    "history": "a3dcc6696c4d451a49f7d7448fb748ddd0d91754bf9a7d1b9deb254e5b41c183",
    "retry": "eb1404d8244d4c60e58d49c72460bb26484faf3ed5572cca728b2f44c85e226b",
    "span": "49086196812be0781ae744a32aa55eb79c00c0a89323b0e8b03bee338d86c2bf",
}


def check_test(data):
    """Allow a locally rebuilt simulator, never a different guest or observation."""
    marker = data["board_sha256"]
    s.need(
        len(marker) == 64 and all(c in "0123456789abcdef" for c in marker),
        "模拟器标识不符。",
    )
    cases = []
    for count in (0, 10):
        for failed in (False, True):
            cases.append(
                {
                    "kernel_registered_bytes": s.MAIN_SIZE,
                    "other_files": count,
                    "other_registered_bytes": 2_879_521 if count else 0,
                    "in_bounds_without_overlap": True,
                    "same_registration_prelaunch_running_stopped": True,
                    "counter_sha256": span.IMAGE_PINS[failed],
                    "last_byte_changed": failed,
                    "counter_complete": not failed,
                    "pose_counts": [0, 0, 0] if failed else [2, 2, 2],
                    "lcd_frames": 0,
                }
            )
    exact(
        data,
        {
            "schema": "zr-loader-span/1",
            "board_sha256": marker,
            "self_test_header_bytes": span.HEAD,
            "counter_bytes": s.MAIN_SIZE - span.HEAD,
            "camera_inputs": 0,
            "camera_program_started": False,
            "native_menu_confirmed": False,
            "cases": cases,
            "front_end": [
                {
                    "kernel_registered_bytes": s.MAIN_SIZE,
                    "other_files": 10,
                    "other_registered_bytes": 2_879_521,
                    "in_bounds_without_overlap": True,
                    "counter_sha256": span.IMAGE_PINS[failed],
                    "last_byte_changed": failed,
                    "orientation": dict.fromkeys(
                        ("reads", "writes", "samples"), int(not failed)
                    ),
                    "lcd_frames": 0,
                    "closed": True,
                }
                for failed in (False, True)
            ],
        },
    )


def recorded(folder):
    data = {}
    for name, pin in PINS.items():
        raw = s.read(folder / (name + ".json"), limit=24_576)
        s.need(s.sha(raw) == pin, "归档记录与本轮不同。")
        data[name] = json.loads(raw, object_pairs_hook=inputs.unique)
    check_test(data["span"])
    for name in ("ZR-XLAB", "zr-gui"):
        repo = data["discovery"]["repositories"][
            ("tonyxiahua/" if name == "ZR-XLAB" else "kaconAh/") + name
        ]
        entry = data["history"][name]
        exact([entry["tip"], entry["commits"]], [repo["tip"], repo["commits"]])
    attempts = data["retry"]["runs"]
    for case in attempts.values():
        exact(
            [
                case["exit"],
                case["process_created"],
                case["responsive_menu_confirmed"],
                case["native_menu_confirmed"],
            ],
            [2, False, False, False],
        )
        if "board_sha256" in case:
            exact(case["board_sha256"], data["span"]["board_sha256"])
    exact(attempts["languages"]["language_probe"]["status"], "not_started")
    return {
        "verified_records": len(data),
        "input_checks": len(attempts),
        "self_tests": len(data["span"]["cases"]) + len(data["span"]["front_end"]),
        "camera_app_starts": 0,
        "native_menu_confirmed": False,
        "language_inventory_confirmed": False,
    }


def main():
    cli = argparse.ArgumentParser(
        allow_abbrev=False, description="离线复核 MAIN 来源与模拟器装载记录。"
    )
    cli.add_argument("folder", type=Path)
    cli.add_argument(
        "--new-test", type=Path, help="另核对本机重跑 --span-test --json 的结果。"
    )
    args = cli.parse_args()
    try:
        summary = recorded(args.folder)
        if args.new_test is not None:
            check_test(
                json.loads(
                    s.read(args.new_test, limit=8192), object_pairs_hook=inputs.unique
                )
            )
            summary["new_test_consistent"] = True
    except (OSError, KeyError, ValueError, TypeError, RecursionError, s.Stop) as exc:
        raise SystemExit(
            str(exc) if isinstance(exc, s.Stop) else "记录缺失或格式错误。"
        ) from None
    print(json.dumps(summary, sort_keys=True))


if __name__ == "__main__":
    main()
