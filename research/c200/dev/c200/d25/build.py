"""Rebuild only the public QEMU overlays in disposable macOS build trees."""

import argparse
import json
import os
import shlex
import shutil
import subprocess
import sys
import tarfile
import tempfile
import urllib.request
from pathlib import Path

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from dev.c200.native import source as s

HERE = Path(__file__).resolve().parent
LAB = s.ROOT / "build/checks/zr-d25"
PARENT = "a188b3726b91eab6ae7ea217d0550f62887d10cf"
TAR = "qemu-10.2.4.tar.xz"
TAR_SHA = "821b545b92f165e57dddccac5077d76d4d436a226595b8813ad59306bbfd0746"
PATCH = "e8ff7998079572ec47cc7d3bc963ce2bd69d404c165ab2bafdcfd362010db909"
BOARD = "qemu/nikon-z9-lab.c"
ORIGINAL = "44c8a749da37535a1bf025d49132355b84cda01adca411c1d5518230f22d3471"
GUI_SOURCE = "8a928c14438a8c83a2300d83513505124aee6a61171d63f191e4d037bb33ff06"
BOARDS = {
    "stock": ORIGINAL,
    "nack": "cf700e295c376dd9ec895f6e501ec79cc940e83a126bfbd122d0633a1bda9521",
    "bridge": "d79601de96c3152c4b142ba0731f84ee1688b0b671648382094fe423a5213936",
}
TESTED = {
    "timed": "722be9b76d1533594b150e3f5222d6e29b72f4f24a5d2388883506ec2369b62d",
    "stock": "00d52671a6fe047d0b90f714ad35b2a678024d83989b28a28d0f730ed23a020f",
    "nack": "7185b076fc15b1e2e314d1bf0e4f4b959ab36957afdd600a7e7f6fd6ee402889",
    "bridge": "3b8987ad4aecc93750dda06182715c834916fd1f0214be59b0442ddfe54659df",
}

REBUILT = {
    "timed": "0ae4c83fa2c968c690e822f11c30ea1d94d198ea66365d9854dae325ff711194",
    "stock": "ebae5f791484512e30e2630da2124e06bed5358703fa6b12f1002897dd45808d",
    "nack": "df15c83c157383101ed202ecacfd050dfa43ee4e59a1dd0db95e5ea776523941",
    "bridge": "409ba1c5783b1e9c00a2a27cf495d44d7f172fa5ee3401b9731ef3ea7088aab8",
}


def archive():
    pinned = LAB / TAR
    if not pinned.exists():
        with tempfile.TemporaryDirectory(dir=LAB) as td:
            tmp = Path(td) / TAR
            with (
                urllib.request.urlopen(
                    "https://download.qemu.org/" + TAR, timeout=60
                ) as src,
                tmp.open("xb") as dst,
            ):
                shutil.copyfileobj(src, dst)
            s.need(s.digest(tmp) == TAR_SHA, "上游 QEMU 归档不匹配。")
            os.link(tmp, pinned)
    s.need(s.digest(pinned) == TAR_SHA, "本地 QEMU 归档不匹配。")
    return pinned


def adjust(path, old, new, changes):
    data = s.read(path, limit=1_000_000)
    s.need(s.sha(data) == old, "构建脚本版本不匹配。")
    txt = data.decode()
    for a, b in changes:
        s.need(txt.count(a) == 1, "移植点不唯一。")
        txt = txt.replace(a, b)
    s.need(s.sha(txt.encode()) == new, "构建脚本修订不匹配。")
    path.write_text(txt)


