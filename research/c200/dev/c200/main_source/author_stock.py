"""Build a disposable, unmodified zr-gui board and check the missing-file chain.

Only a pinned QEMU source tarball and public host source are accepted.
The build and each negative control have separate temporary roots.
"""

import io
import json
import shutil
import subprocess
import sys
import tarfile
import tempfile
from pathlib import Path

from dev.c200.d25 import build
from dev.c200.d25.verify import encode, exact, read
from dev.c200.main_source import author as a
from dev.c200.main_source import author_trace
from dev.c200.native import source as s

PIN = "1ebe805d2cd6679f0fbb2bbfe3d991c696c2a3252e2297836fb651e7f5953e39"
COMPILED = "f0caa7ff607342b4997bc114a224669f00ef807c5f2f8f711f62fd127a18bda0"
PATHS = (
    "COPYING",
    "LICENSES",
    "NOTICE.md",
    "qemu",
    "tools/build.py",
    "tools/build_he_codec.py",
)


def sources(repo, revision, destination=None):
    s.need(revision in a.VERSIONS, "只允许两份公开修订。")
    data = a.git(repo, "archive", "--format=tar", revision, *PATHS)
    with tarfile.open(fileobj=io.BytesIO(data), mode="r:") as src:
        members = list(src)
        s.need(
            all(m.isfile() or m.isdir() for m in members)
            and len({m.name for m in members}) == len(members),
            "原版项目归档异常。",
        )
        digests = {
            m.name: s.sha(src.extractfile(m).read()) for m in members if m.isfile()
        }
        exact(len(digests), 97)
        exact(s.sha(json.dumps(digests, sort_keys=True).encode()), PIN)
        exact(digests[build.BOARD], build.GUI_SOURCE)
        if destination is not None:
            src.extractall(destination, filter="data")
    return digests


def check_compiled(work, hashes, receipt):
    arm = work / "qemu-10.2.4/hw/arm"
    compiled = {
        f.name: s.digest(f) for f in arm.glob("nikon-*") if f.suffix in (".c", ".h")
    }
    exact(len(compiled), 47)
    exact(compiled, {name: hashes["qemu/" + name] for name in compiled})
    exact(compiled, receipt["compiled_sources"])
    exact(s.sha(encode(compiled)), COMPILED)


def compile_board(repo, archive, root):
    exact(s.digest(archive, length=141_137_724), build.TAR_SHA)
    src = root / "src"
    src.mkdir(mode=0o700)
    hashes = sources(repo, a.FIRST, src)
    exact(sources(repo, s.COMMIT), hashes)
    work = root / "work"
    # Path normalization and deterministic Python iteration only. Do not
    # change any source, configuration flag, board code or host build script.
    env = {
        **s.CLEAN,
        "PATH": "/opt/homebrew/bin:/usr/bin:/bin:/usr/sbin:/sbin",
        "HOME": str(root),
        "TMPDIR": str(root),
        "PYTHONDONTWRITEBYTECODE": "1",
        "PYTHONHASHSEED": "1",
        "SOURCE_DATE_EPOCH": "1797338476",
    }
    for key in ("CFLAGS", "CXXFLAGS", "OBJCFLAGS", "OBJCXXFLAGS"):
        env[key] = f"-ffile-prefix-map={root}=."
    result = subprocess.run(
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
    s.need(result.returncode == 0, "未完成原版 QEMU 主机构建。请检查开发工具和依赖。")
    try:
        receipt = read(src / ".local", "build-manifest.json")
    except (OSError, ValueError) as exc:
        raise s.Stop("构建清单不可用，停止核对。") from exc
    binary = work / "build/qemu-system-aarch64"
    exact(receipt["upstream_archive_sha256"], build.TAR_SHA)
    exact(receipt["compiled_sources"][Path(build.BOARD).name], build.GUI_SOURCE)
    check_compiled(work, hashes, receipt)
    exact(receipt["binary_sha256"], s.digest(binary, limit=200_000_000))
    exact({key: s.digest(src / key) for key in hashes}, hashes)
    return binary, {
        "revisions": list(a.VERSIONS),
        "source_files": len(hashes),
        "source_inventory_sha256": PIN,
        "sources_unchanged": True,
        "qemu_archive_sha256": build.TAR_SHA,
        "compiled_board_sha256": build.GUI_SOURCE,
        "compiled_inventory_sha256": s.sha(encode(receipt["compiled_sources"])),
        "binary_sha256": receipt["binary_sha256"],
    }


def signature(binary, *, strict):
    argv = ["/usr/bin/codesign", "--verify"]
    if strict:
        argv.append("--strict")
    return subprocess.run(
        [*argv, binary],
        cwd=binary.parent,
        env=s.CLEAN,
        stdin=subprocess.DEVNULL,
        capture_output=True,
        check=False,
        timeout=12,
    )


def installed(binary, root, digest):
    """Use the same independent file installation as d25.build and d25.qualify.

    Verify the source signature and both file digests. A strict check of the
    installed Mach-O is mandatory before launch. Do not sign or edit the source.
    """
    exact(s.digest(binary, limit=200_000_000), digest)
    normal = signature(binary, strict=False)
    s.need(normal.returncode == 0, "新编译的 QEMU 签名验证失败。")
    strict = signature(binary, strict=True)
    extra = (
        b"resource fork, Finder information, or similar detritus not allowed"
        in strict.stderr
    )
    s.need(
        (strict.returncode == 0 and not extra) or (strict.returncode == 1 and extra),
        "原版构建有未识别的签名异常。",
    )
    destination = root / "installed"
    destination.mkdir(mode=0o700)
    copied = destination / "qemu-system-aarch64"
    shutil.copy(binary, copied)
    copied.chmod(0o500)
    for path in (binary, copied):
        exact(s.digest(path, limit=200_000_000), digest)
    verified = signature(copied, strict=True)
    s.need(verified.returncode == 0, "新安装的 QEMU 严格签名验证失败。")
    return copied, {
        "original_verification_exit": normal.returncode,
        "original_strict_exit": strict.returncode,
        "original_resource_diagnostic": extra,
        "installed_strict_exit": verified.returncode,
        "installed_bytes_identical": True,
    }


def pristine(repo, archive):
    s.need(
        sys.platform == "darwin"
        and sys.version_info >= (3, 12)
        and sys.flags.isolated
        and sys.dont_write_bytecode,
        "请在 macOS 上使用 python3.12 -I -B。",
    )
    with tempfile.TemporaryDirectory(prefix="zr-orig-", dir="/private/tmp") as t:
        binary, details = compile_board(repo, archive.absolute(), Path(t))
        executable, checks = installed(binary, Path(t), details["binary_sha256"])
        trace = author_trace.run_board(repo, executable, details["binary_sha256"])
        cards = author_trace.run_board(
            repo, executable, details["binary_sha256"], card_pair=True
        )
        return {
            "schema": "zr-gui-pristine/1",
            "build": details,
            "installation": checks,
            "virtual_cf": cards,
            "trace": trace,
            "native_menu_confirmed": False,
        }
