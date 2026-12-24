"""Compare two dated Z8 stock controls using only published validation JSON.

The fixed index covers every change to docs/validation-summary.json through
v0.5.2 plus every version tag. No firmware, patch utility, executable,
camera-specific input, or screenshot is fetched or opened.
"""

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from dev.c200.native import inputs
from dev.c200.native import source as s

INDEX = "846cceebb049a9f154201f30566806120a2b842bd4ddc1c82a08e3cad3911a54"
Z8_MAIN = "2b43a31c9de838f84b12416de4348a7004e65be07f853ec56ec2b10f3a8e3853"
PHASES = ("menu-ready", "menu-down", "menu-up")
STATUS = ("NATIVE_MENU_REACHED_AND_RESPONSIVE", "PASS")
ZR = re.compile(r"(?<![a-z0-9])zr(?![a-z0-9])|eg2210|main-c200\.bin", re.IGNORECASE)
LIMIT = 96 * 1024


def read_index(path):
    data = s.read(path, limit=8192)
    s.need(s.sha(data) == INDEX, "验证资料索引与登记版本不符。")
    return json.loads(data, object_pairs_hook=inputs.unique)


def read_summary(revision, pin, local):
    s.need(re.fullmatch("[a-f0-9]{40}", revision), "修订号格式有误。")
    if local is not None:
        data = s.read(local / (revision + ".json"), limit=LIMIT)
    else:
        url = (
            "https://raw.githubusercontent.com/XinmiaoZhao/NikonFirmwarePatch/"
            + revision
            + "/docs/validation-summary.json"
        )
        data = subprocess.run(
            [
                "/usr/bin/curl",
                "-q",
                "--silent",
                "--fail",
                "--proto",
                "=https",
                "--max-time",
                "18",
                "--retry",
                "1",
                "--max-filesize",
                str(LIMIT),
                url,
            ],
            stdin=subprocess.DEVNULL,
            capture_output=True,
            check=True,
            timeout=45,
        ).stdout
    s.need(len(data) <= LIMIT and s.sha(data) == pin, "公开验证记录身份不符。")
    return json.loads(data, object_pairs_hook=inputs.unique)


def fingerprint(text):
    s.need(
        type(text) is str and re.fullmatch("[0-9a-f]{64}", text), "证据指纹格式不符。"
    )
    return text


def observations(group, generation):
    result = {}
    for row in group["cases"]:
        label = row["case"]
        s.need(
            label not in result
            and label in {"stock", "combined", "precapture", "prores"}
            and row["status"] == STATUS[generation],
            "原厂对照缺失、重复或未报告菜单响应。",
        )
        if generation == 0:
            screens = row["menu_screens"]
            suffix = ".png"
        else:
            screens = row["screens"]
            suffix = ""
        result[label] = (
            fingerprint(row["main_sha256"]),
            tuple(fingerprint(screens[k + suffix]) for k in PHASES),
            fingerprint(row["package_sha256"]),
        )
    s.need(
        len(result) == 4
        and len({r[0] for r in result.values()}) == 4
        and len({r[2] for r in result.values()}) == 4
        and {r[2] for r in result.values()}.isdisjoint(r[0] for r in result.values())
        and result["stock"][0] == Z8_MAIN,
        "更新件与主程序配对身份或组合数不符。",
    )
    return result


def compare(groups):
    s.need(len(groups) == 2, "本次核对需两批独立记录。")
    controls = []
    for i, group in enumerate(groups):
        s.need(group, "缺少整组菜单验证记录。")
        first = observations(group[0], i)
        s.need(
            all(
                observations(b, i) == first
                and b["tools_commit"] == group[0]["tools_commit"]
                and b["board_binary_sha256"] == group[0]["board_binary_sha256"]
                and b["board_commit"] == group[0]["board_commit"]
                for b in group[1:]
            ),
            "同一批次出现不同记录。",
        )
        controls.append(first)
    sets = [{v[0] for v in r.values()} for r in controls]
    pairs = [{(v[2], v[0]) for v in r.values()} for r in controls]
    stock = controls[0]["stock"]
    images = [v[1] for r in controls for v in r.values()]
    return {
        "summary_copies": [len(g) for g in groups],
        "distinct_batches": len(controls),
        "case_rows_after_deduplication": len(images),
        "distinct_main_identities": len(sets[0] | sets[1]),
        "distinct_package_identities": len({p for p, _ in pairs[0] | pairs[1]}),
        "distinct_package_main_pairs": len(pairs[0] | pairs[1]),
        "only_stock_pair_shared": pairs[0] & pairs[1] == {(stock[2], stock[0])},
        "only_stock_main_shared": sets[0] & sets[1] == {Z8_MAIN},
        "same_reported_tools_revision": groups[0][0]["tools_commit"]
        == groups[1][0]["tools_commit"],
        "different_reported_board_builds": groups[0][0]["board_binary_sha256"]
        != groups[1][0]["board_binary_sha256"],
        "distinct_image_identities_per_phase": {
            stage: len({row[i] for row in images}) for i, stage in enumerate(PHASES)
        },
        "three_distinct_images_per_case": all(len(set(row)) == 3 for row in images),
    }


def analyze(index, local):
    batches = ([], [])
    zr_reference_hits = 0
    for rev, item in index["summaries"].items():
        doc = read_summary(rev, item["sha256"], local)
        text = json.dumps(doc).lower()
        zr_reference_hits += int(
            bool(ZR.search(text)) or s.MAIN in text or s.UPDATE in text
        )
        if not item["changed"]:
            continue
        if "boot_investigation_20261019" in doc:
            batches[0].append(doc["boot_investigation_20261019"])
        if "boot" in doc.get("qemu", {}):
            batches[1].append(doc["qemu"]["boot"])
    return {
        "schema": "zr-z8-menu-observations/1",
        "tags_checked": len(index["tags"]),
        "summary_changes": sum(r["changed"] for r in index["summaries"].values()),
        "distinct_summary_files": len(
            {v["sha256"] for v in index["summaries"].values()}
        ),
        "target_reference_hits": zr_reference_hits,
        "observations": compare(batches),
        "source": "published_reports_only",
        "screens_inspected": False,
        "camera_guest_started": False,
        "native_zr_menu_confirmed": False,
    }


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description="只读核对公开的 Z8 菜单验证报告。")
    cli.add_argument("index", type=Path)
    origin = cli.add_mutually_exclusive_group(required=True)
    origin.add_argument(
        "--online", action="store_true", help="联网读取固定版本的验证报告 JSON。"
    )
    origin.add_argument(
        "--local", type=Path, help="已有公开 JSON 目录，文件名为提交号加 .json。"
    )
    args = cli.parse_args()
    result = analyze(read_index(args.index), args.local)
    print(json.dumps(result, indent=2, sort_keys=True))
