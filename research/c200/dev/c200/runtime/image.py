"""Compile and identify only the bundled AArch64 display diagnostic."""

import hashlib
import json
import platform
import subprocess
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
# Separate trees for the Mac build and the three isolated Linux checks.
GUEST_SHA = "14f30360dc8c66179cab34e5266837517d44909ea8ea3f54c37dff38dfa0af78"
SOURCE = {
    "start.S": "821784492a94029ae7b50d370139be7465a9bba91cc60271074f7dc9b3b7ec6a",
    "test.ld": "f098e749992dfbf90f1aae14f0db94f37746ac35623deacb9c1de7a4d6f5896d",
    "panel.c": "a6e66e56a71ec927bea52b64b80bbbff69daeabf05496d97abf3bf91d34e206c",
    "touch.h": "b7c16edb4ea86fb69ebbd68e4650ed8ab4311bf9d7060a645acf645f07257343",
    "display.h": "2c1a754593fb2ddca305110ba35c584cd8fffc9f54ff4b32989cabd3f35353ed",
}
QEMU_SHA = {
    "mac": "22c0ddbf91af682c404a89969280e4b5dcdad5981926c4f85c0c8fa6ea1dcd9a",
    "gui": "9dd8c76d568055dc0b12cc6b7750cd9e9cf766abee92eae7ddff9552bc33de29",
    "chart": "a28266e4ee78d07cda8e6e93a204518874794c6876398242537984ce0abc3daf",
    "base": "5815e6c6c92c625fc82ed3b3907119b61cd09ce12986752d53e0d48a5b903481",
}
CLANG = "/opt/homebrew/opt/llvm/bin/clang"
LLD = "/opt/homebrew/opt/lld/bin/ld.lld"
CLEAN_ENV = {"PATH": "/usr/bin:/bin", "LANG": "C", "LC_ALL": "C"}
PROFILE_SHA = "ada7907e22444391db04d7e7fb24eaf276a526e3f4ad2692e5b63a6ca77b9b36"


def profile_bytes():
    path = (
        HERE.parents[3] / "zr-qemu/tools/model-properties.json"
        if platform.system() == "Darwin"
        else HERE / "profile.json"
    )
    data = path.read_bytes()
    require(digest(data) == PROFILE_SHA, "测试配置不匹配。")
    return data


def model_options():
    props = json.loads(profile_bytes())["properties"]
    # Ten switches for synthetic RAW, three for the display and one for I2C.
    needed = {
        "bootstrap-fixtures=on",
        "i2c-fixture=on",
        "engine1548-config-model=on",
        "engine1548-control-model=on",
        "engine1548-scanout-model=on",
        "config150d-model=on",
        "engine150c-control-model=on",
        "engine150d-control-model=on",
        "engine150c-stop-model=on",
        "statistics-model=on",
        "image-bank-model=on",
        "engine151-control-model=on",
        "engine1543-control-model=on",
        "raw-pipeline-model=on",
    }
    require(needed.issubset(props), "缺少场景模型的配置。")
    return ",".join(p for p in props if p in needed)


class LabError(RuntimeError):
    """A check or an action failed. The caller must not claim a live result."""


def require(ok, why):
    if not ok:
        raise LabError(why)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def check_image(data):
    require(
        len(data) == 48673 and digest(data) == GUEST_SHA,
        "测试程序指纹不符，已取消启动。",
    )
    return data


def binary(which):
    if which == "mac":
        require(
            platform.system() == "Darwin" and platform.machine() == "arm64",
            "本地运行需要 Apple Silicon。",
        )
        base = HERE.parents[3] / "zr-gui/.local"
    else:
        require(
            which in {"base", "gui", "chart"} and platform.system() == "Linux",
            "缺少匹配的测试环境。",
        )
        base = Path("/src/.build" if which == "base" else "/board/.build")
    path = base / "build/qemu-system-aarch64"
    if which == "mac":
        path = base / "build/build/qemu-system-aarch64"
    require(
        path.is_file()
        and not path.is_symlink()
        and 0 < path.stat().st_size < 200_000_000,
        "未找到已核对的本地 QEMU。",
    )
    with path.open("rb") as handle:
        require(
            hashlib.file_digest(handle, "sha256").hexdigest() == QEMU_SHA[which],
            "模拟器版本已变化，请先核实构建。",
        )
    return path


def temp_root():
    if platform.system() == "Linux":
        return Path("/tmp")
    path = HERE.parents[2] / "build/checks/zr-runtime/tmp"
    path.mkdir(parents=True, exist_ok=True)
    return path


def compile_image():
    """No user-selectable kernel or arbitrary compilation settings."""
    require(platform.system() == "Darwin", "此编译入口只用于 Mac 本机。")
    with tempfile.TemporaryDirectory(dir=temp_root()) as td:
        t = Path(td)
        for file, expected in SOURCE.items():
            p = HERE / file
            require(not p.is_symlink() and p.is_file(), "缺少测试源文件。")
            data = p.read_bytes()
            require(digest(data) == expected, "测试源文件有变化，请先重新审阅。")
            (t / file).write_bytes(data)
        cc = [CLANG, "--target=aarch64-none-elf"]
        commands = [
            [*cc, "-c", "start.S", "-o", "start.o"],
            [
                *cc,
                "-std=c11",
                "-Wall",
                "-Wextra",
                "-Werror",
                "-O2",
                "-mgeneral-regs-only",
                "-mstrict-align",
                "-ffreestanding",
                "-fno-stack-protector",
                "-fno-builtin",
                "-fno-jump-tables",
                "-fno-unwind-tables",
                "-c",
                "panel.c",
                "-o",
                "panel.o",
            ],
            [
                LLD,
                "--image-base=0",
                "--oformat=binary",
                "-T",
                "test.ld",
                "-o",
                "panel.img",
                "start.o",
                "panel.o",
            ],
        ]
        for args in commands:
            subprocess.run(
                args,
                cwd=t,
                env=dict(CLEAN_ENV, TMPDIR=td),
                capture_output=True,
                stdin=subprocess.DEVNULL,
                check=True,
                timeout=20,
            )
        return check_image((t / "panel.img").read_bytes())
