"""Identify the upstream ZR runner and the dated host receipts. Offline Git only."""

import argparse
import json
import sys
from datetime import UTC, datetime
from pathlib import Path

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from dev.c200.d25.verify import exact
from dev.c200.main_source import author as a
from dev.c200.main_source.public_ids import PINS
from dev.c200.native import source as s

FIRST = "ab3c4ca30dd36612c080960d369506d017c465c7"
PR = PINS["fork"][1]
HISTORICAL_QEMU = "2a575f28a7b5425e3cce30a4b9c639c822a6c61e906abaaa751a037a13ecdb20"
PREVIEW = "tools/zr/profiles/zr-native-preview.json"
TOUCHED = {
    "publication-manifest.json": "M",
    "tests/test_isobmff_raw_index.py": "A",
    "tools/audit_publication.py": "M",
    "tools/isobmff_raw_index.py": "M",
}

# Check the connections, not just a version label in a README. The code in
# these commits is inspected as text only. No code is executed from the fork.
CHAIN = {
    "docs/zr-inputs.md": ["ZR C1.11", "88,157,349", s.LEGACY_MAIN],
    "tools/run_zr.py": [
        "firmware=a.firmware.resolve()",
        "WL_ZR_FIRMWARE=str(firmware)",
        "tools/zr/probe_zr_mcu.py",
        "zr-native-preview.json",
    ],
    "tools/zr/probe.py": [
        "MAIN=Path(os.environ['WL_ZR_FIRMWARE'])",
        f"MAIN_SHA='{s.LEGACY_MAIN}'",
    ],
    "tools/zr/probe_zr_boot.py": [
        "from probe import MAIN,MAIN_SHA",
        f"MAIN_BYTES={s.LEGACY_MAIN_SIZE}",
    ],
    "tools/zr/probe_zr_mcu.py": [
        "from probe_zr_boot import MAIN, MAIN_SHA",
        "machine='nikon-zr-lab',firmware=MAIN,firmware_sha=MAIN_SHA",
        "input_states(mode_keys,continuous_shutter=True)",
        "focus_gates=parse_focus_gates(args.mode_focus_after_state,2*len(mode_keys))",
    ],
    "tools/zr/contract_guest.py": [
        "sha(firmware) != firmware_sha:",
        "invalid slug or firmware fingerprint",
    ],
    "tools/zr/zr_key_sequence.py": [
        "continuous shutter requires",
        "unique interior release states",
    ],
    PREVIEW: ['"mode_continuous_shutter": true', '"mode_liveview_timeout_seconds": 10'],
}
BOOT = "docs/zr-qemu-c200-boot.md"
TABLE = "docs/zr-qemu-c200-inputs.md"
INVENTORY = (
    "build-manifest.json",
    "emu02_qualification_receipt.json",
    "c200_boot_receipt.json",
    "d2_4_ui_receipt.json",
    "d2_5_update_page_receipt.json",
    "c200-roms-manifest.json",
    "screen-019-firmware_version_final.ppm",
    "screen-019-firmware_version_final.png",
)


def tree(repo, revision):
    records = a.git(repo, "ls-tree", "-rz", revision)
    files = {}
    for record in records.rstrip(b"\0").decode().split("\0"):
        header, name = record.split("\t", 1)
        mode, kind, value = header.split()
        s.need(
            kind == "blob" and mode in {"100644", "100755"} and name not in files,
            "固定版本的文件表有变化。",
        )
        files[name] = value
    return files


def history(repo):
    rows = (
        a.git(repo, "log", "--reverse", "--format=%H|%P|%cI", a.PARENT)
        .decode()
        .splitlines()
    )
    exact(len(rows), 12)
    seen = {}
    snapshots = []
    parent = ""
    for row in rows:
        rev, previous, stamp = row.split("|")
        exact(previous, parent)
        parent = rev
        objects = tree(repo, rev)
        for filename, phrases in CHAIN.items():
            blob = objects[filename]
            if blob not in seen:
                raw = a.git(repo, "cat-file", "blob", blob).decode()
                s.need(
                    all(token in raw for token in phrases) and s.MAIN not in raw,
                    "旧版 ZR 入口的身份声明或调用关系不同。",
                )
                seen[blob] = (
                    filename,
                    "liveview deadline requires a post-shot or video visibility gate"
                    in raw,
                )
            exact(seen[blob][0], filename)
        snapshots.append(
            {
                "commit": rev,
                "committed": stamp,
                "preflight_source_blobs": {path: objects[path] for path in CHAIN},
                "checks_postshot_timeout": seen[objects["tools/zr/probe_zr_mcu.py"]][1],
            }
        )
    exact([snapshots[0]["commit"], parent], [FIRST, a.PARENT])
    counts = {
        path: len({r["preflight_source_blobs"][path] for r in snapshots})
        for path in CHAIN
    }
    return {
        "checked": snapshots,
        "variants": counts,
        "file_count_at_tip": len(objects),
        "main_bytes_declared": s.LEGACY_MAIN_SIZE,
        "main_sha256_checked": s.LEGACY_MAIN,
    }, objects


