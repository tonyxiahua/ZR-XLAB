"""Check the historical and negative controls without Git, QEMU or network."""

import argparse
import re
import subprocess
import sys
from datetime import datetime
from pathlib import Path

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from dev.c200.d25.verify import encode, exact, read
from dev.c200.main_source import author as a
from dev.c200.main_source import author_accounts as accounts
from dev.c200.main_source import author_stock as stock
from dev.c200.main_source import verify_cold as cold
from dev.c200.native import source as s

PINS = {
    "accounts": "be4ed4524e5d7666c915e4cd8708acef967fac305b0c21aa2661532e0e239195",
    "timeline": "d60609feff8e4dbaf504e4e07ac5ebfadfc12b5a6cb1442b8f5b609a21c3565f",
    "host": "ea3cec2490f2d956084a2d04d249db15191e31a590deab6ba8e50d1352e38ef6",
    "folder": "4a13007c66338da10cb0d4d4ebd1a3d22b9a9f4481fdbea634713329bb11b6d1",
    "screens": "51dc70477821b2d9734ec860b6c052b8f44e484de45664c0adb2e7c6098e995e",
    "trace": "e6ad898c0a81635967fab601010566ddd55a06a238c8c2e3aaf4b8435b6ad56c",
    "trace-cold": "ded01135343cec8aa5b751d987d3d747dd4cf88e6add46795ae240ea39cb2edf",
    "retry": cold.PINS["retry"],
    "pristine-repeat": "88e0ef66aecb2e09093ebf2060685971d6846c0f12a8f290941b9af9dd337209",
    "pristine": "56a9fe26fee08cf677bfe9e52005139c17c1c75316b739f7c7607a281e8ce99d",
}


def compare(meta, history):
    # A missing account link is unknown. Only compare public GitHub associations.
    exact(meta["matching_gui_commit_authors"], [s.COMMIT, a.FIRST])
    exact(meta["xlab_snapshots"][-1]["revision"], history["xlab"]["commit"])
    for row in meta["xlab_snapshots"]:
        exact(row["github_author_is_gui_account"], None)
    forks = meta["fork_events"]
    exact(forks[accounts.ORIGIN], forks[accounts.GUI])
    exact(forks[accounts.GUI][0]["created_at"], meta["public_fork"]["created_at"])
    exact(
        meta["gui_public_counts"]["pinned_commits"], history["gui"]["reachable_commits"]
    )
    for claim, local in zip(
        meta["commits"][1:], history["gui"]["snapshots"], strict=True
    ):
        exact(claim["github_author_is_gui_account"], True)
        exact(claim["revision"], local["revision"])
        exact(claim["parents"], [local["parent"]])
        exact(claim["tree"], local["tree"])
        exact(
            datetime.fromisoformat(claim["committed_utc"]).isoformat(),
            local["committed_utc"],
        )
        exact(local["requires_main_and_camera_input"], True)
        exact(local["preparer_outputs"]["copied_main"], False)
    exact(history["shared_private_input_proven"], False)
    exact(history["original_image_creation_reproduced"], False)


def control(record, *, card_pair=False):
    exact(
        sorted(record),
        sorted(
            (
                "schema",
                "source",
                "board_sha256",
                "paused_start_requested",
                "camera_files_supplied",
                "native_menu_confirmed",
                "trials",
            )
        ),
    )
    s.need(re.fullmatch("[0-9a-f]{64}", record["board_sha256"]), "构建摘要不匹配。")
    exact(record["schema"], "zr-gui-cf-file/1" if card_pair else "zr-gui-to-qemu/1")
    exact(record["source"], a.FIRST)
    exact(record["paused_start_requested"], True)
    exact(record["camera_files_supplied"], False)
    exact(record["native_menu_confirmed"], False)
    trials = record["trials"]
    exact(
        [x["case"] for x in trials],
        ["cf_alias", "cf_xlab"]
        if card_pair
        else ["stock", "empty_slot", "with_pattern", "xlab_name"],
    )
    exact(
        [x["diagnostic"] for x in trials],
        ["missing_main", "missing_main"]
        if card_pair
        else ["pcie", "statistics", "missing_main", "missing_main"],
    )
    for i, row in enumerate(trials):
        row = dict(row)
        if card_pair:
            exact(row.pop("empty_cf_bytes_unchanged"), 134217728)
        exact(
            sorted(row),
            sorted(
                (
                    "case",
                    "diagnostic",
                    "http",
                    "final_state",
                    "final_pid",
                    "frames",
                    "first_observed_no_pid_ms",
                    "observed_stopped_ms",
                    "starting_without_pid_observed",
                    "server_exit",
                    "server_sha256",
                    "standard_record",
                    "test_pattern",
                    "xlab_name_selected",
                )
            ),
        )
        absent, stop = row["first_observed_no_pid_ms"], row["observed_stopped_ms"]
        s.need(
            type(absent) is type(stop) is int and 0 <= absent <= stop <= 30000,
            "观察时间无效。",
        )
        exact(row["starting_without_pid_observed"], absent < stop)
        exact(
            row["server_sha256"],
            s.FIXED_SERVER if i and not card_pair else s.FILES["zrui/server.py"],
        )
        exact(
            [row["standard_record"], row["test_pattern"], row["xlab_name_selected"]],
            [True, True, i == 1] if card_pair else [True, i >= 2, i == 3],
        )
        exact(
            [
                row[k]
                for k in ("http", "frames", "final_pid", "final_state", "server_exit")
            ],
            [200, 0, None, "stopped", 0],
        )


