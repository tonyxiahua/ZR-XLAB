"""Recheck the published revision graph and raw evidence *identities* offline.

The repositories are read from local Git caches. We do not load a patcher, use
an updater as an application, or publish camera data. The Python corpus is
compared by whole-file hash only. Submodules and untracked files are excluded.
"""

import hashlib
import io
import json
import subprocess

from dev.c200.native import inputs
from dev.c200.native import source as s

WORK = s.ROOT / "build/checks/zr-authors/work"
ZR = "zr-gui"
Z8 = "z8-qemu"
NFP = "NikonFirmwarePatch"
BASE = "a188b3726b91eab6ae7ea217d0550f62887d10cf"
FIRST = "4fe4c789905744196f6d0845e966e6e23e1db326"
Z8_OLD = "c24e33460ab311b8b120b19ba25f532ccef1b391"
Z8_HEAD = "d50b07dbaeebae45b2cff936e5bfcd85251ac1fd"
Z8_HEADS = (
    Z8_HEAD,
    "109e01465294284c0ec84e8c11d780a8cc5fa698",
    "6d9b959b478142191e6144d022faee26122ab83c",
    "8fc92a134586d948547daf7cff8755dfb90502a4",
    "a4e60e0be8ec5c052a87618da40ee63b124eaf60",
    "e27021e500cb0af54d31e9aa10712240a5c7cc6e",
)
LOG = "ebc9790b6336cb1b9b948fa7b30b50f8516c3d1d"
RELEASE = "b01d1a6ab7c4db0db5419e74cc57f4c0366f84cf"
BOARD = "0b48ea878b74e3dc12d23e11ef9b9832850e0bb7"
NOTES_SHA = "6ce4986e84f43cd0cd142586030cd3bbbe23466ea6589ecff59915e8de7adfe5"
NOTES = s.ROOT / "docs/zr-qemu-c200-inputs.md"
REPORT = "docs/validation-summary.json"
GUIDE_SHA = "98b81a0ce1ecf9607107e7a1f113401b7079da6d7ca8a546c90b865771edc6ea"
LOG_SHA = "3ffbb6c65f473362e68e024e3fc02de3ba966d764fbedc7ecfa3bd1e64b3884f"
RELEASE_SHA = "8a5642dce72b1b6902c7f09e16975c562bde2b4235c90d4a8aed1db31f5d392c"


def git(project, *args, stdin=b""):
    s.need(project in (ZR, Z8, NFP), "未登记的对照库。")
    return subprocess.run(
        [
            "/usr/bin/git",
            "--no-replace-objects",
            "-C",
            WORK / (project + ".git"),
            *args,
        ],
        env={
            **s.CLEAN,
            "GIT_NO_LAZY_FETCH": "1",
            "GIT_CONFIG_GLOBAL": "/dev/null",
            "GIT_CONFIG_NOSYSTEM": "1",
        },
        input=stdin,
        check=True,
        capture_output=True,
        timeout=40,
    ).stdout


def public(project, revision, name, digest):
    data = git(project, "cat-file", "blob", revision + ":" + name)
    s.need(s.sha(data) == digest, "公开资料的版本不匹配。")
    return data


def zr_history():
    for ref, parent in ((s.COMMIT, FIRST), (FIRST, BASE)):
        s.need(
            git(ZR, "show", "-s", "--format=%P", ref).decode().strip() == parent,
            "ZR 版本链不符。",
        )
    delta = (
        git(ZR, "diff", "--no-ext-diff", "--name-only", FIRST, s.COMMIT)
        .decode()
        .splitlines()
    )
    s.need(delta == ["README.md"], "ZR 第二次提交有代码变化。")
    guide = "docs/firmware-files.md"
    for rev in (FIRST, s.COMMIT):
        public(
            ZR,
            rev,
            guide,
            "34c406e7c570d9bcdf9ef6082c895040f5972f45d691967b22bc7acb38025b85",
        )
        name = "tools/prepare_firmware.py"
        public(ZR, rev, name, s.FILES[name])
    public(
        ZR,
        BASE,
        "docs/zr-inputs.md",
        "715d5a3510ef8c175aa67178498c5f0c7bf3f3310d3755041fd9e65e7ba4072e",
    )
    notes = s.read(NOTES, limit=256 * 1024)
    s.need(s.sha(notes) == NOTES_SHA, "历史身份记录版本不符。")
    return {
        "base": BASE,
        "first_c200": FIRST,
        "tip": s.COMMIT,
        "commits": int(git(ZR, "rev-list", "--count", s.COMMIT)),
        "ahead": int(git(ZR, "rev-list", "--count", BASE + ".." + s.COMMIT)),
        "last_change": delta,
        "note_matches_main_sha256": s.MAIN.encode() in notes.lower(),
        "note_matches_main_size": str(s.MAIN_SIZE).encode() in notes.replace(b",", b""),
        "notes_include_application": False,
        "main_bytes": s.MAIN_SIZE,
        "camera_image_bytes": s.MEMORY_SIZE,
    }


def corpus_hashes(project, oids):
    """Read raw Git blobs only. Ignore checkout filters, working trees and paths."""
    request = b"".join(oid + b"\n" for oid in sorted(oids))
    stream = io.BytesIO(git(project, "cat-file", "--batch", stdin=request))
    result = set()
    for oid in sorted(oids):
        header = stream.readline().split()
        s.need(len(header) == 3 and header[:2] == [oid, b"blob"], "缺少公开脚本对象。")
        length = int(header[-1])
        s.need(0 <= length <= 4 * 1024**2, "脚本大小不符合检查预期。")
        blob = stream.read(length)
        s.need(len(blob) == length and stream.read(1) == b"\n", "公开脚本对象不完整。")
        result.add(hashlib.sha256(blob).hexdigest())
    s.need(not stream.read(1), "脚本集合长度不符。")
    return result


def history(project, tips, log):
    commits = set(git(project, "rev-list", *tips).decode().splitlines())
    old = LOG if project == NFP else Z8_OLD
    s.need(old in commits, "缺少历史版本。")
    cases = log["cases"]
    runners = {x["evidence"]["runner.py"] for x in cases}
    expected = {
        name.encode() for x in cases for name in (*x["evidence"], *x["menu_screens"])
    }
    hit = set()
    oids = set()
    for commit in sorted(commits):
        for entry in git(project, "ls-tree", "-rz", commit).split(b"\0"):
            if not entry:
                continue
            detail, path = entry.split(b"\t", 1)
            mode, kind, oid = detail.split()
            if kind != b"blob" or mode not in (b"100644", b"100755"):
                continue
            if path.endswith(b".py"):
                oids.add(oid)
            name = path.rsplit(b"/", 1)[-1]
            if name in expected:
                hit.add(name)
    hashes = corpus_hashes(project, oids)
    return {
        "heads": len(tips),
        "commits": len(commits),
        "commit_set": s.sha("".join(sorted(commits)).encode()),
        "board_in_graph": BOARD in commits,
        "tools_in_graph": Z8_OLD in commits,
        "matching_evidence_basenames": len(hit),
        "evidence_basenames_checked": len(expected),
        "distinct_python_sources": len(hashes),
        "python_set": s.sha("".join(sorted(hashes)).encode()),
        "matching_runner_digests": len(hashes & runners),
    }


def report(rev, pin):
    return json.loads(public(NFP, rev, REPORT, pin), object_pairs_hook=inputs.unique)
