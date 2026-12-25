"""Replay the published D2.4 and D2.5 host entry points with absent files.

Only the four pinned public Python sources enter the temporary directory.
The bundle, live camera, user-supplied manifests and real payload are absent.
"""

import ast
import json
import subprocess
import sys
import tempfile
from pathlib import Path

from dev.c200.d25 import profile
from dev.c200.d25.verify import exact, read
from dev.c200.main_source import author as a
from dev.c200.main_source import author_stock as stock
from dev.c200.native import source as s
from dev.c200.resources import lineage as ref

FILES = (ref.UI, ref.SESSION, ref.FRAMES, ref.DELIVER)
MODES = {"shooting-ui": "d2-4-shooting-ui/1", "firmware-version": "d2-5-update-page/1"}
UI = tuple(f"{n:02X}" for n in profile.UI)
REQUESTED = sorted(hex(n) for n in profile.UI)
SCENARIOS = ("no-manifest", *UI, "0C", "empty", "alias")


def source(repo, filename):
    s.need(filename in FILES, "只核对固定的主机程序。")
    data = a.git(repo, "cat-file", "blob", a.XLAB + ":" + filename)
    exact(s.sha(data), ref.PINS[filename])
    return data


def model(repo):
    session = source(repo, ref.SESSION).decode()
    props = ["nikon-zr-lab"]
    for field in ("ZR_BASE_FIXTURES", "ZR_UI_EXTRA_FIXTURES"):
        props.append(ast.literal_eval(ref.declaration(session, field)))
    line = ",".join(props)
    exact(s.sha(line.encode()), profile.MACHINE_SHA)
    return line


def classify(receipt, log, mode, absent, rom, no_manifest):
    """The peer alone does not identify a missing MAIN. Require the exact log."""
    exact(
        [
            receipt[k]
            for k in ("schema", "mode", "patched", "rom_profile", "rom_ids", "passed")
        ],
        [MODES[mode], mode, False, "ui", REQUESTED, False],
    )
    s.need(
        not any(receipt.get(k) for k in ("nav_trace", "delivered_keys")),
        "不应出现按键。",
    )
    error = receipt["error"]
    if log is None:
        if no_manifest and error == repr(
            FileNotFoundError(2, "No such file or directory")
        ):
            return "missing_manifest"
        if not no_manifest and error == repr(
            FileNotFoundError(f"Missing ROM file: {rom}")
        ):
            return "missing_listed_file"
        raise s.Stop("没有匹配的历史入口日志。")
    s.need(not no_manifest and bool(log.strip()), "缺少本次错误行。")
    exact(
        log.strip().splitlines()[-1],
        f"qemu-system-aarch64: Could not open '{absent}': No such file or directory",
    )
    exact(error, repr(RuntimeError("QEMU failed to open control sockets")))
    return "missing_main"


def case(root, mode, key, executable):
    path = root / mode / key
    path.mkdir(parents=True, mode=0o700)
    manifest = path / profile.MANIFEST
    rom = path / ("absent-" + key)
    app = path / ("main-c200.bin" if key == "alias" else profile.MAIN_NAME)
    no_manifest = key == "no-manifest"
    if not no_manifest:
        items = {} if key in ("empty", "alias") else {key: {"file": rom.name}}
        manifest.write_text(json.dumps({"items": items}))
    work = path / "run"
    screens = path / "screens"
    args = [
        sys.executable,
        "-I",
        "-B",
        root / ref.UI,
        "--mode",
        mode,
        "--qemu",
        executable,
        "--firmware",
        app,
        "--roms-dir",
        path,
        "--manifest",
        manifest,
        "--work-dir",
        work,
        "--receipt",
        path / "result.json",
        "--screens-dir",
        screens,
    ]
    exact([s.size(app), s.size(rom)], [None, None])
    run = subprocess.run(
        args,
        cwd=path,
        env={**s.CLEAN, "HOME": str(root), "TMPDIR": str(root)},
        stdin=subprocess.DEVNULL,
        capture_output=True,
        timeout=22,
        check=False,
    )
    exact(run.returncode, 2)
    receipt = read(path, "result.json")
    log = work / "stderr.log"
    lines = None if not log.exists() else s.read(log, limit=1024 * 1024).decode()
    stop = classify(receipt, lines, mode, app, rom, no_manifest)
    exact([s.size(app), s.size(rom), any(screens.rglob("*"))], [None, None, False])
    return {
        "stop": stop,
        "exit": run.returncode,
        "peer_ids": receipt["rom_ids"],
        "item_count": None if no_manifest else len(items),
        "qemu_log": lines is not None,
        "socket_error": receipt["error"]
        == repr(RuntimeError("QEMU failed to open control sockets")),
    }


def replay(repo, executable, digest):
    exact(s.digest(executable, limit=200_000_000), digest)
    exact(stock.signature(executable, strict=True).returncode, 0)
    with tempfile.TemporaryDirectory(prefix="zr-p-", dir="/private/tmp") as tmp:
        root = Path(tmp)
        (root / "tools").mkdir()
        for filename in FILES:
            (root / filename).write_bytes(source(repo, filename))
        rows = {
            mode: {key: case(root, mode, key, executable) for key in SCENARIOS}
            for mode in MODES
        }
        exact({p: s.digest(root / p) for p in FILES}, {p: ref.PINS[p] for p in FILES})
    exact(s.digest(executable, limit=200_000_000), digest)
    return {
        "schema": "zr-upstream-peer/1",
        "commit": a.XLAB,
        "binary_sha256": digest,
        "host_source_sha256": {p: ref.PINS[p] for p in FILES},
        "checks": rows,
        "camera_files": 0,
        "guest_program_started": False,
        "native_menu_confirmed": False,
        "native_menu_frames": 0,
    }
