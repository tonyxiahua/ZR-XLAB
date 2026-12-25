"""Verify archived input evidence without a camera or VM. Networking is opt-in."""

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from dev.c200.d25.verify import encode, exact, read
from dev.c200.main_source import paired, public_ids
from dev.c200.native import source as s

PINS = {
    "channels": "fde0ef43dd00a9e8c1926a52d9eaafdb74cef25d7d22f196c0ab91ca2725bcc6",
    "documents": "a4d71437bea1d89e2343377f9f3ecb65fba441fb01d5880aabe9ca3d38b9f339",
    "retry": "0f261f7d38e7a38dce6fcca4e77257c9277b9a82d48a8a21313b3242cc3eac58",
}
BOARDS = {
    "first-": "6da40d56a0a8e923a772780ec235a1d031c02104aff3c3ede51ec6c7f1b0898a",
    "": "f478f486fe4febfdc5b28f303c72dd78a0048746fef3009a0821fa150aba2b05",
}
PLANS = {
    "only09": (1, 131_072),
    "public": (11, 3_010_593),
    "eight_slots": (8, 5_505_280),
}


def numeric(data, *, blank):
    marker = data["board_sha256"]
    s.need(re.fullmatch("[0-9a-f]{64}", marker), "模拟器指纹不符。")
    trials = []
    for mode, (count, size) in PLANS.items():
        cases = ["unchanged", "program", "second"]
        if count > 1:
            cases.append("last_loader")
        for case in ["blank"] if blank else cases:
            run = case in {"unchanged", "blank"}
            row = {
                "case": case,
                "mode": mode,
                "buttons": 0,
                "closed": True,
                "registration": {
                    "kernel_registered_bytes": s.MAIN_SIZE,
                    "other_files": count,
                    "other_registered_bytes": size,
                    "in_bounds_without_overlap": True,
                },
                "transition": {
                    "paused_verified": True,
                    "initial_lcd_frames": 0,
                    "initial_virtual_ns": 0,
                    "staged_files_rechecked": run,
                    "resume_requested": run,
                    "running_confirmed": run,
                    "same_process_at_end": case == "unchanged",
                },
                "stopped_before_execution": not run,
                "slot_bytes_read": paired.SLOT if run else 0,
            }
            if run:
                row.update(completion_samples=1, full_lcd_timeout=blank, lcd_frames=0)
            trials.append(row)
    exact(
        data,
        {
            "schema": "zr-cold-numeric/1",
            "board_sha256": marker,
            "test_program_sha256": paired.KERNEL[0],
            "camera_files": 0,
            "camera_program_started": False,
            "native_menu_confirmed": False,
            "trials": trials,
        },
    )
    return marker


def check_preflight(retry):
    exact(retry["schema"], "zr-portable-preflight/1")
    exact(retry["update_before"], "official_update")
    exact(retry["update_after"], "official_update")
    here = Path(__file__).resolve().parent
    exact(retry["command_sha256"], s.digest(here / "launch.command"))
    exact(retry["runner_sha256"], s.digest(here.parent / "five/run.py"))
    exact(len(retry["trials"]), 10)
    for name, trial in retry["trials"].items():
        row = trial["report"]
        exact(trial["exit"], 2)
        for key in (
            "can_stage",
            "process_created",
            "responsive_menu_confirmed",
            "native_menu_confirmed",
        ):
            exact(row[key], False)
        if name in ("downloads", "project"):
            status = row["directory_check"]
            exact(
                [
                    status[key]
                    for key in (
                        "verified_main",
                        "legacy_c111_main",
                        "official_update",
                        "incomplete",
                    )
                ],
                [0, 0, 1, False],
            )
        elif name == "update_not_program":
            exact([row["stage"], row["main"]], ["main_identity", "official_update"])
        else:
            exact(
                [
                    row["stage"],
                    row["board_sha256"],
                    row["binary_verified"],
                    row["main"],
                ],
                ["preflight", BOARDS[""], True, "missing"],
            )
    items = retry["trials"]["prepared"]["report"]["banks"]
    exact(
        sorted(k for k, v in items.items() if v == "missing"),
        ["13", "43", "56", "5A", "64"],
    )
    exact(
        retry["trials"]["languages"]["report"]["language_probe"]["status"],
        "not_started",
    )


def verify(root, *, online=False, new_test=None):
    records = {key: read(root, key + ".json") for key in PINS}
    for key, pin in PINS.items():
        exact(s.sha(encode(records[key])), pin)
    check_preflight(records["retry"])
    documents = records["documents"]
    if online:
        exact(public_ids.online(), documents)
    for label, (size, sha) in public_ids.LABELS.items():
        exact(documents["matched_identities"][label], {"bytes": size, "sha256": sha})
    for prefix, board in BOARDS.items():
        for case in ("cold", "blank"):
            data = read(root, prefix + case + ".json")
            exact(numeric(data, blank=case == "blank"), board)
    result = {
        "verified_records": 7,
        "input_documents": len(documents["documents"]),
        "manifest_revisions": len(documents["manifest_history"]),
        "public_documents_refetched": online,
        "numeric_trials_per_build": 11,
        "stopped_before_execution_per_build": 8,
        "blank_timeouts_per_build": 3,
        "builds": len(BOARDS),
        "preflight_checks": 10,
        "camera_processes": 0,
        "native_menu_confirmed": False,
    }
    if new_test is not None:
        marker = numeric(read(new_test.parent, new_test.name), blank=False)
        result.update(
            new_test_consistent=True, same_simulator_as_rebuild=marker == BOARDS[""]
        )
    return result


def main():
    cli = argparse.ArgumentParser(
        allow_abbrev=False, description="复核输入版本和同进程冷启动证据。默认离线。"
    )
    cli.add_argument("folder", type=Path)
    action = cli.add_mutually_exclusive_group()
    action.add_argument(
        "--online", action="store_true", help="重新读取固定公开文档和清单历史。"
    )
    action.add_argument("--new-test", type=Path, help="另行核对新生成的计数自测。")
    args = cli.parse_args()
    try:
        value = verify(args.folder, online=args.online, new_test=args.new_test)
    except (
        s.Stop,
        OSError,
        ValueError,
        TypeError,
        KeyError,
        IndexError,
        subprocess.SubprocessError,
    ):
        raise SystemExit("复核未完成，请检查资料完整性及所选模式所需的连接。") from None
    print(json.dumps(value, sort_keys=True))


if __name__ == "__main__":
    main()
