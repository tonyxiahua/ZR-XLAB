"""Trace the real GUI -> local QEMU boundary, with no guest and paused CPUs.

Build a new command from the pinned host helper in a private empty directory.
Never accept existing launch records, firmware, dumps or runtime paths.
"""

import json
import os
import signal
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from dev.c200.d25 import profile, qualify
from dev.c200.d25.verify import exact
from dev.c200.main_source import author as a
from dev.c200.main_source import author_folder as folder
from dev.c200.main_source import author_host as ah
from dev.c200.native import host, inputs
from dev.c200.native import source as s

# name, fix empty slot, supply host test pattern, select old absent name
CASES = (
    ("stock", False, False, False),
    ("empty_slot", True, False, False),
    ("with_pattern", True, True, False),
    ("xlab_name", True, True, True),
)
CARD_CASES = (("cf_alias", False, True, False), ("cf_xlab", False, True, True))
CARD_BYTES = 128 * 1024 * 1024


def diagnostic(lines, target):
    for line in lines:
        if (
            "pcie-dbi-model requires bootstrap and explicit diagnostic port2 mask4"
            in line
        ):
            return "pcie"
        if "statistics model requires an NZ9RAW1 Bayer input file" in line:
            return "statistics"
        if f"Could not open '{target}': No such file or directory" in line:
            return "missing_main"
    raise s.Stop("未能确认预期的第一处停止原因。")


def sample(proc, runs, target):
    start = time.monotonic()
    port = ah.wait_port(proc, runs)
    first_absence = None
    while proc.poll() is None and time.monotonic() - start < 24:
        doc = ah.loopback(port, "status")
        ms = round((time.monotonic() - start) * 1000)
        exact([doc["seq"], doc["composed_frames"]], [0, 0])
        s.need(doc["state"] in ("starting", "stopped"), "无程序对照出现意外状态。")
        if doc["pid"] is None:
            if first_absence is None:
                first_absence = ms
            if doc["state"] == "stopped":
                reason = diagnostic(ah.loopback(port, "logs")["lines"], target)
                return {
                    "diagnostic": reason,
                    "http": 200,
                    "final_state": "stopped",
                    "first_observed_no_pid_ms": first_absence,
                    "observed_stopped_ms": ms,
                    "starting_without_pid_observed": first_absence < ms,
                    "frames": doc["composed_frames"],
                    "final_pid": None,
                }
        time.sleep(0.08)
    raise s.Stop("空目录验证未正常结束。")


def configure(root, repo, case):
    _, fix, bars, old = case
    fw = root / "firmware"
    fw.mkdir(mode=0o700)
    server = root / "zrui/server.py"
    if fix:
        patch = s.read(s.HERE / "empty-slot.patch", limit=8192)
        exact(s.sha(patch), s.SLOT_PATCH)
        subprocess.run(
            ["/usr/bin/git", "apply", "--whitespace=error-all", "-"],
            input=patch,
            cwd=root,
            env=s.CLEAN,
            check=True,
            capture_output=True,
            timeout=10,
        )
        exact(s.digest(server), s.FIXED_SERVER)
    tool = root / "tools/prepare_firmware.py"
    text = s.read(tool, limit=100000)
    exact(s.sha(text), s.FILES["tools/prepare_firmware.py"])
    prep = s.load(tool, "zr_trace_builder")
    specs = s.inventory(text)
    program = fw / "main-c200.bin"
    target = fw / profile.MAIN_NAME if old else program
    argv = inputs.canonical(prep, specs, fw, program)
    record = fw / "launch.json"
    inputs.private_file(record, json.dumps({"command": argv}).encode())
    if bars:
        pattern = prep.color_bars()
        exact([len(pattern), s.sha(pattern)], [s.BARS_SIZE, s.BARS])
        inputs.private_file(fw / "bars.raw", pattern)
    audit = folder.inspect(root, repo)
    exact(audit["records"]["firmware/launch.json"]["status"], "standard")
    exact(audit["main_identity_verified"], False)
    exact(
        sorted(p.name for p in fw.iterdir()),
        ["bars.raw", "launch.json"] if bars else ["launch.json"],
    )
    return target, s.digest(server), s.digest(record)


