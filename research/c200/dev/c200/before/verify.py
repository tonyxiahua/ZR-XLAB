"""Offline verification of the recorded nine results, without camera inputs."""

import argparse
import json
import sys
from pathlib import Path

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from dev.c200.before import board
from dev.c200.d25 import verify as d
from dev.c200.five import verify as five
from dev.c200.native import inputs
from dev.c200.native import source as s

PINS = {
    "timeline": "0d24488cf1b7be7f373b11ad51bcd06657eaa39fc235824adc58aecd8d3cd922",
    "official": "cde53884c7059efae34f669d6d99d7e22e5984283393b422a3a4d296a9e597e7",
    "public": "5ecbf651cd94f098fc9d97768de7451c12aaa692e56bafb20e9312778a688e1d",
}
TRIALS = {
    "early-menu": "only09",
    "public-menu": "preflight",
    "updater": "updater-as-main",
}


def verify(root):
    records = {}
    for name, pin in PINS.items():
        data = s.read(root / (name + ".json"), limit=16 * 1024)
        s.need(s.sha(data) == pin, "公开材料核对记录与本轮不同。")
        records[name] = json.loads(data, object_pairs_hook=inputs.unique)
    public = records["public"]
    doc = records["timeline"]
    notes = doc["notes"]
    d.exact(public["notes_tree_sha256"], notes["tree_sha256"])
    d.exact(public["public_file_sizes"], doc["public_file_sizes"]["ZR-XLAB"])
    d.exact(public["public_early_notes"], sum(notes["notes_by_date"].values()))
    d.exact(public["readme_parent"], notes["archive_commits"][0].split()[0])
    summary = board.verify(d.read(root, "board.json"), archived=True)
    for filename, case in TRIALS.items():
        d.exact(d.read(root, filename + ".json"), five.expected_stop(case))
    for name in ("downloads", "workspace"):
        d.exact(
            d.read(root, name + ".json"),
            {
                "schema": "zr-main-folder/1",
                "stage": "directory_check",
                "can_stage": False,
                "native_menu_confirmed": False,
                "responsive_menu_confirmed": False,
                "process_created": False,
                "directory_check": {
                    "verified_main": 0,
                    "official_update": 1,
                    "same_size_other": 0,
                    "unavailable_candidates": 0,
                    "unavailable_folders": 0,
                    "errors": 0,
                    "incomplete": False,
                },
            },
        )
    return {
        "verified_files": 9,
        "public_source_files": records["official"]["regular_files"],
        "research_reports": len(doc["research"]["updater_mentions"]),
        "notes_by_date": notes["notes_by_date"],
        "reported_qualification_checks": [
            len(doc["qualification"][k]) for k in ("emu_01", "emu_02")
        ],
        "diagnostics": summary,
        "menu_processes": 0,
        "native_menu_confirmed": False,
        "verified_local_main": 0,
    }


if __name__ == "__main__":
    p = argparse.ArgumentParser(description="复核九份匿名记录。只读，不启动模拟器。")
    p.add_argument("folder", type=Path)
    args = p.parse_args()
    try:
        print(json.dumps(verify(args.folder), indent=2, sort_keys=True))
    except (s.Stop, OSError, ValueError, KeyError, TypeError, IndexError):
        raise SystemExit("复核未通过，九份记录不齐全或内容有变化。") from None
