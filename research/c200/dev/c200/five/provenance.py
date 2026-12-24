"""Compare public input contracts and stock path handling without starting a guest."""

import ast
import json
import os
import re
import subprocess
import sys
import tempfile
from itertools import product
from pathlib import Path

from dev.c200.authors import history as h
from dev.c200.authors import models
from dev.c200.d25 import build, comparison, profile
from dev.c200.native import host, inputs
from dev.c200.native import source as s
from dev.c200.origins import public
from dev.c200.resources import board
from dev.c200.resources import lineage as ref

from . import layout

GUIDE = "docs/firmware-files.md"
NOTICE_PIN = "ecfbef7642edc5a7521e42c1385e1746ff3a774252324833e7cc9035e9f47f2b"
GUIDE_PIN = "34c406e7c570d9bcdf9ef6082c895040f5972f45d691967b22bc7acb38025b85"
BUILDER = "tools/prepare_firmware.py"
STOCK = "zrui/server.py"
ORDER = ("saved", "fresh", "seed", "fresh_then_seed")


def writes(raw):
    """Bound main's observable outputs to the pinned builder's three write sites."""
    functions = {
        n.name: n for n in ast.parse(raw).body if isinstance(n, ast.FunctionDef)
    }
    main = functions["main"]
    calls = sorted(
        (n for n in ast.walk(main) if isinstance(n, ast.Call)), key=lambda n: n.lineno
    )
    outputs = [
        n
        for n in calls
        if isinstance(n.func, ast.Attribute) and n.func.attr.startswith("write")
    ]
    s.need(
        len(outputs) == 3
        and [ast.unparse(n.func.value) for n in outputs]
        == ["out / name", "out / 'bars.raw'", "out / 'launch.json'"]
        and [ast.unparse(n.args[0]) for n in outputs[:2]] == ["data", "color_bars()"]
        and "command(out, main_path, roms)" in ast.unparse(outputs[2])
        and "'-kernel', str(main)" in ast.unparse(functions["command"]),
        "原版写入目标或主程序引用发生变化。",
    )
    sites = [ast.unparse(n) for n in calls]
    order = [
        sites.index(x)
        for x in (
            "main_path.read_bytes()",
            "hashlib.sha256(image).hexdigest()",
            "a.dump.stat()",
            "resources(image, dump)",
            "out.mkdir(parents=True, exist_ok=True)",
        )
    ]
    s.need(order == sorted(order), "主程序检查顺序有变化。")
    return {
        "copied_main": False,
        "main_identity_before_body": True,
        "output_classes": ["resources", "bars", "launch_record"],
        "kernel": "input_path",
    }


def chronology():
    """Separate note dates from publication. A name is not a reproducible transform."""

    def date(repo, rev):
        return (
            subprocess.run(
                [
                    "/usr/bin/git",
                    "--no-replace-objects",
                    "-C",
                    repo,
                    "log",
                    "--no-walk",
                    "--no-decorate",
                    "--format=%cs",
                    rev,
                ],
                env={**s.CLEAN, "GIT_NO_LAZY_FETCH": "1"},
                check=True,
                capture_output=True,
                timeout=15,
            )
            .stdout.decode()
            .strip()
        )

    dates = [date(build.LAB / "ZR-XLAB.git", r) for r in comparison.REVISIONS]
    guide = layout.gui(GUIDE, GUIDE_PIN)
    notice = layout.gui("NOTICE.md", NOTICE_PIN)
    sample = json.loads(
        s.read_public("tests/launch-fixture.json"), object_pairs_hook=inputs.unique
    )["command"]
    first_boot = next(
        line
        for line in ref.pinned(ref.EARLY).splitlines()
        if "**Inputs loaded:**" in line
    )
    doc = ref.pinned(ref.INPUTS)
    public_tool = s.read_public(BUILDER)
    original = (
        h.git(h.ZR, "rev-list", s.COMMIT, "--", BUILDER, GUIDE, STOCK)
        .decode()
        .splitlines()
    )
    ids = []
    for path in [BUILDER, GUIDE, STOCK]:
        ids.append(
            len({h.git(h.ZR, "rev-parse", r + ":" + path) for r in (h.FIRST, s.COMMIT)})
        )
    s.need(
        original == [h.FIRST]
        and ids == [1, 1, 1]
        and s.MAIN in guide
        and all(
            word in doc
            for word in (
                s.MAIN,
                "2026-11-29",
                "Present locally (gitignored)",
                "payloads/official-2.00/" + profile.MAIN_NAME,
                "plaintext",
                "89,067,221",
            )
        )
        and "2026-12-05" in ref.pinned(ref.NOTE)
        and s.UPDATE in ref.pinned(ref.OWNER)
        and s.MAIN == ast.literal_eval(ref.declaration(public_tool, "MAIN_SHA256"))
        and s.MAIN_SIZE == ast.literal_eval(ref.declaration(public_tool, "MAIN_SIZE"))
        and "your MAIN by its path" in guide
        and "contains no camera firmware" in notice
        and "Users supply their own files" in notice
        and host.value(sample, "-kernel") == "/main.bin"
        and not any(v.startswith("loader,") for v in sample)
        and all(
            x in first_boot
            for x in (
                profile.MAIN_NAME,
                "zr-item09-default-rom.bin",
                "were left absent",
            )
        )
        and "your own ZR" in guide,
        "公开的输入身份或发布顺序需要复查。",
    )
    dates_gui = [date(h.WORK / (h.ZR + ".git"), v) for v in (h.BASE, h.FIRST, s.COMMIT)]
    return {
        "application_bytes": s.MAIN_SIZE,
        "updater_bytes": s.UPDATE_SIZE,
        "same_main_digest_declared": True,
        "main_declared_local_and_untracked": True,
        "source_note": "2026-11-29",
        "history_note_converted": "2026-12-05",
        "project_public_commits": dict(zip(comparison.REVISIONS, dates, strict=True)),
        "gui_commits": dict(zip((h.BASE, h.FIRST, s.COMMIT), dates_gui, strict=True)),
        "gui_change_commits": original,
        "gui_history_commits": int(h.git(h.ZR, "rev-list", "--count", s.COMMIT)),
        "builder": writes(public_tool),
        "test_fixture": {"kernel": "placeholder", "loaders": 0},
        "gui_firmware_included": False,
        "first_boot_inputs": ["main", "09"],
        "author_private_preparation_reproduced": False,
    }


