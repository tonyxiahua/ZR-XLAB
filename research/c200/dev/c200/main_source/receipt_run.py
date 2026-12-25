"""Build and run the historical QemuSession test, never the camera application."""

import argparse
import ast
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from dev.c200.before import board
from dev.c200.d25 import build, profile
from dev.c200.d25.verify import encode, exact, read
from dev.c200.main_source import author as a
from dev.c200.main_source import author_stock as stock
from dev.c200.main_source import paired, span, upstream
from dev.c200.main_source import receipt_probe as child
from dev.c200.main_source import upstream_peer as peer
from dev.c200.native import inputs
from dev.c200.native import source as s
from dev.c200.resources import lineage as ref


def fixed(repo, name):
    s.need(
        name in {ref.HUD, ref.NOTE, ref.TABLE, ref.INPUTS, ref.EARLY},
        "只核对固定文档及资源定义。",
    )
    data = a.git(repo, "cat-file", "blob", a.XLAB + ":" + name)
    exact(s.sha(data), ref.PINS[name])
    return data.decode()


def board_source(project):
    data = a.git(project, "cat-file", "blob", a.PARENT + ":" + build.BOARD)
    exact(s.sha(data), build.ORIGINAL)
    return data


def declarations(repo):
    source = peer.source(repo, ref.SESSION)
    ui = peer.source(repo, ref.UI).decode()
    exact(sorted(ast.literal_eval(ref.declaration(ui, "UI_ROM_IDS"))), profile.UI)
    exact(s.sha(peer.model(repo).encode()), child.MODEL)
    table = ref.declaration(fixed(repo, ref.TABLE), "C200_RESOURCES")
    banks = []
    for node in table.elts:
        s.need(
            isinstance(node, ast.Call) and node.func.id == "ResourceSpec",
            "旧资源表类型发生变化。",
        )
        key, _, _, addr, length = map(ast.literal_eval, node.args[:5])
        if key in profile.UI:
            banks.append([key, addr, length])
    banks.sort()
    exact(len(table.elts), 12)
    exact(child.canonical(banks), child.TABLE)
    exact(profile.UI, child.UI)
    exact(child.ENTRY, 0x40160000)
    exact(child.SESSION, s.sha(source))
    exact([child.SIZE, child.PROGRAMS], [s.MAIN_SIZE, paired.KERNEL])
    return source.decode(), banks


def packet(repo, project):
    source, banks = declarations(repo)
    board_data = board_source(project)
    for anchor in (
        f"memory_region_add_subregion(mem, {hex(child.BASE)}, &s->image_ram);",
        f"load_image_targphys(machine->kernel_filename, {hex(child.ENTRY)},",
    ):
        exact(board_data.count(anchor.encode()), 1)
    with tempfile.TemporaryDirectory(prefix="zr-count-") as tmp:
        code = span.header(
            Path(tmp), slot_offset=banks[0][1] - child.ENTRY, upstream_board=board_data
        )
    data = {"session": source, "header": code.hex(), "banks": banks}
    child.inputs(data)
    s.need(len(encode(data)) < 65536, "测试输入包超出预期。")
    return data


def linux(data):
    (identity,) = json.loads(
        board.run(["docker", "image", "inspect", upstream.NEW_TAG])
    )
    exact(
        [
            identity["Architecture"],
            identity["Config"]["Labels"]["org.opencontainers.image.revision"],
        ],
        ["arm64", a.PARENT],
    )
    program = s.read(Path(child.__file__), limit=32768).decode()
    output = board.run(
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
            "--memory=1536m",
            "--tmpfs",
            "/tmp:rw,noexec,size=320m",
            "--user",
            "1000:1000",
            "--entrypoint",
            "python3",
            identity["Id"],
            "-I",
            "-B",
            "-c",
            program,
        ],
        input=encode(data),
    )
    result = json.loads(output, object_pairs_hook=inputs.unique)
    exact([result["system"], result["binary_sha256"]], ["linux", child.LINUX])
    return result


def macos(data, archive):
    s.need(
        sys.platform == "darwin" and sys.version_info >= (3, 12),
        "重编需要 macOS 及 Python 3.12 或更新版本。",
    )
    exact(s.digest(archive, length=141_137_724), build.TAR_SHA)
    s.need(
        shutil.disk_usage("/private/tmp").free >= 2_000_000_000, "临时构建空间不足。"
    )
    with tempfile.TemporaryDirectory(dir="/private/tmp", prefix="zrs-build-") as tmp:
        root = Path(tmp)
        src = upstream.compile_host(root, archive.resolve())
        manifest = read(src / ".local", "build-manifest.json")
        binary = root / "work/build/qemu-system-aarch64"
        exact(
            [
                manifest["upstream_archive_sha256"],
                manifest["compiled_sources"]["nikon-z9-lab.c"],
                manifest["binary"],
            ],
            [build.TAR_SHA, build.ORIGINAL, str(binary)],
        )
        pin = manifest["binary_sha256"]
        local, checks = stock.installed(binary, root, pin)
        exact(checks["installed_strict_exit"], 0)
        report = child.execute(data, local, pin, "/private/tmp")
        exact(s.digest(src / build.BOARD), build.ORIGINAL)
        return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--xlab", type=Path, required=True)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--linux", action="store_true")
    group.add_argument("--macos", type=Path, metavar="QEMU_ARCHIVE")
    args = parser.parse_args()
    try:
        data = packet(args.xlab, s.ROOT.parent / "zr-qemu")
        report = linux(data) if args.linux else macos(data, args.macos)
    except (
        s.Stop,
        ValueError,
        RuntimeError,
        OSError,
        subprocess.SubprocessError,
        KeyError,
    ) as exc:
        message = str(exc) if isinstance(exc, s.Stop) else type(exc).__name__
        parser.exit(2, f"自测未通过，未确认任何尼康菜单。{message}\n")
    print(json.dumps(report, sort_keys=True, indent=2))


if __name__ == "__main__":
    main()
