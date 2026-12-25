"""Check the archived observations offline, including same-size negative controls."""

import argparse
import json
import re
import sys
from pathlib import Path

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from dev.c200.d25 import profile
from dev.c200.d25.verify import encode, exact, read
from dev.c200.main_source import paired, upstream_history
from dev.c200.main_source import receipt_history as history
from dev.c200.main_source import receipt_probe as probe
from dev.c200.main_source import verify_cold as cold
from dev.c200.native import source as s

PINS = {
    "history": "1d6220e0dc5df642c992f62c414ad7ad098cbd8bff468e03721085d8334cfee9",
    "channels": "20d1af60a7b4c0e80e618879399bd0ccb699819a73ca32fa237d6916400c9a65",
    "linux": "d295b08c6b9613c990016228d6083bd737c7d6768bd9d24c717ab2783072d8b2",
    "macos": "e8ab1dbbc40c25944c792a9d773721fec2043385ca506cf2958b1cdb1b5a637f",
    "first-final": "773ebcb5f2d60d515f103e04a42fde05f314dc8a648340f0cc96ede18695aaed",
    "final": "fb843a6c27112415e4d3a5ad3e961af88c8b6d7daae1359991950c1359bb3847",
    "retry": cold.PINS["retry"],
}


def dated(row):
    archive = row["archive"]
    exact([x["revision"] for x in archive["snapshots"]], history.REV)
    exact(
        [x["matching_artifact_basenames"] for x in archive["snapshots"]], [[], [], []]
    )
    places = archive["references_by_line"]
    exact(
        places["nov28_validation"],
        {"main_name": [131, 187, 188], "update_name": [187], "main_length": [133]},
    )
    exact(places["nov29_steps"]["main_first8"], [34])
    exact(places["input_registry"]["main_sha256"], [35])
    exact(places["shooting_note"]["main_name"], [9])
    exact(places["version_note"]["version_sha256"], [22])
    per = archive["per_snapshot"]
    exact(per["occurrences"]["main_sha256"], 1)
    exact(per["documents"]["version_sha256"], 5)
    for key in (
        "main_name",
        "alias",
        "main_first8",
        "main_sha256",
        "early_host_first8",
    ):
        exact(per["documents_with_version_first8_and"][key], 0)
    host = row["host"]
    exact(host["final_screen_fields_checked"], ["bytes"])
    exact(host["final_bytes_must_exceed"], 1000)
    display = row["display_notes"]
    for note in display.values():
        exact(
            [note["width"], note["height"], note["ppm_bytes"]], [1280, 800, 3_072_016]
        )
        exact(note["ticks"] - note["frames"], 3)
        exact(
            note["width"] * 200,
            sum(
                note[k]
                for k in ("edge_other_pixels", "bright_edge_pixels", "dark_edge_pixels")
            ),
        )
    page = display["version"]
    ns = page["virtual_ns"] - page["target_virtual_ns"]
    exact([ns, page["after_target_ns"]], [675_290_933] * 2)
    period = host["scan_period_ns"]
    exact(
        page["max_periodic_ticks_after_target_if_pinned_board"],
        (ns + period - 1) // period,
    )
    exact(page["page_hit_frame_count_available"], False)
    for key in (
        "historical_main_and_display_bound_in_one_run",
        "independent_main_source_verified",
        "native_menu_confirmed",
        "raw_display_file_verified",
    ):
        exact(row[key], False)


def build_id(pin):
    s.need(
        isinstance(pin, str)
        and re.fullmatch("[0-9a-f]{64}", pin)
        and pin
        not in (s.MAIN, s.UPDATE, upstream_history.HISTORICAL_QEMU, *paired.KERNEL),
        "构建标识不能代替输入文件或历史模拟器。",
    )


def original(report):
    build_id(report["binary_sha256"])
    exact(
        [
            report[k]
            for k in (
                "schema",
                "host_session_sha256",
                "counter_bytes",
                "model_sha256",
                "inventory_sha256",
                "camera_files",
                "nikon_application_started",
                "native_menu_confirmed",
            )
        ],
        [
            "zr-counter-session/1",
            probe.SESSION,
            s.MAIN_SIZE,
            profile.MACHINE_SHA,
            probe.TABLE,
            0,
            False,
            False,
        ],
    )
    trials = report["trials"]
    exact([r["case"] for r in trials], probe.CASES)
    records = {r["case"]: r for r in trials}
    for key, r in records.items():
        accepted = key not in (
            "empty",
            "program_last",
            "slot_first",
            "slot_last",
            "omit_09",
        )
        layout = list(profile.UI)
        if key == "empty":
            layout = []
        elif key == "only09":
            layout = layout[:1]
        elif key.startswith("omit_"):
            layout.remove(int(key[5:], 16))
        exact(
            [r["requested"], r["registered"], r["manifest_entries"]],
            [profile.UI, layout, len(layout) + int(key == "all_and_0c")],
        )
        exact(r["fixture_sha256"], paired.KERNEL[key == "program_last"])
        slot_case = key if key in paired.CASES else "unchanged"
        exact(
            r["slot09_sha256"],
            s.sha(paired.pattern(slot_case)) if 9 in layout else None,
        )
        exact(r["completion_signal"], [int(accepted)] * 3)
        exact(
            [
                r["frames"],
                r["screen_sha256"],
                r["same_process_unchanged"],
                r["virtual_time_advanced"],
                r["closed"],
            ],
            [0, s.sha(probe.BLANK), True, True, True],
        )
    baseline = records["all"]["registration_sha256"]
    for key in ("all_and_0c", "program_last", "slot_first", "slot_last"):
        exact(records[key]["registration_sha256"], baseline)
        exact(records[key]["other_bytes"], 5_505_280)


