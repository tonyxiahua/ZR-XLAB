"""Rebuild the public Mac window and observe the unconfigured GUI service.

No camera inputs, GUI actions, device connections or app installations.
The three historical illustrations are an entirely separate control.
"""

import http.client
import json
import re
import struct
import subprocess
import sys
import tempfile
import time
from contextlib import closing
from itertools import product
from pathlib import Path

from dev.c200.d25.verify import exact
from dev.c200.main_source import author as a
from dev.c200.native import source as s

WINDOW = {
    "Contents/MacOS/ZR",
    "Contents/Info.plist",
    "Contents/Resources/en.lproj/InfoPlist.strings",
    "Contents/Resources/AppIcon.icns",
}


def environment(root):
    return {
        **s.CLEAN,
        "HOME": str(root),
        "TMPDIR": str(root / "tmp") + "/",
        "PATH": "/usr/bin:/bin:/usr/sbin:/sbin",
    }


def export(repo, revision, root, *, mac):
    (root / "tmp").mkdir(mode=0o700)
    for name in a.FILES:
        if (
            name.startswith(("docs/", "tests/"))
            or name.startswith("zrui/macos/") != mac
        ):
            continue
        dest = root / name
        dest.parent.mkdir(mode=0o700, exist_ok=True, parents=True)
        with dest.open("xb") as f:
            f.write(a.raw(repo, revision, name))


def bundle(root):
    subprocess.run(
        ["/bin/bash", "zrui/macos/build.sh"],
        cwd=root,
        env=environment(root),
        capture_output=True,
        stdin=subprocess.DEVNULL,
        check=True,
        timeout=180,
    )
    app = root / "zrui/build/ZR.app"
    files = {}
    for item in app.rglob("*"):
        s.need(not item.is_symlink(), "原版窗口包含未登记的链接。")
        if not item.is_dir():
            files[str(item.relative_to(app))] = s.size(item)
    exact(sorted(files), sorted(WINDOW))
    check = subprocess.run(
        ["/usr/bin/codesign", "--verify", "--strict", app],
        check=False,
        cwd=root,
        env=environment(root),
        capture_output=True,
        timeout=20,
    )
    return {
        "file_bytes": files,
        "total_bytes": sum(files.values()),
        "files_at_main_size": sum(n == s.MAIN_SIZE for n in files.values()),
        "strict_verification_exit": check.returncode,
        "resource_signature_diagnostic": b"code has no resources but signature indicates"
        in check.stderr,
        "app_launched": False,
    }


def server_metadata(runs, pid):
    rec = json.loads(s.read(runs / "server.json", limit=16384))
    exact(rec["pid"], pid)
    exact(rec["record"], str(runs.parent / "firmware/launch.json"))
    match = re.fullmatch(r"http://127\.0\.0\.1:([0-9]{1,5})", rec["url"])
    s.need(match and 0 < int(match[1]) <= 65535, "只允许隔离的本机入口。")
    return int(match[1])


def loopback(port, endpoint):
    s.need(endpoint in ("status", "logs"), "只允许读取服务状态。")
    with closing(http.client.HTTPConnection("127.0.0.1", port, timeout=4)) as conn:
        conn.request("GET", "/api/" + endpoint)
        res = conn.getresponse()
        exact(res.status, 200)
        return json.loads(res.read(65536))


def wait_port(proc, runs):
    # Upstream creates this file and writes it in place. Wait for two
    # consistent observations before opening it with the strict reader.
    deadline = time.monotonic() + 10
    previous = None
    while proc.poll() is None and time.monotonic() < deadline:
        try:
            current = (runs / "server.json").lstat()
            token = s.identity(current)
            if current.st_size and previous == token:
                return server_metadata(runs, proc.pid)
            previous = token
        except (FileNotFoundError, json.JSONDecodeError):
            previous = None
        time.sleep(0.03)
    raise s.Stop("原版服务未在时限内返回状态。")


def status(proc, runs):
    doc = loopback(wait_port(proc, runs), "status")
    fields = {
        "state": "off",
        "pid": None,
        "seq": 0,
        "composed_frames": 0,
        "uptime_s": 0,
        "width": 1280,
        "height": 800,
        "run_id": "",
    }
    summary = {k: doc[k] for k in fields}
    exact(summary, fields)
    return {"http": 200, **summary}


def command(root, binary):
    argv = [
        sys.executable,
        "-I",
        "-B",
        "zrui/server.py",
        "--host",
        "127.0.0.1",
        "--port",
        "0",
        "--mode",
        "photo",
        "--no-card",
        "--japanese",
        "--no-lens",
        "--runs-dir",
        str(root / "runs"),
        "--binary",
        str(binary),
    ]
    options = {
        **environment(root),
        "ZRUI_SD_CARD": "0",
        "ZRUI_PHOTO_NO_STANDBY": "0",
        "ZRUI_KEEP_STANDBY": "1",
    }
    return argv, options