def export(root, gui):
    project, rev = (s.GUI, s.COMMIT) if gui else (s.ROOT.parent / "zr-qemu", PARENT)
    root.mkdir()
    with tempfile.TemporaryFile(dir=root.parent) as stream:
        subprocess.run(
            [
                "/usr/bin/git",
                "--no-replace-objects",
                "-C",
                project,
                "archive",
                rev,
                "COPYING",
                "LICENSES",
                "NOTICE.md",
                "qemu",
                "tools/build.py",
                "tools/build_he_codec.py",
            ],
            env={**s.CLEAN, "GIT_NO_LAZY_FETCH": "1"},
            stdout=stream,
            check=True,
            timeout=40,
        )
        stream.seek(0)
        with tarfile.open(fileobj=stream, mode="r:") as t:
            t.extractall(root, filter="data")
    s.need(
        s.digest(root / BOARD) == (GUI_SOURCE if gui else ORIGINAL),
        "板级源码版本不符。",
    )
    if gui:
        s.need(
            s.digest(root / "tools/build.py")
            == "6d9f13c9667c86a77ae926ef001a4b6d825c7a4b377becf031dd207611fbf488"
            and s.digest(root / "qemu/prepare_source.py")
            == "5cc290513fb317dfaa407ef485a173010f95005104c6a4a77edaee835ccdd965",
            "前端构建脚本版本不匹配。",
        )
        return
    adjust(
        root / "tools/build.py",
        "e1c107171641d5fd51247881570998e7c594c8cd9bc11717985600e9cf221584",
        "65ee25989bb59df531dec924cd5745ed35975fb943b9d751808f8f11574ccffd",
        [
            ("import argparse", "import argparse, sys"),
            ("['python3','-B'", "[sys.executable,'-B'"),
            ("'--disable-debug-info']", "'--disable-debug-info','--disable-cocoa']"),
            (
                "[str(source/'configure'),*options]",
                "[str(source/'configure'),'--python='+sys.executable,*options]",
            ),
        ],
    )
    adjust(
        root / "qemu/prepare_source.py",
        "6f95954a2914a3802008fd031ebc5a749a3b17994b0fa079123e9e8d538f0602",
        "6a60da2a024b588fd03988ba25dbf462b55a03fb9610f04933f4e8364f9d07f1",
        [("'-lstdc++'", "'-lc++'")],
    )


def unified(name):
    # Restore the single context-column space on empty lines of these
    # unified diffs before checking their original wire hashes and applying.
    raw = s.read(HERE / name, limit=8192)
    return b"".join(b" \n" if line == b"\n" else line for line in raw.splitlines(True))


def change(root, kind):
    diff = unified("orientation-nack.diff")
    s.need(s.sha(diff) == PATCH, "姿态模型修订文件不符。")
    subprocess.run(
        ["/usr/bin/git", "apply", "--whitespace=error-all", "-"],
        cwd=root,
        input=diff,
        env=s.CLEAN,
        check=True,
    )
    s.need(s.digest(root / BOARD) == BOARDS[kind], "板级变更结果不符。")


TIMING_PATCH = "f87aac6bf0934025d7c163c487f812e11ef6e57ff33f7a5bef59431dc373d7fc"
TIMED_BOARD = "0a438a161f824474a42bc67b33af1e1df2c6e571bcf57771d39cde07d0510b40"
ORDER_PATCH = "a62d448760a9a7f54c9659da156ca5cf91e9ba530b167d744dabbe2d36916ee9"
ORDER_BOARD = "5420f1d7b7cf3f8bb86f7389ed4b05d57ab1c3863cc9772baf5feffa69136779"


def peer(root):
    if s.digest(root / BOARD) == GUI_SOURCE:
        change(root, "bridge")
    s.need(s.digest(root / BOARD) == BOARDS["bridge"], "控制器构建的基础板型不符。")
    diff = unified("peer-timing.diff")
    s.need(s.sha(diff) == TIMING_PATCH, "机身控制器修订文件不符。")
    subprocess.run(
        ["/usr/bin/git", "apply", "--whitespace=error-all", "-"],
        cwd=root,
        input=diff,
        env=s.CLEAN,
        check=True,
    )
    s.need(s.digest(root / BOARD) == TIMED_BOARD, "机身控制器变更结果不符。")


def order_control(root):
    diff = unified("tx-first.diff")
    s.need(
        s.digest(root / BOARD) == TIMED_BOARD and s.sha(diff) == ORDER_PATCH,
        "机身通信顺序实验版本不符。",
    )
    subprocess.run(
        ["/usr/bin/git", "apply", "--whitespace=error-all", "-"],
        cwd=root,
        input=diff,
        env=s.CLEAN,
        check=True,
    )
    s.need(s.digest(root / BOARD) == ORDER_BOARD, "机身通信顺序模型不符。")


def trim_rom_sources(root, gui):
    # The upstream tarball also contains large unrelated PC/board ROM
    # source trees. The AArch64 target has no such build dependencies.
    entry = "        def source_filter(member, destination):"
    adjust(
        root / "tools/build.py",
        "6d9f13c9667c86a77ae926ef001a4b6d825c7a4b377becf031dd207611fbf488"
        if gui
        else "65ee25989bb59df531dec924cd5745ed35975fb943b9d751808f8f11574ccffd",
        "cf5c63133857faf19dbcd499b584a489a9db9164fcfc9862373ec8c2a8e2870e"
        if gui
        else "a555cd5a9e1de75b023b3e26d282eee9225898a3f6cd34d5189b69b162822c91",
        [
            (
                entry,
                entry
                + '\n            if member.name.startswith(f"qemu-{VERSION}/roms/"):\n                return None',
            )
        ],
    )