def after(report):
    build_id(report["board_sha256"])
    exact(
        [
            report[k]
            for k in (
                "schema",
                "camera_files",
                "camera_program_started",
                "native_menu_confirmed",
                "test_program_sha256",
            )
        ],
        ["zr-final-numeric/1", 0, False, False, paired.KERNEL[0]],
    )
    expected = []
    for mode, (files, size) in cold.PLANS.items():
        for key in ("unchanged", "program", "second", "last_loader"):
            if mode == "only09" and key == "last_loader":
                continue
            accepted = key == "unchanged"
            expected.append(
                {
                    "mode": mode,
                    "case": key,
                    "closed": True,
                    "buttons": 0,
                    "final_inputs_rechecked": accepted,
                    "rejected_at_end": not accepted,
                    "slot_bytes_read": paired.SLOT,
                    "stopped_before_execution": False,
                    "registration": {
                        "kernel_registered_bytes": s.MAIN_SIZE,
                        "other_files": files,
                        "other_registered_bytes": size,
                        "in_bounds_without_overlap": True,
                    },
                    "transition": {
                        "initial_lcd_frames": 0,
                        "initial_virtual_ns": 0,
                        "paused_verified": True,
                        "resume_requested": True,
                        "running_confirmed": True,
                        "same_process_at_end": accepted,
                        "staged_files_rechecked": True,
                    },
                }
            )
    exact(report["trials"], expected)


def compare(rows, report):
    schema = report["schema"]
    key = "binary_sha256"
    if schema == "zr-counter-session/1":
        original(report)
        target = {"darwin": "macos", "linux": "linux"}[report["system"]]
    elif schema == "zr-final-numeric/1":
        after(report)
        key = "board_sha256"
        target = "first-final" if report[key] == rows["first-final"][key] else "final"
    elif schema == "zr-november-identity/1":
        exact(report, rows["history"])
        return {"matched": "history"}
    else:
        raise s.Stop("只接受固定格式的无固件复验数据。")
    baseline = rows[target]
    exact(sorted(report), sorted(baseline))
    exact({**report, key: baseline[key]}, baseline)
    return {"matched": target, "same_build": report[key] == baseline[key]}


def verify(root, extra=None):
    rows = {}
    for key, pin in PINS.items():
        target = (
            root.parent / "evidence-portable"
            if key == "retry" and root.name == "evidence-receipts"
            else root
        )
        data = read(target, key + ".json")
        exact(s.sha(encode(data)), pin)
        rows[key] = data
    dated(rows["history"])
    cold.check_preflight(rows["retry"])
    linux, mac = rows["linux"], rows["macos"]
    for result in (linux, mac):
        original(result)
    exact(
        [linux["system"], mac["system"], linux["binary_sha256"]],
        ["linux", "darwin", probe.LINUX],
    )
    exact(mac, {**linux, "system": "darwin", "binary_sha256": mac["binary_sha256"]})
    for prefix in ("first-", ""):
        record = rows[prefix + "final"]
        after(record)
        exact(record["board_sha256"], cold.BOARDS[prefix])
    exact(rows["first-final"]["trials"], rows["final"]["trials"])
    channels = rows["channels"]["visible"]
    for row in channels.values():
        exact(
            [row[k] for k in ("actions/runs", "actions/artifacts", "releases", "tags")],
            [0] * 4,
        )
    return {
        "verified_records": len(rows),
        "historical_snapshots": len(rows["history"]["archive"]["snapshots"]),
        "counter_runs_each_system": len(mac["trials"]),
        "late_changes_rejected_per_build": sum(
            r["rejected_at_end"] for r in rows["final"]["trials"]
        ),
        "unchanged_controls_per_build": sum(
            r["final_inputs_rechecked"] for r in rows["final"]["trials"]
        ),
        "new_measurement": compare(rows, extra) if extra is not None else None,
        "actual_preflights": len(rows["retry"]["trials"]),
        "verified_main": 0,
        "nikon_application_started": False,
        "native_menu_confirmed": False,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("evidence", type=Path)
    parser.add_argument("--compare", type=Path)
    args = parser.parse_args()
    try:
        extra = read(args.compare.parent, args.compare.name) if args.compare else None
        if args.compare is not None:
            s.need(isinstance(extra, dict), "缺少对照数据。")
        result = verify(args.evidence, extra)
    except (OSError, KeyError, TypeError, ValueError, IndexError, s.Stop) as exc:
        raise SystemExit("复验失败，记录与固定对照不一致。") from exc
    print(json.dumps(result, sort_keys=True, indent=2))
