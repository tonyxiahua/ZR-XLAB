"""Run only the historical, firmware-free upstream host suite on macOS."""

import io
import json
import subprocess
import sys
import tarfile
import tempfile
from pathlib import Path

from dev.c200.authors import history as h
from dev.c200.native import source as s

TREE = "e72da35725f659f5248773855ca6124e290fae85cf25cc20ec8dba705a12a11e"
PASS = ("lossless14", "indexed overlay", "actual scanout", "source syntax")


def unpack(raw, root):
    s.need(len(raw) < 3_000_000, "上游自测包超出预期大小。")
    with tarfile.open(fileobj=io.BytesIO(raw), mode="r:") as bundle:
        files = {}
        for item in bundle.getmembers():
            if item.isdir():
                continue
            name = Path(item.name)
            s.need(
                item.isreg()
                and not name.is_absolute()
                and ".." not in name.parts
                and str(name) == item.name
                and item.name not in files
                and 0 <= item.size < 1_000_000,
                "自测源码包内容无效。",
            )
            files[item.name] = s.sha(bundle.extractfile(item).read())
        digest = s.sha(
            json.dumps(files, sort_keys=True, separators=(",", ":")).encode()
        )
        s.need(len(files) == 76 and digest == TREE, "上游自测文件集与历史版本不一致。")
        for name, pin in files.items():
            dest = root / name
            dest.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
            with dest.open("xb") as f:
                f.write(bundle.extractfile(name).read())
            s.need(s.digest(dest) == pin, "自测文件复核失败。")


def sandbox(root):
    """For the pinned tests in a fresh system temp directory only."""
    tmp = str(root)
    s.need(
        root.parent == Path("/private/tmp")
        and root.name.startswith("zr-host-")
        and root.name.replace("-", "").replace("_", "").isalnum()
        and root.is_dir()
        and not root.is_symlink(),
        "上游自测工作区不匹配。",
    )
    dev = Path("/Applications/Xcode.app/Contents/Developer")
    cc = dev / "Toolchains/XcodeDefault.xctoolchain/usr/bin"
    sdk = dev / "Platforms/MacOSX.platform/Developer/SDKs/MacOSX.sdk"
    s.need((cc / "cc").exists() and sdk.is_dir(), "缺少 Xcode 工具链。")
    policy = f"""(version 1)
(allow default)
(deny network*)
(deny file-write*)
(allow file-write* (subpath "{tmp}") (literal "/dev/null"))
(deny file-read* (subpath "/Users") (subpath "/Volumes") (subpath "/private/var/folders") (subpath "/private/tmp"))
(allow file-read* (subpath "{tmp}"))"""
    env = {
        "SDKROOT": str(sdk),
        "PATH": f"{cc}:/usr/bin:/bin:/usr/sbin:/sbin",
        "LC_ALL": "C",
        "HOME": tmp,
        "TMPDIR": tmp,
        "CLANG_MODULE_CACHE_PATH": tmp,
        "PYTHONDONTWRITEBYTECODE": "1",
        "PYTHONNOUSERSITE": "1",
        "PYTHONHASHSEED": "0",
    }
    command = [
        "/usr/bin/sandbox-exec",
        "-p",
        policy,
        Path(sys.executable).resolve(),
        "-sB",
    ]
    return command, env


def check():
    s.need(
        sys.platform == "darwin" and sys.version_info >= (3, 12),
        "使用本机 macOS 和 Python 3.12 或更新版本。",
    )
    archive = h.git(h.Z8, "archive", "--format=tar", h.Z8_OLD)
    with tempfile.TemporaryDirectory(prefix="zr-host-", dir="/private/tmp") as tmp:
        root = Path(tmp)
        unpack(archive, root)
        command, env = sandbox(root)
        # The first call uses a text file, a nonexistent emulator and no RAW.
        # Verify that identity checking comes before any device simulation.
        target = root / "never-created"
        negative = subprocess.run(
            [
                *command,
                "tools/run.py",
                "--check-only",
                "--firmware",
                "tests/run.py",
                "--qemu",
                "missing-qemu",
                "--raw",
                "missing-raw",
                "--output",
                target,
            ],
            cwd=root,
            env=env,
            stdin=subprocess.DEVNULL,
            capture_output=True,
            timeout=12,
            check=False,
        )
        s.need(
            negative.returncode == 1
            and b"ValueError: Expected original Z8 C3.11 MAIN" in negative.stderr
            and not target.exists(),
            "Z8 的输入身份对照没有按预期停止。",
        )
        proc = subprocess.run(
            [*command, "tests/run.py"],
            cwd=root,
            env=env,
            stdin=subprocess.DEVNULL,
            capture_output=True,
            timeout=90,
            check=False,
        )
        stdout = proc.stdout.decode().splitlines()
        s.need(
            proc.returncode == 0
            and all(
                any(row.startswith("PASS " + group) for row in stdout) for group in PASS
            )
            and b"error:" not in proc.stderr.lower()
            and b"Z8_TIMED_SINGLE" in proc.stderr,
            "Z8 历史主机自测未通过。",
        )
        return {
            "nonfirmware_control": {
                "rejected_before_qemu": True,
                "output_created": target.exists(),
                "exit": negative.returncode,
            },
            "revision": h.Z8_OLD,
            "tree_digest": TREE,
            "files": 76,
            "entry": "tests/run.py",
            "network": False,
            "pass_groups": list(PASS),
            "exit": proc.returncode,
            "camera_guest": False,
        }
