"""Check archived input observations without Git, firmware or an emulator."""

import argparse
import json
import sys
from pathlib import Path

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from dev.c200.d25 import build
from dev.c200.d25.verify import exact, read
from dev.c200.main_source import menu_reports, paired
from dev.c200.native import source as s


def pair(data):
    rows = []
    for mode in ("only09", "public"):
        for case in paired.CASES:
            size = {"program_last": 0, "slot_first": 8}.get(case, paired.SLOT)
            rows.append(
                {
                    "configuration": mode,
                    "case": case,
                    "kernel_registered_bytes": s.MAIN_SIZE,
                    "counter_sha256": paired.KERNEL[case == "program_last"],
                    "slot_pattern_sha256": s.sha(paired.pattern(case)),
                    "other_files": 1 if mode == "only09" else 11,
                    "other_registered_bytes": paired.SLOT
                    + (0 if mode == "only09" else 2_879_521),
                    "in_bounds_without_overlap": True,
                    "paused_registration_also_checked": case == "unchanged",
                    "slot_cpu": {
                        "loads": size // 8,
                        "unique": size,
                        "bytes": size,
                        "stores": 0,
                    },
                    "completion_samples": int(case == "unchanged"),
                    "closed": True,
                    "lcd_frames": 0,
                }
            )
    exact(
        data,
        {
            "schema": "zr-paired-loader/1",
            "board_sha256": menu_reports.fingerprint(data["board_sha256"]),
            "camera_files": 0,
            "camera_program_started": False,
            "native_menu_confirmed": False,
            "real_display_defaults": False,
            "cases": rows,
        },
    )


def retry(data):
    runs = data["runs"]
    exact(
        sorted(runs),
        sorted(
            (
                "check",
                "downloads",
                "project",
                "load_09",
                "load_public",
                "menu_09",
                "menu_public",
                "updater_control",
                "version",
            )
        ),
    )
    exact(data["update_unchanged"], True)
    for name, row in runs.items():
        exact(row["exit"], 2)
        for field in (
            "can_stage",
            "process_created",
            "native_menu_confirmed",
            "responsive_menu_confirmed",
        ):
            exact(row[field], False)
        if name in ("downloads", "project"):
            exact(row["stage"], "directory_check")
            stats = row["directory_check"]
            exact(stats["verified_main"], 0)
            exact(stats["incomplete"], False)
            exact(stats["official_update"], 1)
        elif name == "updater_control":
            exact([row["stage"], row["main"]], ["main_identity", "official_update"])
            s.need("binary_verified" not in row, "更新件不应进入运行检查。")
        else:
            exact(
                [row["stage"], row["main"], row["binary_verified"]],
                ["preflight", "missing", True],
            )
            exact(
                [row["configuration"], row["loaders_planned"]],
                ["only09", 1] if name.endswith("_09") else ["public", 11],
            )


def run_digest(archived, simulator):
    """Only the host binary identity may change between these experiments."""
    row = dict(archived, board_sha256=menu_reports.fingerprint(simulator))
    return s.sha((json.dumps(row, indent=2, sort_keys=True) + "\n").encode())


def builds(record, archived):
    exact(record["schema"], "zr-simulator-repeat/1")
    exact(record["qemu_archive_sha256"], build.TAR_SHA)
    exact(record["board_source_sha256"], build.ORDER_BOARD)
    exact(record["zr_gui"], s.COMMIT)
    rows = record["fixed_generator_order"]
    controls = [record["base_release"], *record["path_and_time_only"]]
    exact([len(controls), len(rows)], [4, 2])
    exact(len({r["simulator_sha256"] for r in controls}), 4)
    exact([r["embedded_temporary_paths"] for r in controls + rows], [97, 0, 0, 0, 0, 0])
    for row in controls + rows:
        exact(row["run_json_sha256"], run_digest(archived, row["simulator_sha256"]))
    exact(rows[0], rows[1])
    exact(record["final_pair_compared_byte_for_byte"], True)
    exact(rows[0]["build_driver_sha256"], s.digest(Path(build.__file__)))
    summary = record["per_build"]
    exact(
        [
            summary["order_controls"],
            summary["paired_paused"],
            summary["paired_guest_runs"],
        ],
        [5, 2, 8],
    )
    exact([summary["firmware_inputs"], summary["native_menu_confirmed"]], [0, False])
    checks = summary["entry_checks"]
    exact(
        sorted(checks), sorted(("check", "load", "only09", "menu09", "menu", "version"))
    )
    for name, check in checks.items():
        exact(
            check,
            {
                "binary_verified": True,
                "configuration": "only09" if name in ("menu09", "only09") else "public",
                "stage": "preflight",
                "main": "missing",
                "process_created": False,
                "native_menu_confirmed": False,
            },
        )
    return rows[0]["simulator_sha256"]


