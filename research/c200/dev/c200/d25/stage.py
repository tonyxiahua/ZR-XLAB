"""Import a user-prepared eight-bank set. Never build banks or use embedded commands."""

import json
import os
import re
import stat
from pathlib import Path

from dev.c200.native import inputs
from dev.c200.native import source as s

from . import profile as p

DEFAULT = s.ROOT / "build/c200-roms"
OLD = s.ROOT / "payloads/official-2.00" / p.MAIN_NAME
UPDATE = Path.home() / "Downloads/ZR__0200.bin"


def downloaded_mains():
    """Two specific public aliases only. Never scan an unrelated Downloads/main.bin."""
    folder = UPDATE.parent
    if not inputs.path_under_user_control(folder):
        return
    dataless = getattr(stat, "SF_DATALESS", 0x40000000)
    for name in (p.MAIN_NAME, "main-c200.bin"):
        path = folder / name
        try:
            info = path.lstat()
        except OSError:
            continue
        if stat.S_ISREG(info.st_mode) and not getattr(info, "st_flags", 0) & dataless:
            yield path


def selected_main(folder, explicit):
    if explicit is not None:
        return explicit
    candidates = [
        OLD,
        *(folder / n for n in inputs.REGISTERED),
        *(inputs.DEFAULT / n for n in inputs.REGISTERED),
        *downloaded_mains(),
    ]
    first = None
    for file in candidates:
        state = inputs.classify(file)
        if state == "verified_main":
            return file
        if first is None and state != "missing":
            first = file
    return first


def selection(raw, banks):
    data = json.loads(raw, object_pairs_hook=inputs.unique)
    s.need(
        isinstance(data, dict)
        and set(data) <= {"items", "loader_args"}
        and isinstance(data.get("items"), dict),
        "清单结构不符。",
    )
    items = data["items"]
    s.need(
        set(items) <= {hex(i) for i in (*p.UI, *p.UNSELECTED)},
        "存在不明编号或重复写法。",
    )
    chosen = {}
    for spec in banks:
        key = hex(spec.number)
        if key not in items:
            continue
        row = items[key]
        s.need(
            isinstance(row, dict)
            and set(row) == {"bytes", "file", "sha256", "flash_addr"}
            and row["file"] == spec.name
            and row["flash_addr"] == hex(spec.address)
            and type(row["bytes"]) is int
            and row["bytes"] == spec.length
            and isinstance(row["sha256"], str)
            and re.fullmatch("[0-9a-f]{64}", row["sha256"]),
            "资源文件名、范围或摘要声明不符。",
        )
        chosen[spec] = row["sha256"]
    return chosen


def layout(data, spec):
    if len(data) != spec.length or not 0 < spec.content <= spec.length:
        return "bad_size"
    if spec.content != spec.length and (
        spec.length - spec.content < 4
        or not data.endswith(b"ENDM")
        or data[spec.content : -4].count(255) != spec.length - spec.content - 4
    ):
        return "bad_framing"
    # Verify the historical LCD option in the already framed input. Never change it.
    if spec.number == 0x09 and (spec.content <= 0x124 or data[0x124] != 0):
        return "not_default_lcd"
    if (
        spec.number in (0x09, 0x13, 0x43, 0x56, 0x5A, 0x64)
        and data[: spec.content].count(data[0]) == spec.content
    ):
        return "blank"
    return "matched"


def inspect(profile, folder, main=None, *, update=UPDATE, kind="timed"):
    s.need(kind in ("timed", "bridge"), "原生模式需要带机身控制器的构建。")
    safe = inputs.path_under_user_control(folder)
    main = selected_main(folder, main) if safe else main
    status = inputs.classify(main)
    chosen = {}
    manifest = "missing" if safe else "unsafe_folder"
    try:
        if safe and s.size(folder / p.MANIFEST) is not None:
            chosen = selection(
                s.read(folder / p.MANIFEST, limit=inputs.MAX_JSON), profile.banks
            )
            manifest = "complete" if len(chosen) == len(profile.banks) else "incomplete"
    except (s.Stop, OSError, ValueError, RecursionError):
        manifest = "invalid"
    slots = {}
    for spec in profile.banks:
        state = "not_listed"
        if spec in chosen:
            path = folder / spec.name
            try:
                length = s.size(path)
                if length is None:
                    state = "missing"
                elif length != spec.length:
                    state = "bad_size"
                else:
                    data = s.read(path, length=length)
                    state = (
                        layout(data, spec)
                        if s.sha(data) == chosen[spec]
                        else "mismatch"
                    )
            except (OSError, s.Stop):
                state = "unreadable"
        slots[spec.label] = state
    try:
        built = os.access(profile.binary(kind), os.X_OK)
    except (s.Stop, OSError):
        built = False
    ok = (
        built
        and status == "verified_main"
        and manifest == "complete"
        and tuple(r.number for r in profile.banks) == p.UI
        and all(v == "matched" for v in slots.values())
    )
    return (
        {
            "schema": "zr-d25-preflight/1",
            "board": kind,
            "main": status,
            "download": inputs.classify(update),
            "manifest": manifest,
            "banks": slots,
            "binary_verified": built,
            "can_stage": ok,
            "process_created": False,
            "native_menu_confirmed": False,
        },
        main,
        chosen,
    )


def check_copy(folder, banks, chosen):
    s.need(
        tuple(chosen) == banks and tuple(r.number for r in banks) == p.UI,
        "八项选择发生变化。",
    )
    s.need(
        inputs.classify(folder / p.MAIN_NAME) == "verified_main", "主程序副本不匹配。"
    )
    for spec in banks:
        data = s.read(folder / spec.name, length=spec.length)
        s.need(
            s.sha(data) == chosen[spec] and layout(data, spec) == "matched",
            "资源副本核对失败。",
        )


def prepare(profile, root, folder, main, chosen):
    s.need(
        tuple(chosen) == profile.banks
        and tuple(r.number for r in profile.banks) == p.UI
        and inputs.path_under_user_control(folder),
        "尚无完整的八项输入。",
    )
    data = s.read(main, length=s.MAIN_SIZE)
    s.need(s.sha(data) == s.MAIN, "主程序与公开版本不符。")
    fw = root / "firmware"
    fw.mkdir(mode=0o700)
    inputs.private_file(fw / p.MAIN_NAME, data)
    for spec in profile.banks:
        data = s.read(folder / spec.name, length=spec.length)
        s.need(
            s.sha(data) == chosen[spec] and layout(data, spec) == "matched",
            "八项资源在准备时不匹配。",
        )
        inputs.private_file(fw / spec.name, data)
    check_copy(fw, profile.banks, chosen)
    return fw


def bind(machine, profile, root, chosen, kind, *, enable_nack=True):
    s.need(
        kind in ("timed", "bridge") and not profile.replay, "仅允许已核验的机身控制器。"
    )
    fw = root / "firmware"

    def builder(work):
        check_copy(fw, profile.banks, chosen)
        return p.argv(
            profile,
            kind,
            enable_nack,
            work,
            fw / p.MAIN_NAME,
            fw,
            profile.banks,
            paused=False,
        )

    args = builder(machine.runs_root)[0]
    inputs.private_file(
        fw / "launch.json", json.dumps({"command": args, "profile": "d25-ui"}).encode()
    )
    machine.binary = args[0]
    machine._build_argv = builder
