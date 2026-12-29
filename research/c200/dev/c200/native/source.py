"""Verified public zr-gui dependencies. No guest code in this module."""

import ast
import contextlib
import hashlib
import importlib.util
import os
import stat
import subprocess
import sys
import tempfile
from dataclasses import dataclass, field
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
GUI = ROOT.parent / "zr-gui"
BIN = GUI / ".local/build/build/qemu-system-aarch64"
COMMIT = "fb2815b6c8a584e8e0d8a00fe18af24964ebd915"
GUI_FIX = "6a1448c5915e271153824810cc81c8fee77e9da5"
SLOT_PATCH = "f752889b2a715ad7a7d8dc8fdd2793d89a48a3195decfebae970b55c24a90693"
FIXED_SERVER = "b238cce9bbec2d685627076e0f984507eca16ca9e0a624aab519ace879fc2cdd"
FILES = {
    "tools/prepare_firmware.py": "ccdee65ea27241821de5e3bbb38f607d7d78e58c0d6457fd4e186d53c4fcb883",
    "tools/virtual_exfat_window.py": "7089ea08d51519f83052077fb6e4aba88a9085ce67863c0c1008d701c29907c7",
    "zrui/server.py": "2949a409331c7edcdd9cfa682f938dcbbc2255ab63dcd5df8338a2b63f34c63d",
    "zrui/ai_control.py": "86c46479358ab193f006686203308674b5452cbd39d4725c3bdad350b4d64c01",
    "zrui/sd_fault.py": "0eac27b26c2c5093787962705ae825266a5a68ed52c2f716f8a273a2e3c8ff9c",
    "zrui/presets.json": "be8b2d7c5939b13fe593635e210f65b655e1a22558062c2a35ed2125dc194dd2",
    "tests/launch-fixture.json": "3111c76cfbbc780d3923ec52a22b1d7a9dbc7dfb186d4c58d39b5911cf5fbf9a",
}
QEMU = "22c0ddbf91af682c404a89969280e4b5dcdad5981926c4f85c0c8fa6ea1dcd9a"
BARS = "93cb9fb7747f69d22c0b2d191507afd706971be85d523d7a81d2a3317afcc60a"
BARS_SIZE = 48_320_544
UPDATE = "3a0fc6a5d1de5db10075e12e9754a83717fb63457897d5c6d1f9a74db4612c50"
UPDATE_SIZE = 118_069_856
MAIN = "3816aedfb282d43a789621a7ace741ef3c2696ea318c35a29f2fdac214682978"
MAIN_SIZE = 89_067_221
# Independent C 1.11 identity in both public input tables. Reject-only.
LEGACY_MAIN = "9ac53c082e1d7cc841c458465c08bb49223b36cf9d381b8206076751d7b42c8f"
LEGACY_MAIN_SIZE = 88_157_349
MEMORY_SIZE = 268_435_456
CLEAN = {"PATH": "/usr/bin:/bin", "LC_ALL": "C", "LANG": "C"}


class Stop(RuntimeError):
    """A bounded diagnostic message with no user paths, raw data or process details."""


