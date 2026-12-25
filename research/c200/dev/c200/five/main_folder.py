"""Locate already runnable, authorized local files without assuming their names.

Only inspect metadata and compare the known whole-file identities. Never
parse a container, hydrate a cloud placeholder or consume any command file.
"""

import hashlib
import os
import stat
from pathlib import Path

from dev.c200.native import source as s

DATALESS = getattr(stat, "SF_DATALESS", 0x40000000)  # Darwin sys/stat.h
PACKAGES = (".app", ".bundle", ".framework", ".photoslibrary", ".xcodeproj")


def digest(folder, name, info):
    fd = os.open(name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=folder)
    with os.fdopen(fd, "rb") as f:
        before = os.fstat(f.fileno())
        s.need(
            stat.S_ISREG(before.st_mode)
            and s.identity(before) == s.identity(info)
            and not getattr(before, "st_flags", 0) & DATALESS,
            "候选文件在检查前变化。",
        )
        result = hashlib.file_digest(f, "sha256").hexdigest()
        s.need(
            s.identity(info)
            == s.identity(os.fstat(f.fileno()))
            == s.identity(os.stat(name, dir_fd=folder, follow_symlinks=False)),
            "候选文件在检查时变化。",
        )
        return result


def locate(directory, *, exclude_names=()):
    path = directory.expanduser().absolute()
    base = path.lstat()
    s.need(stat.S_ISDIR(base.st_mode), "请选择普通目录，不能使用符号链接。")
    s.need(not getattr(base, "st_flags", 0) & DATALESS, "所选目录只在云端，未读取。")
    root = path.resolve(strict=True)
    s.need(os.path.samestat(base, root.lstat()), "所选目录已变化。")
    tree = {
        "verified_main": 0,
        "legacy_c111_main": 0,
        "official_update": 0,
        "same_size_other": 0,
        "unavailable_candidates": 0,
        "unavailable_folders": 0,
        "errors": 0,
    }
    selected = None

    def problem(_):
        tree["errors"] += 1

    def info(folder, name):
        try:
            return os.stat(name, dir_fd=folder, follow_symlinks=False)
        except OSError as exc:
            problem(exc)
            return None

    seen_root = False
    for current, dirs, names, folder in os.fwalk(
        root, follow_symlinks=False, onerror=problem
    ):
        opened = os.fstat(folder)
        if not seen_root:
            s.need(os.path.samestat(base, opened), "所选目录已变化。")
            seen_root = True
        if opened.st_dev != base.st_dev or getattr(opened, "st_flags", 0) & DATALESS:
            dirs.clear()
            tree["unavailable_folders"] += 1
            continue
        keep = []
        for name in sorted(dirs):
            if (
                name.startswith(".")
                or name.lower().endswith(PACKAGES)
                or name == "node_modules"
            ):
                continue
            item = info(folder, name)
            if not item or not stat.S_ISDIR(item.st_mode) or item.st_dev != base.st_dev:
                continue
            if getattr(item, "st_flags", 0) & DATALESS:
                tree["unavailable_folders"] += 1
            else:
                keep.append(name)
        dirs[:] = keep
        for name in sorted(names):
            if name in exclude_names:
                continue
            item = info(folder, name)
            if not item or not stat.S_ISREG(item.st_mode) or item.st_dev != base.st_dev:
                continue
            if item.st_size not in (s.MAIN_SIZE, s.UPDATE_SIZE, s.LEGACY_MAIN_SIZE):
                continue
            if getattr(item, "st_flags", 0) & DATALESS:
                tree["unavailable_candidates"] += 1
                continue
            try:
                marker = digest(folder, name, item)
            except (OSError, s.Stop) as exc:
                problem(exc)
                continue
            if item.st_size == s.MAIN_SIZE and marker == s.MAIN:
                tree["verified_main"] += 1
                if selected is None:
                    selected = Path(current) / name
            elif item.st_size == s.UPDATE_SIZE and marker == s.UPDATE:
                tree["official_update"] += 1
            elif item.st_size == s.LEGACY_MAIN_SIZE and marker == s.LEGACY_MAIN:
                tree["legacy_c111_main"] += 1
            else:
                tree["same_size_other"] += 1
    s.need(seen_root and os.path.samestat(base, path.lstat()), "无法核对所选目录。")
    # Never trust the previous path resolution if a subtree was moved.
    if selected:
        s.need(
            selected.resolve(strict=True) == selected
            and selected.is_relative_to(root)
            and s.digest(selected, length=s.MAIN_SIZE) == s.MAIN,
            "独立主程序在目录检查后变化。",
        )
    tree["incomplete"] = any(
        tree[k] for k in ("errors", "unavailable_candidates", "unavailable_folders")
    )
    return selected, tree