def proposal(repo, original):
    parent, timestamp = (
        a.git(repo, "log", "-1", "--format=%P %ct", PR).decode().strip().split()
    )
    exact(parent, a.PARENT)
    proposed = tree(repo, PR)
    delta = {}
    for name in original.keys() | proposed.keys():
        if proposed.get(name) != original.get(name):
            delta[name] = (
                "A" if name not in original else "D" if name not in proposed else "M"
            )
    exact(delta, TOUCHED)
    return {
        "commit": PR,
        "parent": parent,
        "committed_utc": datetime.fromtimestamp(int(timestamp), UTC).isoformat(),
        "delta": delta,
        "unchanged_paths": len(set(original) - set(delta)),
        "preflight_identical": all(original[k] == proposed[k] for k in CHAIN),
        "unchanged_qemu_tree": all(
            proposed[k] == v for k, v in original.items() if k.startswith("qemu/")
        ),
    }


def sightings(repo, documents, terms):
    """Return only exact allowlisted tokens' positions. No note text."""
    data = a.git(
        repo,
        "grep",
        "--no-textconv",
        "-I",
        "-i",
        "-n",
        "-o",
        "-F",
        *(arg for token in terms for arg in ("-e", token)),
        a.XLAB,
        "--",
        *documents,
        empty=True,
    )
    hits = {token: [] for token in terms}
    for row in data.decode().splitlines():
        rev, path, number, token = row.split(":", 3)
        exact(rev, a.XLAB)
        s.need(path in documents and token.lower() in hits, "文档匹配范围不符。")
        hits[token.lower()].append((path, int(number)))
    return hits


def reports(repo, commits):
    files = tree(repo, a.XLAB)
    sessions = {
        day: sorted(
            p
            for p in files
            if p.startswith(f"notes/sessions/2026-11-{day}-") and p.endswith(".md")
        )
        for day in ("28", "29")
    }
    exact([len(v) for v in sessions.values()], [6, 20])
    paths = [*sessions["28"], *sessions["29"], BOOT, TABLE]
    revisions = a.git(repo, "rev-list", a.XLAB).decode().splitlines()
    exact(len(revisions), 3)
    for revision in revisions[1:]:
        before = tree(repo, revision)
        exact(
            {path: before[path] for path in paths},
            {path: files[path] for path in paths},
        )
    prefixes = [rev[:8] for rev in commits]
    host = HISTORICAL_QEMU[:8]
    tags = [
        "run_zr.py",
        "zr-native-preview.json",
        "probe_zr_mcu.py",
        "probe_zr_boot.py",
        "zr_qemu_session.py",
        "zr_mcu_peer.py",
        "eg2210_0200i0.b",
        s.MAIN[:8],
        s.LEGACY_MAIN[:8],
        *INVENTORY,
    ]
    hits = sightings(repo, paths, [*prefixes, host, *tags])
    full = sightings(repo, paths, [a.PARENT, HISTORICAL_QEMU, s.MAIN])
    for token, expected in [
        (a.PARENT, [(BOOT, 13), (TABLE, 14)]),
        (HISTORICAL_QEMU, [(BOOT, 14)]),
        (s.MAIN, [(TABLE, 35)]),
    ]:
        exact(sorted(full[token]), sorted(expected))
    together = set(hits[a.PARENT[:8]]) & set(hits[host])
    dated = set(sessions["28"] + sessions["29"])
    cooccurrences = [
        [Path(name).name, line] for name, line in sorted(together) if name in dated
    ]
    seen_names = {Path(path).name for path in files}
    return {
        "xlab": a.XLAB,
        "public_snapshots": revisions,
        "unchanged_document_count": len(paths),
        "counts_by_session_date": {
            day: {
                token: sum(path in names for path, _ in result)
                for token, result in hits.items()
            }
            for day, names in sessions.items()
        },
        "revision_and_binary_prefix_same_line": cooccurrences,
        "full_ids": {
            "revision": full[a.PARENT],
            "host": full[HISTORICAL_QEMU],
            "main": full[s.MAIN],
        },
        "early_report_qemu_sha256": HISTORICAL_QEMU,
        "artifacts_by_basename_present": {
            name: name in seen_names for name in INVENTORY
        },
        "version_page_note_references": sorted(
            [
                [token, line]
                for token, rows in hits.items()
                for name, line in rows
                if name.endswith("/2026-11-29-d2-5-firmware-version-page.md")
            ]
        ),
    }


def study(upstream, branch, xlab):
    history_data, last = history(upstream)
    result = {
        "schema": "zr-upstream-history/1",
        "upstream": history_data,
        "proposal_2": proposal(branch, last),
        "xlab": reports(xlab, [row["commit"] for row in history_data["checked"]]),
    }
    return result


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("upstream", "branch", "xlab"):
        p.add_argument(name, type=Path)
    args = p.parse_args()
    print(
        json.dumps(
            study(args.upstream, args.branch, args.xlab), indent=2, sort_keys=True
        )
    )