def original(row):
    fields = row["build"]
    control(row["trace"])
    control(row["virtual_cf"], card_pair=True)
    exact(row["virtual_cf"]["board_sha256"], row["trace"]["board_sha256"])
    checks = row["installation"]
    extra = checks["original_resource_diagnostic"] is True
    exact(
        checks,
        {
            "original_verification_exit": 0,
            "original_strict_exit": int(extra),
            "original_resource_diagnostic": extra,
            "installed_strict_exit": 0,
            "installed_bytes_identical": True,
        },
    )
    exact(
        fields,
        {
            "revisions": list(a.VERSIONS),
            "source_files": 97,
            "sources_unchanged": True,
            "source_inventory_sha256": stock.PIN,
            "qemu_archive_sha256": stock.build.TAR_SHA,
            "compiled_board_sha256": stock.build.GUI_SOURCE,
            "compiled_inventory_sha256": stock.COMPILED,
            "binary_sha256": row["trace"]["board_sha256"],
        },
    )
    exact(
        row,
        {
            "schema": "zr-gui-pristine/1",
            "native_menu_confirmed": False,
            "build": fields,
            "installation": checks,
            "virtual_cf": row["virtual_cf"],
            "trace": row["trace"],
        },
    )


def verify(root):
    rows = {}
    for name, expected in PINS.items():
        # The complete new ten-check output matched the existing report byte
        # for byte after canonical JSON encoding. Publish that data only once.
        where = (
            root.parent / "evidence-portable"
            if name == "retry" and root.name == "evidence-author"
            else root
        )
        row = read(where, name + ".json")
        exact(s.sha(encode(row)), expected)
        if name == "retry":
            cold.check_preflight(row)
        else:
            exact(row["native_menu_confirmed"], False)
        rows[name] = row
    compare(rows["accounts"], rows["timeline"])
    original(rows["pristine"])
    original(rows["pristine-repeat"])
    exact(rows["pristine"]["build"], rows["pristine-repeat"]["build"])
    for case, key in (("trace", "first-"), ("trace-cold", "")):
        exact(rows[case]["board_sha256"], cold.BOARDS[key])
        control(rows[case])
    return len(rows)


def main():
    cli = argparse.ArgumentParser(allow_abbrev=False, description=__doc__)
    cli.add_argument("directory", type=Path)
    cli.add_argument(
        "--trace",
        type=Path,
        help="另行复核新生成的无程序记录，允许时间及构建指纹不同。",
    )
    args = cli.parse_args()
    try:
        count = verify(args.directory)
        if args.trace:
            row = read(args.trace.parent, args.trace.name)
            if row["schema"] == "zr-gui-pristine/1":
                original(row)
            else:
                control(row)
    except (
        s.Stop,
        OSError,
        KeyError,
        IndexError,
        TypeError,
        ValueError,
        subprocess.SubprocessError,
    ):
        raise SystemExit("未通过，请检查历史记录或负例观察。") from None
    print(f"通过 {count} 份记录。两种文件名均停在 MAIN 缺失，未运行尼康应用。")


if __name__ == "__main__":
    main()