def service(root, passive):
    runs = root / "runs"
    s.need(
        not (root / "firmware").exists() and not runs.exists(), "只接收空白测试环境。"
    )
    # The empty-install control must also work without a QEMU installation.
    known = s.binary_ok()
    argv, options = command(root, s.BIN if known else root / "absent-qemu")
    if passive:
        argv.append("--no-start")
    with subprocess.Popen(
        argv,
        cwd=root,
        env=options,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    ) as proc:
        try:
            observed = None
            if passive:
                observed = status(proc, runs)
                proc.terminate()
            _, stderr = proc.communicate(timeout=12)
        finally:
            if proc.poll() is None:
                proc.kill()
                proc.communicate(timeout=5)
    exact(proc.returncode, 0 if passive else 1)
    server_metadata(runs, proc.pid)
    missing = (
        b"FileNotFoundError: No camera firmware set up" in stderr
        and b"/firmware/launch.json is missing" in stderr
    )
    exact(missing, not passive)
    return {
        "qemu_on_disk_verified": known,
        "exit": proc.returncode,
        "server_record_written": True,
        "missing_launch_error": missing,
        "launch_record_written": (root / "firmware/launch.json").exists(),
        "screenshot_directory": any(runs.glob("*/screenshots")),
        "guest_artifacts": {
            name: any(runs.rglob(name))
            for name in ("qmp.sock", "serial.log", "scanout.ppm")
        },
        "status": observed,
    }


def host(repo):
    s.need(
        sys.platform == "darwin" and sys.flags.isolated and sys.dont_write_bytecode,
        "请在 macOS 使用 python3 -I -B。",
    )
    rows = []
    for revision in a.VERSIONS:
        row = {"revision": revision}
        for mode in ("window", "auto", "passive"):
            with tempfile.TemporaryDirectory(
                prefix="zr-ui-", dir="/private/tmp"
            ) as temp:
                root = Path(temp)
                export(repo, revision, root, mac=mode == "window")
                row[mode] = (
                    bundle(root)
                    if mode == "window"
                    else service(root, mode == "passive")
                )
        rows.append(row)
    return {
        "schema": "zr-gui-empty-install/1",
        "snapshots": rows,
        "camera_inputs_supplied": False,
        "native_menu_confirmed": False,
    }


def png_time_chunk(data):
    exact(data[:8].hex(), "89504e470d0a1a0a")
    exact(struct.unpack_from(">II", data, 16), (1600, 955))
    i = 8
    while i + 12 <= len(data):
        length, kind = struct.unpack_from(">I4s", data, i)
        i += 12 + length
        s.need(i <= len(data), "插图数据不完整。")
        if kind == b"tIME":
            return True
        if kind == b"IEND":
            return False
    raise s.Stop("插图未结束。")


def screens(repo):
    from dev.c200.native import references

    s.need(sys.flags.isolated and sys.dont_write_bytecode, "请使用 python3 -I -B。")
    with tempfile.TemporaryDirectory(prefix="zr-images-", dir="/tmp") as temp:
        path = Path(temp) / "ai_control.py"
        path.write_bytes(a.raw(repo, a.FIRST, "zrui/ai_control.py"))
        exact(
            s.sha(path.read_bytes()), s.sha(a.raw(repo, s.COMMIT, "zrui/ai_control.py"))
        )
        reader = s.load(path, "zr_gui_screenshot_reader")
        pictures = {}
        for label, expected in references.ZR.items():
            src = f"docs/images/{label}.png"
            data = a.raw(repo, a.FIRST, src)
            exact(s.sha(data), s.sha(a.raw(repo, s.COMMIT, src)))
            trials = {}
            for delta in product(range(-2, 3), repeat=2):
                rgb = references.pixels(data, expected, delta)
                trials[delta] = (reader.menu_state(rgb), reader.is_recording(rgb))
            menu, rec = trials[(0, 0)]
            pictures[label] = {
                "sha256": s.sha(data),
                "bytes": len(data),
                "png_time_chunk": png_time_chunk(data),
                "center_menu": menu,
                "center_recording": rec,
                "sample_positions": len(trials),
                "menu_matches_center": sum(m == menu for m, _ in trials.values()),
                "recording_matches_center": sum(r == rec for _, r in trials.values()),
            }
        return {
            "schema": "zr-gui-readme-images/1",
            "public_snapshots": list(a.VERSIONS),
            "pictures": pictures,
            "native_menu_confirmed": False,
            "capture_date_established": False,
            "firmware_version_established": False,
        }
