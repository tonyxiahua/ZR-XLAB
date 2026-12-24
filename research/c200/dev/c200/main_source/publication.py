"""Offline inventory of *reachable* objects at three public tips.

Pinned object metadata, ordinary LFS pointer headers, and public front-end
markers only. Do not execute code from Git, search unreferenced objects,
contact remotes or retrieve LFS content. Emit no third-party files or paths.
"""

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from dev.c200.native import source as s

LAB = s.ROOT / "build/checks/zr-main-source/work"
TIPS = {
    "zr-gui": (
        s.COMMIT,
        "8dba9316ae38a90a47bdf77a5d26b2547982b235ec573de546e88659a4bf5103",
    ),
    "ZR-XLAB": (
        "f80ad885131dbbaabd9d6292f7b83b951af68157",
        "ab6dd52198e03d65b5fd09a84f99dae59a39b4fa56bebae3ee537a509de512e7",
    ),
    "preview": (
        "accece9badb26118bbf4b8c128a2c06828e65ce9",
        "48f0c6c81a65d213d740bf819273ec4822ea50f4d7eb50450b45144cf9bb0bc9",
    ),
}
POINTERS = (
    b"version https://git-lfs.github.com/spec/v1",
    b"version https://hawser.github.com/spec/v1",
)
MARKERS = {
    "project_main_name": b"eg2210_0200i0.b",
    "gui_example": b"main-c200.bin",
    "updater_name": b"zr__0200.bin",
    "registered_digest": s.MAIN.encode(),
}
REMOTE = re.compile(
    rb"webassembly|\bwasm\b|\bqemu\b|(?:websocket|fetch|eventsource|xmlhttprequest|import|worker)\s*\(|<iframe|<script[^>]+src\s*=",
    re.IGNORECASE,
)


def records(directory, tag):
    def git(*args, data=b""):
        return subprocess.run(
            [
                "/usr/bin/git",
                "--no-lazy-fetch",
                "--no-replace-objects",
                "-C",
                directory,
                *args,
            ],
            env={
                **s.CLEAN,
                "GIT_CONFIG_NOSYSTEM": "1",
                "GIT_CONFIG_GLOBAL": "/dev/null",
                "GIT_NO_LAZY_FETCH": "1",
                "GIT_TERMINAL_PROMPT": "0",
                "GIT_ALLOW_PROTOCOL": "",
            },
            input=data,
            capture_output=True,
            check=True,
            timeout=30,
        ).stdout

    tip, pin = TIPS[tag]
    s.need(
        git("rev-parse", "--is-shallow-repository") == b"false\n", "需要完整提交历史。"
    )
    objects = git(
        "rev-list", "--objects", "--missing=print", "--no-object-names", tip
    ).splitlines()
    s.need(
        all(re.fullmatch(rb"[0-9a-f]{40}", oid) for oid in objects), "对象清单不完整。"
    )
    metadata = git(
        "cat-file", "--batch-check", data=b"\n".join(sorted(objects)) + b"\n"
    )
    s.need(s.sha(metadata) == pin, "公开对象类型或大小有变化。")
    blobs = {
        oid: int(n)
        for row in metadata.splitlines()
        for oid, kind, n in [row.split()]
        if kind == b"blob"
    }
    tips = git("rev-list", "--reverse", tip).decode("ascii").splitlines()
    trees = []
    for rev in tips:
        tree = git("ls-tree", "-r", "-z", rev)
        entries = []
        for row in tree.rstrip(b"\0").split(b"\0"):
            head, path = row.split(b"\t", 1)
            mode, kind, oid = head.split()
            s.need(
                mode in (b"100644", b"100755") and kind == b"blob" and oid in blobs,
                "发现非普通文件，需复核。",
            )
            entries.append((oid, path))
        trees.append(entries)
    s.need(
        {oid for tree in trees for oid, _ in tree} == set(blobs), "有文件未计入公开树。"
    )
    # The historical archive contributes metadata only, except for checking
    # the header of potential small Git LFS text pointers.
    subset = [oid for oid, n in blobs.items() if tag != "ZR-XLAB" or n <= 1024]
    batch = git("cat-file", "--batch", data=b"\n".join(subset) + b"\n")
    facts = inspect_blobs(batch, subset, blobs, tag)
    result = {
        "tip": tip,
        "object_metadata_sha256": pin,
        "commits": len(tips),
        "unique_blobs": len(blobs),
        "largest_blob": max(blobs.values()),
        "unique_blob_bytes": sum(blobs.values()),
        "blobs_at_expected_size": sum(n == s.MAIN_SIZE for n in blobs.values()),
        "lfs_pointers": sum(f["pointer"] for f in facts.values()),
        "gitlinks": 0,
        "current_files": len(trees[-1]),
    }
    if tag == "zr-gui":
        for key in MARKERS:
            counts = [sum(facts[oid][key] for oid, _ in tree) for tree in trees]
            result[key] = {
                "first": next(
                    (r for r, n in zip(tips, counts, strict=True) if n), None
                ),
                "files_each_revision": counts,
            }
    elif tag == "preview":
        pages = [
            max(
                (oid for oid, path in tree if path.endswith(b".html")),
                key=blobs.__getitem__,
            )
            for tree in trees
        ]
        result["local_menu_function_revisions"] = sum(
            facts[oid]["local"] for oid in pages
        )
        result["runtime_marker_blobs"] = sum(f["runtime"] for f in facts.values())
    return result


def inspect_blobs(raw, ids, sizes, tag):
    pos = 0
    found = {}
    for oid in ids:
        n = sizes[oid]
        head = oid + b" blob " + str(n).encode() + b"\n"
        s.need(raw.startswith(head, pos), "公开对象标题与长度不符。")
        pos += len(head)
        data = raw[pos : pos + n]
        s.need(raw[pos + n : pos + n + 1] == b"\n", "公开对象记录不完整。")
        pos += n + 1
        found[oid] = {"pointer": n <= 1024 and data.startswith(POINTERS)}
        if tag == "zr-gui":
            lower = data.lower()
            found[oid].update({k: v in lower for k, v in MARKERS.items()})
        if tag == "preview":
            found[oid].update(
                local=b"function toggleMenu" in data
                and b"function renderMenuBody" in data,
                runtime=bool(REMOTE.search(data)),
            )
    s.need(pos == len(raw), "公开对象记录有多余内容。")
    return found


def main():
    parser = argparse.ArgumentParser(
        allow_abbrev=False, description="只读核对本地三个固定公开 Git 修订，不联网。"
    )
    parser.add_argument("--gui", type=Path, default=LAB / "zr-gui.git")
    parser.add_argument(
        "--xlab", type=Path, default=s.ROOT / "build/checks/zr-d25/ZR-XLAB.git"
    )
    parser.add_argument("--preview", type=Path, default=LAB / "zr-ui-preview-7c2a.git")
    args = parser.parse_args()
    result = {"schema": "zr-main-publication/1"}
    try:
        for tag, folder in zip(TIPS, (args.gui, args.xlab, args.preview), strict=True):
            result[tag] = records(folder, tag)
    except (OSError, s.Stop, ValueError, subprocess.SubprocessError) as exc:
        raise SystemExit(
            str(exc) if isinstance(exc, s.Stop) else "固定公开修订缺失或读取失败。"
        ) from None
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
