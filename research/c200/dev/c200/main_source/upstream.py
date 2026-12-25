"""Run only the firmware-free controls. All source revisions are fixed."""

import argparse
import io
import json
import shutil
import subprocess
import sys
import tarfile
import tempfile
from pathlib import Path

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from dev.c200.before import board
from dev.c200.d25 import build
from dev.c200.d25.verify import exact, read
from dev.c200.main_source import author as a
from dev.c200.main_source import author_stock as stock
from dev.c200.main_source import upstream_host as host
from dev.c200.main_source import upstream_peer as peer
from dev.c200.native import inputs
from dev.c200.native import source as s

NEW_TAG = board.TAG + "-receipt"


def linux(repo, *, legacy):
    tag = board.TAG if legacy else NEW_TAG
    (identity,) = json.loads(board.run(["docker", "image", "inspect", tag]))
    exact(
        [
            identity["Architecture"],
            identity["Config"]["Labels"]["org.opencontainers.image.revision"],
        ],
        ["arm64", a.PARENT],
    )
    mode = "legacy" if legacy else "linux"
    data = board.run(
        [
            "docker",
            "run",
            "--rm",
            "--pull=never",
            "-i",
            "--read-only",
            "--network",
            "none",
            "--cap-drop=ALL",
            "--security-opt=no-new-privileges",
            "--pids-limit=104",
            "--memory=1408m",
            "--tmpfs",
            "/tmp:rw,noexec,size=256m",
            "--user",
            "1000:1000",
            "--entrypoint",
            "python3",
            identity["Id"],
            "-I",
            "-B",
            "-",
            mode,
            peer.model(repo),
        ],
        input=s.read(Path(host.__file__), limit=32_768),
    )
    report = json.loads(data, object_pairs_hook=inputs.unique)
    exact(report["manifest_path_live"], not legacy)
    return report


def export(src):
    # Same three build-host choices as d25: the invoking Python, no Cocoa
    # display, and libc++ linkage. No changes to the upstream board.
    repo = s.ROOT.parent / "zr-qemu"
    build.export(src, False)
    data = a.git(
        repo,
        "archive",
        "--format=tar",
        a.PARENT,
        "tools/run_zr.py",
        "tools/make_cmos.py",
        "tools/zr",
    )
    with tarfile.open(fileobj=io.BytesIO(data), mode="r:") as source:
        s.need(all(m.isdir() or m.isfile() for m in source), "意外的源文件类型。")
        source.extractall(src, filter="data")
    host.checked_tools(src)
    exact(s.digest(src / build.BOARD), build.ORIGINAL)


def compile_host(root, archive):
    src, work = root / "src", root / "work"
    export(src)
    env = dict(
        s.CLEAN,
        PATH="/opt/homebrew/bin:/usr/bin:/bin:/usr/sbin:/sbin",
        HOME=str(root),
        TMPDIR=str(root),
        PYTHONDONTWRITEBYTECODE="1",
        PYTHONHASHSEED="1",
        SOURCE_DATE_EPOCH="1792721612",
    )
    for key in ("CFLAGS", "CXXFLAGS", "OBJCFLAGS", "OBJCXXFLAGS"):
        env[key] = f"-ffile-prefix-map={root}=."
    built = subprocess.run(
        [
            sys.executable,
            "-B",
            src / "tools/build.py",
            "--work-dir",
            work,
            "--archive",
            archive,
            "--jobs",
            "4",
        ],
        cwd=src,
        env=env,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        timeout=1800,
        check=False,
    )
    s.need(built.returncode == 0, "上游模拟器构建失败，请核对依赖和磁盘空间。")
    return src


def macos(repo, archive):
    s.need(
        sys.platform == "darwin" and sys.version_info >= (3, 12),
        "本试验使用 macOS 和 Python 3.12。",
    )
    exact(s.digest(archive, length=141_137_724), build.TAR_SHA)
    s.need(
        shutil.disk_usage("/private/tmp").free >= 2_000_000_000, "临时构建空间不足。"
    )
    with tempfile.TemporaryDirectory(prefix="zr-orig-", dir="/private/tmp") as tmp:
        root = Path(tmp)
        src = compile_host(root, archive.resolve())
        receipt = read(src / ".local", "build-manifest.json")
        exact(receipt["upstream_archive_sha256"], build.TAR_SHA)
        exact(receipt["compiled_sources"]["nikon-z9-lab.c"], build.ORIGINAL)
        digest = receipt["binary_sha256"]
        binary = root / "work/build/qemu-system-aarch64"
        exact(receipt["binary"], str(binary))
        executable, signed = stock.installed(binary, root, digest)
        controls = host.run(src, executable, peer.model(repo))
        observations = peer.replay(repo, executable, digest)
        exact(s.digest(src / build.BOARD), build.ORIGINAL)
        exact(controls["binary_sha256"], observations["binary_sha256"])
        return {
            "schema": "zr-upstream-macos/1",
            "revision": a.PARENT,
            "qemu_source": build.TAR_SHA,
            "board": build.ORIGINAL,
            "signature": signed,
            "runner": controls,
            "historical_peer": observations,
        }


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument(
        "--xlab",
        type=Path,
        required=True,
        help="local Git repository with the historical ZR-XLAB commit",
    )
    mode = p.add_mutually_exclusive_group(required=True)
    mode.add_argument("--linux", action="store_true")
    mode.add_argument(
        "--legacy",
        action="store_true",
        help="old Docker package, independent failure control only",
    )
    mode.add_argument("--macos", type=Path, metavar="QEMU_SOURCE_TAR_XZ")
    args = p.parse_args()
    s.need(sys.flags.isolated and sys.dont_write_bytecode, "请使用 Python 3.12 -I -B。")
    result = (
        macos(args.xlab, args.macos)
        if args.macos
        else linux(args.xlab, legacy=args.legacy)
    )
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
