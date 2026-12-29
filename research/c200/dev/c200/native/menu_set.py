# SPDX-License-Identifier: GPL-2.0-or-later
"""Prepare a private GUI29 input set from existing authorized stock files.

Requires the standalone C2.00 application and six same-camera, already prepared
files. Never opens an updater or device, runs a saved command, or starts a guest.
The optional output is a GUI input directory. It is never an installable image.
"""

import argparse
import json
import os
import stat
import sys
import tempfile
from pathlib import Path

if __name__ == "__main__":
    if not (sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode):
        sys.exit("请使用 python3.12 -I -S -B。")
    sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from dev.c200.native import inputs
from dev.c200.native import source as s

CHECKER = "9e3c8fe00e0df29e226af0735da87af14491f12cadf2e732af61c664be3c87e5"
ROLES = {"factory": 6, "main": 1, "generated": 3}


def local(path: Path) -> Path:
    s.need(not path.is_symlink(), "不能使用符号链接。")
    return inputs.safe_path(str(path.resolve(strict=True)))


def snapshot(main: Path, folder: Path, specs) -> dict:
    """Pin the selected files, including absent optional entries, across preparation."""
    s.need(inputs.path_under_user_control(folder), "请选择本人控制的资源目录。")
    s.need(
        s.size(folder / "launch.json") is None, "已有启动记录，请使用原目录核对流程。"
    )
    result: dict[Path, tuple | None] = {folder: s.identity(folder.lstat())}
    paths = [main, folder / "bars.raw", *(folder / r.name for r in specs)]
    paths.extend(Path(str(main) + x) for x in (".osd.json", ".rec.json"))
    for path in paths:
        result[path] = None if s.size(path) is None else s.identity(path.lstat())
    return result


def check_existing(main: Path, folder: Path, specs) -> None:
    """Reject incomplete input and conflicting companions. Never repair an existing file."""
    for suffix in (".osd.json", ".rec.json"):
        sidecar = Path(str(main) + suffix)
        if s.size(sidecar) is not None:
            data = s.read(sidecar, limit=inputs.MAX_JSON)
            obj = json.loads(data.decode("utf-8"), object_pairs_hook=inputs.unique)
            s.need(
                isinstance(obj, dict) and obj.get("sha256") == s.MAIN,
                "已有 MAIN 附件与所选原件无法核对。",
            )
    bars = folder / "bars.raw"
    if s.size(bars) is not None:
        s.need(s.digest(bars, length=s.BARS_SIZE) == s.BARS, "原色条不匹配。")
    for r in specs:
        size = s.size(folder / r.name)
        if r.source == "factory" or size is not None:
            s.need(size == r.length, f"文件缺失或长度不符。请核对 {r.name}")


def read_set(gui: Path, main: Path, folder: Path):
    """Use only the reviewed GUI29 builder in a new module directory without caches."""
    # Reject a stock updater by length before reading any of its contents.
    s.need(
        s.size(main) == s.MAIN_SIZE and s.digest(main, length=s.MAIN_SIZE) == s.MAIN,
        "需要单独的 ZR C 2.00 原版 MAIN。",
    )
    s.need(
        s.digest(gui / "zrui/c200_inputs.py", limit=128 * 1024) == CHECKER,
        "GUI29 输入检查器版本不符。",
    )
    script = s.read(gui / "tools/prepare_firmware.py", limit=128 * 1024)
    specs = s.inventory(script, gui29=True)
    s.need(
        {k: sum(r.source == k for r in specs) for k in ROLES} == ROLES,
        "资源来源清单变更。",
    )
    initial = snapshot(main, folder, specs)
    check_existing(main, folder, specs)
    with tempfile.TemporaryDirectory(prefix="zr-builder-") as temp:
        builder = Path(temp) / "prepare_firmware.py"
        inputs.private_file(builder, script)
        prepare = s.load(builder, "zr_gui29_layout")
    files = inputs.files_for_stage(prepare, specs, folder, main, memory=None)
    del files["main.bin"]  # GUI29 refers to the verified original by path.
    s.need(set(files) == {"bars.raw", *(r.name for r in specs)}, "输入清单异常。")
    s.need(snapshot(main, folder, specs) == initial, "准备期间原目录或 MAIN 发生变化。")
    return prepare, specs, files, initial