def stock_paths():
    """No real input paths and no card or process. Only construct stock commands."""
    with s.dependencies() as (root, prepare, specs), host.isolated(root):
        stock = s.load(root / "zrui/stock.py", "zr_original")
        for k in ["ZRUI_PDAF", "ZRUI_LENS_AF", "ZRUI_NOR_LV_SECTION"]:
            os.environ.pop(k, None)
        os.environ["ZRUI_SD_CARD"] = "0"
        folder = root / "firmware"
        record = folder / "launch.json"
        folder.mkdir(mode=0o700)
        standard = root / "absent-main"
        alternate = root / "also-absent"
        seed = root / "seed.txt"
        inputs.private_file(seed, b"symbolic seed, never boot")
        old = b"prior setting, not a NOR log"
        args = inputs.canonical(prepare, specs, folder, standard)
        data = json.dumps({"command": args}).encode()
        groups = []
        for i, (mode, override, ready) in enumerate(
            product(ORDER, (False, True), (False, True))
        ):
            for name in ("ZRUI_FRESH", "ZRUI_FIRMWARE", "ZRUI_NOR_SEED"):
                os.environ.pop(name, None)
            if mode in ("fresh", "fresh_then_seed"):
                os.environ["ZRUI_FRESH"] = "1"
            if mode in ("seed", "fresh_then_seed"):
                os.environ["ZRUI_NOR_SEED"] = str(seed)
            if override:
                os.environ["ZRUI_FIRMWARE"] = str(alternate)
            if ready:
                inputs.private_file(record, data)
            work = root / f"control-{i}"
            work.mkdir(mode=0o700)
            log = work / "nor-settings.log"
            # Only this temporary token is mutable. The original server
            # overwrites its own settings log when a seed is provided.
            log.write_bytes(old)
            m = stock.ZRNativeMachine(
                "never-start",
                work,
                english=False,
                lens_attached=False,
                card_inserted=False,
            )
            result = log.read_bytes() if log.exists() else None
            expected = {
                "fresh": None,
                "saved": old,
                "seed": seed.read_bytes(),
                "fresh_then_seed": seed.read_bytes(),
            }[mode]
            s.need(result == expected and m.proc is None, "设置记录的顺序不符。")
            outcome = {
                "settings": mode,
                "record": ready,
                "main_override": override,
                "settings_source": (
                    "empty" if result is None else "prior" if result == old else "seed"
                ),
            }
            try:
                argv = m._build_argv(work)[0]
            except FileNotFoundError as exc:
                s.need(not ready and str(record) in str(exc), "前端缺少未知输入。")
                outcome["command"] = "missing_record"
            else:
                actual = [v for v in argv if v.startswith("loader,")]
                prop = host.properties(argv)
                s.need(
                    ready
                    and record.read_bytes() == data
                    and host.value(argv, "-kernel")
                    == str(alternate if override else standard)
                    and actual == [v for v in args if v.startswith("loader,")]
                    and len(actual) == 10
                    and prop[layout.PDAF]
                    == prop[board.LV]
                    == prop["zr-orientation-fixture"]
                    == "on"
                    and list(folder.iterdir()) == [record],
                    "设置、清单或资源路径不符。",
                )
                outcome.update(
                    command="assembled_only",
                    loaders=len(actual),
                    pdaf=True,
                    lv=True,
                    main_exists=standard.exists() or alternate.exists(),
                )
                record.unlink()
            groups.append(outcome)
        return {
            "cases": groups,
            "generated_main": False,
            "created_body_inputs": 0,
            "started": False,
        }


