"""Count read coverage in fixed published device ranges. No address or data output."""

import re
import shlex
import subprocess
import tarfile
from pathlib import Path

from dev.c200.d25 import build
from dev.c200.native import inputs
from dev.c200.native import source as s

HERE = Path(__file__).resolve().parent
HEADER_PIN = "aebc639d01685893a9d71b9ef3afa7ea67e0be6a8959781c4057bd4974d05d4d"
PLUGIN_PIN = "38de7b90d1bb4f4ebb253b7130bda166c65932f3fb4126ccfa115dbddaffe7fb"
FIELD_NAMES = ("loads", "bytes", "unique", "stores")


def header():
    """Use only the development header from the verified QEMU 10.2.4 source."""
    tar = build.LAB / build.TAR
    s.need(s.digest(tar) == build.TAR_SHA, "请保留已核对的 QEMU 10.2.4 源码包。")
    with tarfile.open(tar, mode="r|xz") as stream:
        for info in stream:
            if info.name == "qemu-10.2.4/include/qemu/qemu-plugin.h":
                s.need(info.isreg() and info.size == 42557, "QEMU 插件头文件异常。")
                data = stream.extractfile(info).read()
                s.need(s.sha(data) == HEADER_PIN, "QEMU 插件 API 已变更。")
                return data
    raise s.Stop("缺少公开的 QEMU 插件头文件。")


def tool(args, root):
    return subprocess.run(
        args,
        cwd=root,
        env=s.CLEAN,
        check=True,
        stdin=subprocess.DEVNULL,
        capture_output=True,
        timeout=30,
    ).stdout


def compile_counter(root, mapping, header_data):
    raw = s.read(HERE / "touches.c", limit=8192)
    s.need(
        s.sha(raw) == PLUGIN_PIN and s.sha(header_data) == HEADER_PIN,
        "计数程序版本不同。",
    )
    inputs.private_file(root / "touches.c", raw)
    inputs.private_file(root / "qemu-plugin.h", header_data)
    regions = "".join(
        f"{{.first={r.address}ULL,.limit={r.address + r.length}ULL}},\n"
        for r in mapping.regions
    )
    inputs.private_file(root / "zones.inc", regions.encode())
    inc = shlex.split(
        tool(
            ["/opt/homebrew/bin/pkg-config", "--cflags-only-I", "glib-2.0"], root
        ).decode()
    )
    s.need(
        inc
        and all(
            flag.startswith("-I/opt/homebrew/") and ".." not in flag for flag in inc
        ),
        "仅使用本机已安装的头文件。",
    )
    result = root / "touches.so"
    tool(
        [
            "/usr/bin/clang",
            "-O2",
            "-fvisibility=hidden",
            "-Werror",
            "-Wall",
            "-bundle",
            "-undefined",
            "dynamic_lookup",
            "-I.",
            *inc,
            "touches.c",
            "-o",
            result,
        ],
        root,
    )
    result.chmod(0o500)
    return result, s.digest(result, limit=1024 * 1024)


def arguments(plugin):
    file, digest = plugin
    s.need(
        file.name == "touches.so"
        and file.is_absolute()
        and "," not in str(file)
        and s.digest(file, limit=1024 * 1024) == digest,
        "计数器在运行前发生了变化。",
    )
    return ["-plugin", str(file)]


def record(root, regions):
    text = s.read(root / "touches.txt", limit=4096).decode("ascii")
    lines = text.splitlines()
    s.need(
        len(lines) == 1 + len(regions) and lines[0] == f"{len(regions)} 0",
        "读取统计不完整，或存在无法归类的虚拟 CPU 访问。",
    )
    result = {}
    for r, line in zip(regions, lines[1:], strict=True):
        s.need(
            re.fullmatch(r"[0-9]{1,20}( [0-9]{1,20}){3}", line), "读写计数格式不符。"
        )
        n, total, unique, stores = map(int, line.split())
        s.need(
            0 <= unique <= min(r.length, total)
            and n <= total <= 64 * n
            and (unique == 0) == (n == 0)
            and max(n, total, unique, stores) < 2**64,
            "读取范围或操作数不合理。",
        )
        result[r.label] = dict(
            zip(FIELD_NAMES, (n, total, unique, stores), strict=True)
        )
    return result