def need(ok, message):
    if not ok:
        raise Stop(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def identity(info):
    return (info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns)


def size(path):
    try:
        entry = path.lstat()
    except FileNotFoundError:
        return None
    need(stat.S_ISREG(entry.st_mode), "需要普通文件。")
    return entry.st_size


@contextlib.contextmanager
def regular(path, *, length=None, limit=None):
    before = path.lstat()
    need(stat.S_ISREG(before.st_mode), "不是普通文件。")
    need(length is None or before.st_size == length, "文件大小不符。")
    need(limit is None or before.st_size <= limit, "文件超出读取范围。")
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(fd, "rb") as f:
        need(identity(os.fstat(f.fileno())) == identity(before), "文件在打开时变化。")
        yield f
        need(
            identity(before)
            == identity(os.fstat(f.fileno()))
            == identity(path.lstat()),
            "读取期间文件发生变化。",
        )


def digest(path, **kw):
    with regular(path, **kw) as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def read(path, **kw):
    with regular(path, **kw) as f:
        data = f.read(os.fstat(f.fileno()).st_size + 1)
        need(len(data) == os.fstat(f.fileno()).st_size, "读取的内容不完整。")
        return data


def read_public(name):
    need(name in FILES, "未登记的上游依赖。")
    raw = subprocess.check_output(
        ["/usr/bin/git", "-C", GUI, "show", COMMIT + ":" + name],
        env=CLEAN,
        stderr=subprocess.DEVNULL,
        timeout=12,
    )
    need(sha(raw) == FILES[name], "上游版本不符。")
    return raw


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise Stop("无法载入已核对的准备工具。")
    obj = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(obj)
    return obj


@dataclass(frozen=True)
class Resource:
    name: str
    address: int
    source: str
    length: int
    marker: bytes
    body_length: int
    suffix_digest: str
    # Only fully public constant expressions may be materialized without input.
    template: bytes | None = field(default=None, repr=False)


# Same resource declarations. GUI29 adds a private receipt only in main().
GUI29_PREPARE = "9b7b32009effc23da6326cdfe6929dba18dfbafe52eb38f49d7343f6eadaaee9"


def inventory(raw, *, gui29=False):
    """Inspect the pinned builder's declarations without reading a memory image.

    Only resource roles and sizes are reported. Load destinations are private
    to the stock command builder. Never infer missing per-camera content.
    """
    expected = GUI29_PREPARE if gui29 else FILES["tools/prepare_firmware.py"]
    need(sha(raw) == expected, "准备工具版本不符。")
    tree = ast.parse(raw)
    fn = next(
        x for x in tree.body if isinstance(x, ast.FunctionDef) and x.name == "resources"
    )
    end = next(
        ast.literal_eval(x.value)
        for x in tree.body
        if isinstance(x, ast.Assign) and getattr(x.targets[0], "id", "") == "END"
    )
    main_value = next(
        x.value
        for x in fn.body
        if isinstance(x, ast.Assign) and getattr(x.targets[0], "id", "") == "default9"
    )
    if not (
        isinstance(main_value, ast.Subscript)
        and isinstance(main_value.slice, ast.Slice)
        and isinstance(main_value.slice.upper, ast.BinOp)
        and isinstance(main_value.slice.upper.op, ast.Add)
    ):
        raise Stop("默认资源声明变更。")
    main_size = ast.literal_eval(main_value.slice.upper.right)

    def layout(node):
        # The stock builder places each real section first, followed only
        # by public padding/terminators. Verify that tail on imported sets.
        if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add):
            length, suffix = layout(node.left)
            right, more = layout(node.right)
            need(right == 0, "上游资源布局变更。")
            return length, suffix + more
        if isinstance(node, ast.Name):
            return {"END": (0, end), "default9": (main_size, b"")}[node.id]
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
            name = node.func.id
            need(name in ("mem", "bytes", "ff"), "未知资源来源。")
            size = ast.literal_eval(node.args[int(name == "mem")])
            if name == "mem":
                return size, b""
            return 0, (b"\xff" if name == "ff" else b"\x00") * size
        raise Stop("无法识别上游资源声明。")

    result = []
    ret = fn.body[-1]
    if not isinstance(ret, ast.Return) or not isinstance(ret.value, ast.List):
        raise Stop("资源列表格式变更。")
    for element in ret.value.elts:
        if not isinstance(element, ast.Tuple) or len(element.elts) != 3:
            raise Stop("资源条目格式变更。")
        filename, address, expr = element.elts
        mem = [
            x
            for x in ast.walk(expr)
            if isinstance(x, ast.Call) and getattr(x.func, "id", "") == "mem"
        ]
        main = any(
            isinstance(x, ast.Name) and x.id == "default9" for x in ast.walk(expr)
        )
        need(len(mem) + int(main) <= 1, "资源声明不唯一。")
        origin = "factory" if mem else ("main" if main else "generated")
        length, suffix = layout(expr)
        result.append(
            Resource(
                ast.literal_eval(filename),
                ast.literal_eval(address),
                origin,
                length + len(suffix),
                ast.literal_eval(mem[0].args[2]) if mem else b"",
                length,
                sha(suffix),
                suffix if origin == "generated" and length == 0 else None,
            )
        )
    need(
        len(result)
        == len({r.address for r in result})
        == len({r.name for r in result})
        == 10,
        "资源清单不完整。",
    )
    return tuple(result)


@contextlib.contextmanager
def dependencies():
    """Run only from the isolated Python entry point, outside the reference tree."""
    need(sys.flags.isolated and sys.dont_write_bytecode, "请使用工作区中的启动入口。")
    with tempfile.TemporaryDirectory(prefix="zr-source-", dir="/tmp") as td:
        root = Path(td)
        for name in FILES:
            f = root / name
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_bytes(read_public(name))
        # Apply only this host-side change to a disposable checkout. Keep
        # an unmodified copy next to it for negative controls.
        server = root / "zrui/server.py"
        server.with_name("stock.py").write_bytes(server.read_bytes())
        server.chmod(0o700)
        change = read(HERE / "empty-slot.patch", limit=8192)
        need(sha(change) == SLOT_PATCH, "无卡修订文件不匹配。")
        subprocess.run(
            ["/usr/bin/git", "apply", "--whitespace=error-all", "-"],
            cwd=root,
            input=change,
            capture_output=True,
            env=CLEAN,
            check=True,
            timeout=10,
        )
        need(digest(server) == FIXED_SERVER, "无卡修订后端版本不符。")
        prepare = load(root / "tools/prepare_firmware.py", "zr_preparation")
        need(
            (prepare.MAIN_SIZE, prepare.MAIN_SHA256, prepare.DUMP_SIZE)
            == (MAIN_SIZE, MAIN, MEMORY_SIZE),
            "上游文件身份已变。",
        )
        specs = inventory((root / "tools/prepare_firmware.py").read_bytes())
        # The upstream modules add their own directories to sys.path. Do
        # not let a previous test session supply modules for another boot.
        previous_path = sys.path.copy()
        imports = ("ai_control", "sd_fault", "virtual_exfat_window")
        saved = {k: sys.modules.pop(k) for k in imports if k in sys.modules}
        try:
            yield root, prepare, specs
        finally:
            sys.path[:] = previous_path
            for name in imports:
                sys.modules.pop(name, None)
            sys.modules.update(saved)


def binary_ok(path=BIN):
    try:
        return os.access(path, os.X_OK) and digest(path, limit=200_000_000) == QEMU
    except (OSError, Stop):
        return False