def overlaps(mapping):
    records = {}
    for revision in models.PINS:
        rows = models.synthesize(revision)
        matched = []
        ends = 0
        for begin, n, digest in rows:
            for p in mapping.regions:
                covered = min(begin + n, p.address + p.length) - max(begin, p.address)
                if covered > 0:
                    matched.append((p.label, covered))
                    ends += int(n == 4 and digest == s.sha(b"ENDM"))
        records[revision] = {
            "files": len(rows),
            "any_intersection": sorted({k for k, _ in matched}),
            "overlap_bytes": sum(n for _, n in matched),
            "touching_fields": len(matched),
            "of_them_terminators": ends,
            "copied_to_zr": False,
        }
    return records


def early_layout(mapping):
    """Check if the inventory listed a group origin instead of an item origin."""
    note = ref.pinned(ref.INPUTS)
    old = {}
    for line in note.splitlines():
        if "target Flash" in line and "item09-default" in line:
            old[9] = int(re.search(r"target Flash .(0x[0-9a-f]+)", line)[1], 0)
        if (
            line.startswith(("  - Resource ", "  - Integrity items "))
            and "Flash" in line
        ):
            left, right = line.split("Flash", 1)
            items = re.findall(r"`(0x[0-9A-Fa-f]{2})`", left)
            addrs = re.findall(r"`(0x[0-9A-Fa-f]{8})`", right.split(";")[0])
            for num, addr in zip(items, addrs, strict=False):
                if int(num, 0) in profile.UI:
                    old[int(num, 0)] = int(addr, 0)
    before = next(r.address for r in mapping.regions if r.label == "14_front")
    shift = {
        b.label: b.address - old[b.number]
        for b in mapping.pr.banks
        if b.address != old[b.number]
    }
    s.need(
        set(old) == set(profile.UI) and shift == {"43": 256} and old[0x43] == before,
        "早期清单与登记位置的差异已改变。",
    )
    return {
        "same_position": 7,
        "different_item_offset": shift,
        "early_43_matches_group_14": True,
        "packing_and_current_loader_agree": True,
    }


def scope(mapping):
    rows = {}
    for n in layout.FIVE:
        parts = [r for r in mapping.regions if r.number == n]
        rows[f"{n:02X}"] = {
            "bytes": sum(r.length for r in parts),
            "head": sum(r.length for r in parts if r.kind == "head"),
            "unprovided": sum(r.length for r in parts if r.kind == "unknown"),
            "other_fixed": sum(r.length for r in parts if r.kind in ("tail", "fixed")),
        }
    lv = ref.pinned(ref.LV)
    old = next(x for x in ref.registry() if x.number == 0x0D)
    return {
        "roles": rows,
        "early_inventory": early_layout(mapping),
        "unprovided_bytes": sum(r["unprovided"] for r in rows.values()),
        "lv": {
            "first_slot_matches_legacy_bank": True,
            "second_slot_separate": True,
            "old_content": old.declared,
            "current_zero_area": layout.macro(lv, "ZR_NOR_LV_DATA"),
            "bank_size": old.length,
        },
        "pdaf": {
            "outer_group": "14",
            "marker_bytes": sum(r.length for r in mapping.regions if r.number == 0x14),
            "inner_resource": "43",
            "overwrites_inner_resource": False,
        },
    }


def run():
    mapping = layout.read(s.inventory(s.read_public(BUILDER)))
    with s.dependencies() as (_, prepare, specs):
        s.need(
            layout.read(specs, prepare=prepare) == mapping,
            "单独从 zr-gui 得到的菜单参数和八项范围与旧资料不一致。",
        )
    return {
        "schema": "zr-five-authors/1",
        "history": chronology(),
        "gui": stock_paths(),
        "layout": scope(mapping),
        "z8": overlaps(mapping),
        "customer_data_opened": False,
        "guest_started": False,
    }


def fresh():
    """Reproduce path handling using public files only, independent of local caches."""
    s.need(sys.flags.isolated and sys.dont_write_bytecode, "需要隔离的 Python。")
    with tempfile.TemporaryDirectory(prefix="zr-model-public-", dir="/tmp") as tmp:
        root = Path(tmp)
        for target in (public.XLAB_HISTORY, public.GUI_HISTORY, public.PUBLIC[2]):
            print("核对公开修订  " + target[1], file=sys.stderr, flush=True)
            public.fetch(root, target)
        with public.sources_only(root):
            return run()