def exercise(root, repo, case, board, digest):
    target, server, identity = configure(root, repo, case)
    runs = root / "runs"
    command, env = ah.command(root, board)
    env.update(
        ZRUI_NO_BINARY_COPY="1",
        ZRUI_SCENE="fixture",
        ZRUI_LENS_AF="0",
        ZRUI_PDAF="0",
        ZRUI_EXTRA_ARGS=" ".join(["-S", *host.EXTRA]),
    )
    if case[3]:
        env["ZRUI_FIRMWARE"] = str(target)
    if case in CARD_CASES:
        # Supply an existing sparse file. No disk device, formatting or mount.
        card = root / "isolated-card.raw"
        with card.open("xb") as f:
            f.truncate(CARD_BYTES)
        before = s.digest(card, length=CARD_BYTES)
        command.remove("--no-card")
        command.extend(["--card", str(card)])
        env["PATH"] = "/bin"
    exact(s.digest(board, limit=200_000_000), digest)
    exact(s.digest(root / "firmware/launch.json"), identity)
    s.need(not target.exists() and not target.is_symlink(), "仅接受无程序对照。")
    with subprocess.Popen(
        command,
        cwd=root,
        env=env,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        start_new_session=True,
    ) as proc:
        try:
            result = sample(proc, runs, target)
        finally:
            if proc.poll() is None:
                proc.terminate()
            try:
                proc.communicate(timeout=9)
            except subprocess.TimeoutExpired:
                os.killpg(proc.pid, signal.SIGKILL)
                proc.communicate(timeout=4)
    exact(proc.returncode, 0)
    exact(s.digest(root / "firmware/launch.json"), identity)
    if case in CARD_CASES:
        exact(s.digest(card, length=CARD_BYTES), before)
        result["empty_cf_bytes_unchanged"] = CARD_BYTES
    exact(
        [any(runs.rglob(pattern)) for pattern in ("scanout.ppm", "*.raw")],
        [False, False],
    )
    return result | {
        "case": case[0],
        "server_sha256": server,
        "standard_record": True,
        "test_pattern": case[2],
        "xlab_name_selected": case[3],
        "server_exit": proc.returncode,
    }


def trace(repo, local=qualify.ORDER):
    directory, pins = qualify.read(local, order=True)
    return run_board(repo, directory / "timed", pins["timed"])


def run_board(repo, board, digest, *, card_pair=False):
    """Accept a freshly built or locally qualified board, never a CLI binary path."""
    s.need(
        sys.platform == "darwin" and sys.flags.isolated and sys.dont_write_bytecode,
        "请在 macOS 使用 python3 -I -B。",
    )
    exact(s.digest(board, limit=200_000_000), digest)
    verification = subprocess.run(
        ["/usr/bin/codesign", "--verify", "--strict", board],
        cwd=board.parent,
        env=s.CLEAN,
        capture_output=True,
        check=False,
        timeout=12,
    )
    s.need(
        verification.returncode == 0, "本机 QEMU 未通过 macOS 严格签名核验，停止对照。"
    )
    results = []
    for case in CARD_CASES if card_pair else CASES:
        with tempfile.TemporaryDirectory(prefix="zr-s-", dir="/private/tmp") as temp:
            root = Path(temp)
            ah.export(repo, a.FIRST, root, mac=False)
            results.append(exercise(root, repo, case, board, digest))
    exact(
        [x["diagnostic"] for x in results],
        ["missing_main", "missing_main"]
        if card_pair
        else ["pcie", "statistics", "missing_main", "missing_main"],
    )
    return {
        "schema": "zr-gui-cf-file/1" if card_pair else "zr-gui-to-qemu/1",
        "source": a.FIRST,
        "board_sha256": digest,
        "paused_start_requested": True,
        "camera_files_supplied": False,
        "native_menu_confirmed": False,
        "trials": results,
    }