def verify(folder):
    archived = read(folder, "paired.json")
    pair(archived)
    reference = builds(read(folder, "rebuild.json"), archived)
    retry(read(folder, "retry.json"))
    index = menu_reports.read_index(folder / "index.json")
    menus = read(folder, "menus.json")
    exact(menus["tags_checked"], len(index["tags"]))
    exact(menus["target_reference_hits"], 0)
    stats = menus["observations"]
    exact(
        [
            stats["distinct_batches"],
            stats["case_rows_after_deduplication"],
            stats["distinct_package_main_pairs"],
            stats["only_stock_pair_shared"],
        ],
        [2, 8, 7, True],
    )
    controls = read(folder, "controls.json")
    exact([controls["camera_files_used"], controls["emulator_started"]], [0, False])
    exact(
        [
            (x["tool"], x["exit"], x["main_rejected"], x["output_created"])
            for x in controls["cases"]
        ],
        [("zr-gui", 2, True, False), ("z8-qemu", 1, True, False)] * 4,
    )
    clean = read(folder, "clean.json")
    # Preserve the original observation and the precise runner used at 41bd58b.
    # The current CLI is checked separately against the cold-start records.
    exact(
        s.digest(folder / "clean.json", limit=16384),
        "9267d28d55471ca028d5ea60401ffbeec62fb28b125b76c7b6e25928c5e0b97d",
    )
    exact(
        clean["runner_sha256"],
        "bf3536f83cd6612dfb47aa5c80f4adf087d2f7a9a68f824a2e3a0e183bddeb2b",
    )
    exact(
        [r["main"] for _, r in sorted(clean["runs"]["current"].items())],
        ["missing", "other_size", "official_update", "other_fingerprint"],
    )
    scope = read(folder, "scope.json")["repositories"]
    exact(len(scope), 12)
    exact(scope["XinmiaoZhao/NikonFirmwarePatch"]["attachment_count"], 23)
    return {
        "verified_records": 8,
        "reference_simulator_sha256": reference,
        "paired_runs": 8,
        "paused_controls": 2,
        "input_checks": 9,
        "native_menu_confirmed": False,
    }


if __name__ == "__main__":
    cli = argparse.ArgumentParser(
        allow_abbrev=False, description="离线核对双文件自测和真实入口预检记录。"
    )
    cli.add_argument("folder", type=Path)
    cli.add_argument(
        "--new-pair", type=Path, help="另行核对本机运行 paired.py 生成的结果。"
    )
    args = cli.parse_args()
    try:
        summary = verify(args.folder)
        if args.new_pair is not None:
            new = read(args.new_pair.parent, args.new_pair.name)
            pair(new)
            summary["same_simulator_as_rebuild"] = (
                new["board_sha256"] == summary["reference_simulator_sha256"]
            )
            summary["new_pair_consistent"] = True
    except (s.Stop, ValueError, OSError, KeyError, TypeError, RecursionError) as exc:
        raise SystemExit(
            str(exc) if isinstance(exc, s.Stop) else "记录缺失或格式错误。"
        ) from None
    print(json.dumps(summary, sort_keys=True))
