"""Reconcile the stored November record, builds and missing-input controls."""

import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from dev.c200.d25.verify import encode, exact, read
from dev.c200.main_source import upstream_ci as ci
from dev.c200.main_source import upstream_history as hist
from dev.c200.main_source import upstream_host as host
from dev.c200.main_source import upstream_peer as peer
from dev.c200.main_source import verify_cold as cold
from dev.c200.native import source as s

PINS = {
    "history": "5cf16ffeff174a333487c94074c14bc0c4afaa67f24b302023aa240b1a86fb40",
    "ci": "9ef5ba10117b30220170f577bf827a147d9c72e1870c1d590f0e3914a566a1f9",
    "legacy": "78a4172b4b129f3910253dde08b9bdfebc5437e1a3d17829e96b8fd9eaa98b1f",
    "linux": "02c155668791dc77b90e40497774fb60b8578520844ccbb12c1d1adc5040be13",
    "macos": "68455ac0276d6d68750e726ab9e9aa90964b445ace79559367ce48681f5f38a2",
    "retry": cold.PINS["retry"],
}


def historical(history, actions):
    chain = history["upstream"]
    exact(
        [chain["main_bytes_declared"], chain["main_sha256_checked"]],
        [s.LEGACY_MAIN_SIZE, s.LEGACY_MAIN],
    )
    revisions = [r["commit"] for r in chain["checked"]]
    exact(len(revisions), 12)
    exact(
        [
            row["head_sha"]
            for row in actions["runs"]
            if row["event"] == "push" and row["conclusion"] == "success"
        ],
        revisions,
    )
    tip, pull = actions["runs"][-2:]
    exact(
        [tip["id"], pull["id"], pull["event"], pull["conclusion"]],
        [ci.TIP_RUN, ci.PR_RUN, "pull_request", "action_required"],
    )
    exact(
        [pull["head_sha"], history["proposal_2"]["commit"], actions["pull_2"]["head"]],
        [hist.PR] * 3,
    )
    exact(
        [actions["pull_2"]["base"], history["proposal_2"]["parent"]],
        [revisions[-1]] * 2,
    )
    exact(actions["pull_request"], {"count": 0, "artifacts": 0, "steps": []})
    exact([actions[k] for k in ("tags", "releases", "artifacts")], [0] * 3)
    exact(history["proposal_2"]["delta"], hist.TOUCHED)
    exact(
        history["xlab"]["artifacts_by_basename_present"],
        dict.fromkeys(hist.INVENTORY, False),
    )
    exact(
        history["xlab"]["revision_and_binary_prefix_same_line"],
        [
            ["2026-11-29-option-a-step1-step2.md", 28],
            ["2026-11-29-option-a-step3-boot.md", 25],
        ],
    )
    return len(revisions)


def validation_counts(doc):
    rows = doc["controls"]
    counts = Counter()
    for cases in rows.values():
        for row in cases.values():
            counts[row["stop"]] += 1
            exact(row["input_opens"], int(row["stop"] == "identity"))
            exact(row["exit"], host.ERRORS[row["stop"]][0])
    exact(
        counts, {"path": 5, "continuous": 5, "timeout": 1, "focus": 1, "identity": 20}
    )
    exact(rows["preview_3"], rows["photo"])
    exact(rows["preview_3"], rows["main10"])
    exact(rows["preview_3"], rows["r3d"])
    exact(
        [
            doc["board"][k]
            for k in ("selected", "selected_missing", "resources_supplied")
        ],
        [45, 0, 0],
    )
    exact(
        [
            doc["guest_program_started"],
            doc["native_menu_confirmed"],
            doc["native_menu_frames"],
        ],
        [False, False, 0],
    )
    return dict(counts)


def paired_peer(mac):
    previous = mac["historical_peer"]
    exact(previous["binary_sha256"], mac["runner"]["binary_sha256"])
    exact(
        previous["checks"][next(iter(peer.MODES))],
        previous["checks"]["firmware-version"],
    )
    counts = Counter()
    for cases in previous["checks"].values():
        exact(sorted(cases), sorted(peer.SCENARIOS))
        for key, row in cases.items():
            expected = (
                "missing_manifest"
                if key == "no-manifest"
                else "missing_listed_file"
                if key in peer.UI
                else "missing_main"
            )
            exact(row["stop"], expected)
            exact(row["peer_ids"], peer.REQUESTED)
            exact(
                [row["socket_error"], row["qemu_log"]], [expected == "missing_main"] * 2
            )
            counts[expected] += 1
    exact(counts, {"missing_manifest": 2, "missing_listed_file": 16, "missing_main": 6})
    return dict(counts)


def compare(rows, extra):
    """Permit a new compiler's executable identity, never a different stop."""
    if extra.get("schema") == "zr-upstream-macos/1":
        baseline = rows["macos"]
        obs = extra["runner"]
        paired_peer(extra)
        signed = extra["signature"]
        expected = baseline["signature"]
        clean = dict(
            expected, original_strict_exit=0, original_resource_diagnostic=False
        )
        if encode(signed) != encode(clean):
            exact(signed, expected)
        normalized = dict(
            extra,
            signature=expected,
            runner=dict(obs, binary_sha256=baseline["runner"]["binary_sha256"]),
            historical_peer=dict(
                extra["historical_peer"],
                binary_sha256=baseline["runner"]["binary_sha256"],
            ),
        )
    else:
        baseline = rows["linux"]
        obs = extra
        normalized = dict(extra, binary_sha256=baseline["binary_sha256"])
    exact(normalized, baseline)
    s.need(re.fullmatch("[a-f0-9]{64}", obs["binary_sha256"]), "构建标识格式不符。")
    return obs["system"]


def verify(root, new=None):
    rows = {}
    for key, expected in PINS.items():
        path = (
            root.parent / "evidence-portable"
            if key == "retry" and root.name == "evidence-upstream"
            else root
        )
        data = read(path, key + ".json")
        exact(s.sha(encode(data)), expected)
        rows[key] = data
    cold.check_preflight(rows["retry"])
    checked = historical(rows["history"], rows["ci"])
    mac = rows["macos"]["runner"]
    linux = rows["linux"]
    exact(dict(mac, system="linux", binary_sha256=linux["binary_sha256"]), linux)
    exact(rows["legacy"]["manifest_path_live"], False)
    for observation in (mac, linux, rows["legacy"]):
        s.need(
            observation["binary_sha256"] != hist.HISTORICAL_QEMU,
            "需要重新核对原始构建记录。",
        )
    return {
        "evidence_records": len(rows),
        "upstream_commits": checked,
        "pr_jobs": rows["ci"]["pull_request"]["count"],
        "controls_per_platform": validation_counts(linux),
        "macos_linux_same_observations": True,
        "old_peer_failures": paired_peer(rows["macos"]),
        "additional_match": compare(rows, new) if new is not None else None,
        "actual_preflight_checks": len(rows["retry"]["trials"]),
        "verified_main": 0,
        "native_menu_confirmed": False,
        "language_survey_started": False,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("evidence", type=Path)
    parser.add_argument(
        "--compare", type=Path, help="new --linux or --macos negative control report"
    )
    args = parser.parse_args()
    try:
        result = verify(
            args.evidence,
            read(args.compare.parent, args.compare.name) if args.compare else None,
        )
    except (OSError, KeyError, IndexError, TypeError, ValueError, s.Stop) as exc:
        raise SystemExit("复核失败，请检查版本和记录是否完整。") from exc
    print(json.dumps(result, sort_keys=True, indent=2))