def build_environment(td, *, order):
    """Keep disposable directory names out of the public order-test build."""
    env = {
        **os.environ,
        "LC_ALL": "C",
        "PYTHONDONTWRITEBYTECODE": "1",
        "TMPDIR": str(td),
    }
    if order:
        # Map the resolved top-level work path. Both the QEMU sources and the
        # generated C files live here, under different subdirectories.
        flag = shlex.quote(f"-ffile-prefix-map={Path(td).resolve()}=.")
        for key in ("CFLAGS", "CXXFLAGS", "OBJCFLAGS", "OBJCXXFLAGS"):
            env[key] = " ".join(filter(None, (env.get(key), flag)))
        # QEMU's Python generators emit C statements in set iteration order.
        # This environment only applies to the trusted build subprocesses.
        env["PYTHONHASHSEED"] = "1"
        # Commit timestamp for the pinned public zr-gui input.
        env["SOURCE_DATE_EPOCH"] = "1797338828"
    return env


def build_report(evidence, *, order):
    # TESTED["timed"] predates the independent TX-first option. Comparing
    # against that binary would report a mismatch even on an exact rebuild.
    if order:
        return {"builds": evidence, "order_source_sha256": ORDER_BOARD}
    return {
        "builds": evidence,
        "same_as_tested": all(value == TESTED[k] for k, value in evidence.items()),
    }


def build(output, *, timed=False, suite=False, order=False):
    s.need(not order or (timed and not suite), "通信顺序对照需独立编译。")
    s.need(
        sys.platform == "darwin" and sys.version_info >= (3, 12),
        "请使用 macOS 和 Python 3.12 以上环境。",
    )
    LAB.mkdir(parents=True, exist_ok=True)
    s.need(
        output.parent == LAB and not output.exists() and not output.is_symlink(),
        "输出目录已存在，保留现有构建。",
    )
    tar = archive()
    evidence = {}
    with tempfile.TemporaryDirectory(prefix="rebuild-", dir=LAB) as t:
        tmp = Path(t)
        result = tmp / "artifacts"
        result.mkdir(mode=0o700)
        for gui, kinds in (
            [(True, ("timed",))]
            if timed
            else [
                (False, ("stock", "nack")),
                (True, ("bridge", "timed") if suite else ("bridge",)),
            ]
        ):
            with tempfile.TemporaryDirectory(dir=tmp) as td:
                root = Path(td) / "src"
                work = Path(td) / "work"
                export(root, gui)
                if timed or suite:
                    trim_rom_sources(root, gui)
                for kind in kinds:
                    if kind == "timed":
                        peer(root)
                        if order:
                            order_control(root)
                    elif kind != "stock":
                        change(root, kind)
                    print("编译", kind, flush=True)
                    subprocess.run(
                        [
                            sys.executable,
                            "-B",
                            root / "tools/build.py",
                            "--work-dir",
                            work,
                            "--archive",
                            tar,
                            "--jobs",
                            "4",
                        ],
                        env=build_environment(td, order=order),
                        check=True,
                    )
                    receipt = json.loads(
                        (root / ".local/build-manifest.json").read_text()
                    )
                    binary = work / "build/qemu-system-aarch64"
                    s.need(
                        receipt["compiled_sources"]["nikon-z9-lab.c"]
                        == (
                            ORDER_BOARD
                            if order
                            else TIMED_BOARD
                            if kind == "timed"
                            else BOARDS[kind]
                        )
                        and receipt["upstream_archive_sha256"] == TAR_SHA
                        and receipt["binary_sha256"] == s.digest(binary),
                        "编译来源匹配失败。",
                    )
                    shutil.copy(binary, result / kind)
                    evidence[kind] = s.digest(result / kind)
        (result / "identities.json").write_text(json.dumps(evidence, indent=2) + "\n")
        result.rename(output)
    print(json.dumps(build_report(evidence, order=order)))
    return evidence


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--compare", action="store_true", help="独立重编，保留主构建。")
    parser.add_argument(
        "--timed", action="store_true", help="仅重编带旧时序选项的新控制器。"
    )
    args = parser.parse_args()
    target = (
        ("timed-rebuild" if args.compare else "timed")
        if args.timed
        else ("rebuild" if args.compare else "artifacts")
    )
    build(LAB / target, timed=args.timed)
