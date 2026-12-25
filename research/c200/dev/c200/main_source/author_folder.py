"""Read only local, explicitly selected GUI files. Never follow command paths."""

import os
import stat
import sys
import tempfile
from contextlib import ExitStack
from pathlib import Path

from dev.c200.five import main_folder
from dev.c200.main_source import author as a
from dev.c200.native import inputs
from dev.c200.native import source as s

FLAGS = os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK
LAUNCH = ("launch.json", "firmware/launch.json")
SERVERS = ("server.json", "runs/server.json")


def item(fd, name, *, directory=False):
    entry = os.stat(name, dir_fd=fd, follow_symlinks=False)
    s.need(
        (stat.S_ISDIR if directory else stat.S_ISREG)(entry.st_mode)
        and entry.st_dev == os.fstat(fd).st_dev
        and not getattr(entry, "st_flags", 0) & main_folder.DATALESS,
        "记录不是本机普通条目。",
    )
    return entry


def read_at(rootfd, relative):
    """Only read a small, regular launch record. No server record contents."""
    s.need(relative in LAUNCH + SERVERS, "非预定检查项。")
    at = rootfd
    with ExitStack() as stack:
        *folders, name = relative.split("/")
        for segment in folders:
            before = item(at, segment, directory=True)
            at = os.open(segment, FLAGS | os.O_DIRECTORY, dir_fd=at)
            stack.callback(os.close, at)
            s.need(os.path.samestat(before, os.fstat(at)), "目录变更。")
        entry = item(at, name)
        if relative in SERVERS:
            return None
        s.need(entry.st_size <= inputs.MAX_JSON, "启动记录过大。")
        with os.fdopen(os.open(name, FLAGS, dir_fd=at), "rb") as handle:
            identity = s.identity(entry)
            s.need(identity == s.identity(os.fstat(handle.fileno())), "记录变更。")
            data = handle.read(entry.st_size + 1)
            s.need(
                len(data) == entry.st_size
                and identity
                == s.identity(os.fstat(handle.fileno()))
                == s.identity(item(at, name)),
                "记录变更。",
            )
            return data


def record(raw, parent, found, gui):
    if raw is None:
        return {"status": "present_metadata_only"}
    if s.sha(raw) == s.FILES["tests/launch-fixture.json"]:
        return {"status": "test_only"}
    if gui is None:
        return {"status": "unchecked_without_reference"}
    s.need(sys.flags.isolated and sys.dont_write_bytecode, "请使用 python3 -I -B。")
    # Only the pinned reference builder is imported. The folder being
    # diagnosed is never put on sys.path or used as a source of tools.
    script = a.raw(gui, s.COMMIT, "tools/prepare_firmware.py")
    with tempfile.TemporaryDirectory(prefix="zr-rec-", dir="/tmp") as tmp:
        dest = Path(tmp) / "prepare_firmware.py"
        dest.write_bytes(script)
        prepare = s.load(dest, "zr_reference_command")
        specs = s.inventory(script)
        try:
            base, kernel = inputs.decode(raw, prepare, specs)
        except (ValueError, IndexError, RecursionError, s.Stop):
            return {"status": "invalid"}
    return {
        "status": "standard" if base == parent else "relocated",
        "path_matches_first_verified_main": kernel == found if found else None,
        "name_matches_first_verified_main": kernel.name == found.name
        if found
        else None,
    }


def inspect(directory, gui=None):
    path = directory.expanduser().absolute()
    before = path.lstat()
    selected, summary = main_folder.locate(
        path, exclude_names=("launch.json", "server.json")
    )
    root = path.resolve(strict=True)
    records = {}
    fd = os.open(root, FLAGS | os.O_DIRECTORY)
    try:
        s.need(os.path.samestat(before, os.fstat(fd)), "检查目录已改变。")
        for rel in LAUNCH + SERVERS:
            try:
                raw = read_at(fd, rel)
            except FileNotFoundError:
                row = {"status": "missing"}
            except (OSError, s.Stop):
                row = {"status": "unavailable"}
            else:
                row = record(raw, (root / rel).parent, selected, gui)
            records[rel] = row
        s.need(os.path.samestat(before, path.lstat()), "检查目录已改变。")
    finally:
        os.close(fd)
    return {
        "schema": "zr-gui-folder/1",
        "directory_check": summary,
        "records": records,
        "main_identity_verified": selected is not None,
        "camera_resources_checked": False,
        "record_commands_executed": False,
        "process_created": False,
        "native_menu_confirmed": False,
    }
