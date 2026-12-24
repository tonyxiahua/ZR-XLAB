"""Pinned project history and reference-image controls. Never open an input set."""

import ast
import subprocess
import sys

from dev.c200.authors import history as h
from dev.c200.native import host, probe, references, screen, vision
from dev.c200.native import source as s
from dev.c200.resources import lineage as l

from . import build, navigation, profile

REVISIONS = (
    l.BASE,
    "d8a23844d2c8f351ed89c6c146922aca0ce59e57",
    "ce45e335d2e764b6600d47bb0d9824ee7511c560",
)
TRANSFER = "5d3b5c8c459f682d3492e15d0786f1362cfbe7b014a61a2caebf7a815616bfc2"
FILES = {
    "d2_5_update_page_receipt.json",
    "screen-019-firmware_version_final.ppm",
    profile.MANIFEST,
    profile.MAIN_NAME,
    "nikon-z9-lab.c",
}


def history():
    def git(folder, *args):
        return subprocess.check_output(
            ["/usr/bin/git", "--no-replace-objects", "-C", folder, *args],
            env={**s.CLEAN, "GIT_NO_LAZY_FETCH": "1"},
            timeout=20,
            stderr=subprocess.DEVNULL,
        ).decode()

    archive = build.LAB / "ZR-XLAB.git"
    revs = git(archive, "rev-list", l.BASE).splitlines()
    s.need(tuple(revs) == REVISIONS, "公开快照历史不符。")
    for i, rev in enumerate(revs):
        if i:
            s.need(
                git(archive, "diff", "--name-only", rev, revs[0]).splitlines()
                == ["README.md"],
                "公开快照有其他变更。",
            )
        files = git(archive, "ls-tree", "-r", "--name-only", rev).splitlines()
        s.need(
            len(files) == 156
            and FILES.isdisjoint(name.rsplit("/", 1)[-1] for name in files),
            "需重新核对新增资料。",
        )
    seen = (
        h.git(h.ZR, "log", "--format=%H", s.COMMIT, "--", l.BOARD).decode().splitlines()
    )
    s.need(len(seen) == 7 and seen[0] == h.FIRST, "公开模拟器历史变化。")
    for rev in seen:
        code = (
            h.git(h.ZR, "cat-file", "blob", rev + ":" + l.BOARD).decode()
            if rev == h.FIRST
            else git(s.ROOT.parent / "zr-qemu", "cat-file", "blob", rev + ":" + l.BOARD)
        )
        i = code.index("static bool zr_orientation_transfer(")
        s.need(
            s.sha(code[i : code.index("\n}", i) + 2].encode()) == TRANSFER,
            "公开版本的姿态处理逻辑有差异。",
        )
    return seen


def run():
    pr = profile.read()
    seen = history()
    displays = {}
    with s.dependencies() as (root, prepare, specs), host.isolated(root):
        config = probe.template(root, prepare, specs)
        module = s.load(root / "zrui/server.py", "zr_d25_reference")
        m = host.machine(module, root / "work")
        args = m._build_argv(m.runs_root)[0]
        opts = host.validate(args, config, root, m.runs_root)
        old = host.properties(["-M", pr.machine])
        s.need(
            len(opts) == 192 and old.items() <= opts.items(), "新旧机型参数集合不符。"
        )
        offsets = ast.literal_eval(l.declaration(l.pinned(l.FRAMES), "KEY_OFFSETS"))
        s.need(
            all(module.KEY_OFFSETS[k] == offsets[k] for k in set(profile.TRACE)),
            "前后版本的菜单按键不一致。",
        )
        reader = sys.modules["ai_control"]
        with vision.worker(root) as recognize:
            for name, pin in references.ZR.items():
                rgb = references.pixels(references.picture(name), pin, (0, 0))
                state = reader.menu_state(rgb)
                frame = screen.Frame(
                    "illustration",
                    0,
                    0,
                    0,
                    0,
                    0,
                    state["focus"],
                    state["tab"],
                    state["row"],
                    rgb,
                )
                displays[name] = {
                    "visible": navigation.visible(rgb),
                    "menu": navigation.highlight(frame),
                    "recording": reader.is_recording(rgb),
                    "eligible_for_menu_retry": navigation.eligible(
                        frame, reader, recognize
                    ),
                }
    return {
        "schema": "zr-d25-comparison/1",
        "public_project_history": list(REVISIONS),
        "orientation_revisions": seen,
        "orientation_function_sha256": TRANSFER,
        "public_board_defaults": len(old),
        "public_gui_no_card": len(opts),
        "shared_values": len(old.items() & opts.items()),
        "same_button_offsets": sorted(set(profile.TRACE)),
        "indicator_controls": displays,
        "reference_only": True,
        "profile": [r.label for r in pr.banks],
        "excluded": ["0A", "0B", "0C", "0D"],
        "declared_bytes": sum(r.length for r in pr.banks),
        "prior_note": {
            "frames": 550,
            "ticks": 553,
            "virtual_ns": 19847844569,
            "ppm_sha256": screen.PRIOR,
        },
        "camera_application_started": False,
        "native_menu_confirmed": False,
    }