def private_directory(path: Path) -> os.stat_result:
    info = path.lstat()
    s.need(
        stat.S_ISDIR(info.st_mode)
        and info.st_uid == os.getuid()
        and stat.S_IMODE(info.st_mode) == 0o700,
        "输出目录必须由本人独享，权限为 0700。",
    )
    return info


def stage(parent: Path, gui: Path, main: Path, folder: Path, prepared) -> None:
    prepare, specs, files, initial = prepared
    st = private_directory(parent)
    s.need(not any(parent.iterdir()), "输出父目录必须为空。")
    for tree in (folder, gui, s.ROOT):
        s.need(not parent.is_relative_to(tree), "输出请放在原件、项目和宿主目录之外。")
    dest = parent / "bundle"
    argv = inputs.canonical(prepare, specs, dest, main)
    command = {"command": argv}
    s.need(
        inputs.decode(json.dumps(command).encode(), prepare, specs) == (dest, main)
        and len(argv) == 46
        and sum(x.startswith("loader,") for x in argv) == 10,
        "无法复核 GUI29 的启动参数。",
    )
    hashes = {name: s.sha(data) for name, data in files.items()}
    record = {**command, "xlab_inputs": {"schema": 1, "main": s.MAIN, "files": hashes}}
    body = (json.dumps(record, indent=1) + "\n").encode()
    s.need(len(body) <= inputs.MAX_JSON, "配置过大。")
    dest.mkdir(mode=0o700, exist_ok=False)
    created = private_directory(dest)
    for name, data in files.items():
        inputs.private_file(dest / name, data)
    # Publish the name only once all data has been committed and read back.
    with tempfile.TemporaryDirectory(prefix=".record-", dir=parent) as temp:
        pending = Path(temp) / "launch.json"
        inputs.private_file(pending, body)
        s.need(
            s.digest(main, length=s.MAIN_SIZE) == s.MAIN
            and snapshot(main, folder, specs) == initial,
            "提交前原件发生变化。",
        )
        s.need(
            os.path.samestat(st, private_directory(parent))
            and os.path.samestat(created, private_directory(dest))
            and s.digest(pending, length=len(body)) == s.sha(body)
            and {path.name for path in dest.iterdir()} == set(files)
            and all(
                s.digest(dest / n, length=len(files[n])) == h for n, h in hashes.items()
            ),
            "提交前输出目录或内容发生变化。",
        )
        os.link(pending, dest / "launch.json", follow_symlinks=False)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--gui", type=Path, required=True, help="GUI29 源码目录")
    parser.add_argument(
        "--main", type=Path, required=True, help="获授权的独立原版 MAIN"
    )
    parser.add_argument(
        "--resources", type=Path, required=True, help="同机身六项已准备资源"
    )
    parser.add_argument("--stage-in", type=Path, help="在空的本地私有目录中创建 bundle")
    args = parser.parse_args()
    os.umask(0o077)
    try:
        gui, image, folder = local(args.gui), local(args.main), local(args.resources)
        prepared = read_set(gui, image, folder)
        if args.stage_in:
            stage(local(args.stage_in), gui, image, folder, prepared)
            print("已在私有目录创建 bundle。请继续用 GUI29 复核。")
        else:
            print("本地布局检查通过。未写入配套数据。")
    except s.Stop as error:
        parser.error(str(error))
    except (OSError, ValueError, RecursionError, RuntimeError):
        parser.error("无法安全读取输入或完成准备。保留原件，不要使用未完成的目录。")
    print("未证明机身来源、相机启动或可刷写性。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
