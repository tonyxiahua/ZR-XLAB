"""Rebuild the source-only report from pinned public GitHub revisions.

No use of the local checkout, user's Git credentials, firmware folders, camera,
emulator or other builds. Use verify.py instead for a fully offline check.
"""

import json
import subprocess
import sys
import tempfile
from contextlib import contextmanager
from pathlib import Path

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from dev.c200.authors import history as h
from dev.c200.d25 import build, comparison
from dev.c200.native import source as s
from dev.c200.origins import audit, verify
from dev.c200.resources import lineage as ref

PUBLIC = (
    ("tonyxiahua", "ZR-XLAB", comparison.REVISIONS, ()),
    ("kaconAh", h.ZR, (s.COMMIT,), ((s.COMMIT, audit.BUILDER),)),
    (
        "WonderLantern",
        h.Z8,
        (*h.Z8_HEADS, h.Z8_OLD),
        (
            (h.Z8_OLD, "docs/firmware.md"),
            (h.Z8_OLD, "tools/rom_inputs.py"),
            (h.Z8_HEAD, "tools/rom_inputs.py"),
        ),
    ),
    ("XinmiaoZhao", h.NFP, (h.LOG,), ((h.LOG, h.REPORT),)),
)

# The board build does not need this archive. For the optional provenance
# comparison, fetch only pinned public declarations and observations.
XLAB_HISTORY = (
    *PUBLIC[0][:3],
    tuple(
        (ref.BASE, path)
        for path in (
            ref.SESSION,
            ref.UI,
            ref.VIDEO,
            ref.TABLE,
            ref.FRAMES,
            ref.DELIVER,
            ref.INPUTS,
            ref.OWNER,
            ref.EARLY,
            ref.FULL,
            ref.DIAGNOSIS,
            ref.REBUILD,
            ref.HUD,
            ref.NOTE,
        )
    ),
)

# Only the extended comparison needs the parent history (14 commits) and
# stock front end. Keep the older, minimal fetch for the input audit.
GUI_HISTORY = (
    "kaconAh",
    h.ZR,
    (s.COMMIT,),
    tuple(
        (s.COMMIT, path)
        for path in (
            *s.FILES,
            "NOTICE.md",
            "docs/firmware-files.md",
            "qemu/nikon-z9-lab.c",
            "qemu/nikon-zr-pdaf.h",
            "qemu/nikon-zr-nor-lv-section.h",
        )
    ),
)


# Build only the fixed public GUI revision when recompiling the board.
GUI_BUILD = ("kaconAh", h.ZR, (s.COMMIT,), ())


def fetch(folder, target):
    s.need(
        target in (*PUBLIC, XLAB_HISTORY, GUI_HISTORY, GUI_BUILD), "未登记的公开仓库。"
    )
    owner, project, revisions, files = target
    repo = folder / (project + ".git")
    repo.mkdir(mode=0o700)

    def git(*args):
        return subprocess.run(
            [
                "/usr/bin/git",
                "--no-replace-objects",
                "-C",
                repo,
                "-c",
                "gc.auto=0",
                "-c",
                "fetch.recurseSubmodules=false",
                "-c",
                "http.followRedirects=false",
                *args,
            ],
            env={
                **s.CLEAN,
                "GIT_CONFIG_NOSYSTEM": "1",
                "GIT_CONFIG_GLOBAL": "/dev/null",
                "GIT_TERMINAL_PROMPT": "0",
                "GIT_ALLOW_PROTOCOL": "https",
            },
            stdin=subprocess.DEVNULL,
            check=True,
            timeout=90,
            capture_output=True,
        ).stdout

    git("init", "--bare", "--quiet", "--template=")
    git("remote", "add", "origin", f"https://github.com/{owner}/{project}.git")
    # XLAB is the only snapshot scanned in full for published digest mentions.
    # No checkout. Other projects need only the listed source objects and trees.
    flags = ["--filter=blob:none"] if files else []
    git(
        "fetch",
        "--no-tags",
        "--depth=16" if target == GUI_HISTORY else "--depth=1",
        "--no-write-fetch-head",
        "--quiet",
        *flags,
        "origin",
        *revisions,
    )
    for rev in revisions:
        s.need(
            git("rev-parse", "--verify", rev + "^{commit}").strip() == rev.encode(),
            "缺少指定修订。",
        )
    for rev, path in files:
        s.need(git("cat-file", "blob", rev + ":" + path), "指定的公开文件为空。")


@contextmanager
def sources_only(root):
    old = s.ROOT, s.GUI, h.WORK, build.LAB, s.CLEAN
    try:
        s.ROOT, s.GUI = root / "ZR-XLAB.git", root / (h.ZR + ".git")
        h.WORK = build.LAB = root
        s.CLEAN = {
            **s.CLEAN,
            "GIT_CONFIG_GLOBAL": "/dev/null",
            "GIT_CONFIG_NOSYSTEM": "1",
            "GIT_NO_LAZY_FETCH": "1",
            "GIT_ALLOW_PROTOCOL": "",
            "GIT_TERMINAL_PROMPT": "0",
        }
        yield
    finally:
        s.ROOT, s.GUI, h.WORK, build.LAB, s.CLEAN = old


def run():
    s.need(sys.flags.isolated and sys.dont_write_bytecode, "需要隔离的 Python。")
    with tempfile.TemporaryDirectory(prefix="zr-public-inputs-", dir="/tmp") as tmp:
        root = Path(tmp)
        for target in PUBLIC:
            print("核对公开修订  " + target[1], file=sys.stderr, flush=True)
            fetch(root, target)
        with sources_only(root):
            report = audit.run()
            verify.audit(report)
            return report


if __name__ == "__main__":
    if len(sys.argv) != 1:
        raise SystemExit("公开来源实验不接受本机路径或其他参数。")
    try:
        value = run()
    except (s.Stop, ValueError, KeyError, OSError, subprocess.SubprocessError) as exc:
        raise SystemExit("公开来源复验未完成。" + type(exc).__name__) from None
    print(json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True))
