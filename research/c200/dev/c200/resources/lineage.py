"""Join published resource declarations by range, never by a name alone.

All historical material is read as text from a fixed revision. No application,
body capture, registry image or previous QEMU session is opened or recreated.
"""

import ast
import json
import re
import subprocess
from dataclasses import dataclass

from dev.c200.authors import history as h
from dev.c200.authors import models
from dev.c200.native import inputs
from dev.c200.native import source as s

BASE = "f80ad885131dbbaabd9d6292f7b83b951af68157"
TABLE = "tools/zr_c200_resources.py"
UI = "tools/zr_mcu_peer.py"
VIDEO = "tools/zr_video_fixtures.py"
SESSION = "tools/zr_qemu_session.py"
NOTE = "notes/sessions/2026-11-29-d2-5-firmware-version-page.md"
HUD = "notes/sessions/2026-11-29-d2-4-shooting-ui.md"
FULL = "notes/sessions/2026-11-29-c3-and-d1-qemu-boot.md"
DIAGNOSIS = "docs/open-gate-c200-plan.md"
FRAMES = "tools/zr_mcu_frames.py"
DELIVER = "tools/zr_mcu_deliver.py"
EARLY = "docs/zr-qemu-c200-boot.md"
INPUTS = "docs/zr-qemu-c200-inputs.md"
RESOURCE_TESTS = "tests/test_zr_c200_resources.py"
OWNER = "notes/sessions/2026-11-29-owner-decisions-single-pass.md"
D20 = "notes/sessions/2026-11-29-d2-0-diagnosis.md"
REBUILD = "notes/sessions/2026-11-29-c200-opengate-toolchain.md"
PROFILE_SET = "c44adc079bb035eea0a28c5b46c8cb512f49ae5393e7121f14ff43f0fee4224b"
DRIVER = "b1fd3d330a138492ce5cbfa33ed4ad652a63d24918fca1145453dce61be7bf32"
PEER = "8ebdcb3137f840fff97300f4ad3f2d72137555e071aa15a796618bbda727d1ed"
BOARD = "qemu/nikon-z9-lab.c"
LV = "qemu/nikon-zr-nor-lv-section.h"
ZR = "qemu/nikon-zr-lab.c"
PINS = {
    TABLE: "921f96cdf47e891bcd09f88893b4c0c2ed3b1994e74aef4eda3a2e6a5fa816a7",
    UI: "3333ea535bbdbbbf3982d320f5dd5c3788c47eacf3e62f46a1c82af4eb63f5f9",
    VIDEO: "76c4a8210d2bdc6f11ea3394369cc6f3401bc8c8d68a1f121da4b89335e296a9",
    SESSION: "8959aadd004d81c8ee5a90ae0172758d2e010fff73b05cc797d282113a28464a",
    NOTE: "2f36806ebd5e90d28afc4f31ee4d39d93030899000e39db8ac787cebacea4614",
    HUD: "d536fcc2bc34f23c7331f0877fc312c9125bc710210ec2300f9f0144c444773b",
    FULL: "4491d3a41f23c86244380254a71244402d89cc3d1802661906436ea9926519cf",
    DIAGNOSIS: "65052586f600a04523fa72458044537c32d25729190b5e8d3b328a01dd915fe1",
    FRAMES: "f5175a3f63b2d0e964993cbc9673f071ff0c8a62a2e26fd17f11b364d2a90457",
    DELIVER: "f369a5c904b5b8414089ac41a187e33deaf8a1e1f57debf58db6624ab2cdc95f",
    EARLY: "d9ac6c6872d2e61ddc823dcd871488eed413ac05f975554abe7f155f1f107bb0",
    INPUTS: h.NOTES_SHA,
    RESOURCE_TESTS: "1fec3243bec68ca018274aafe315bf07621b8f988be659b11c2f5d449c56ec7b",
    OWNER: "0bd6b2df8d8f2d2832d723ea217cc72064390436a98972e97dcdc4055964cbcb",
    D20: "066c5693aedfb16bb6add9aac6913fdb989730bf68a9dabea4fa231e2d3a570a",
    REBUILD: "2bd4fc9f417f918d8316bab3834b3d16286e939e4850ab3e57658f80e1065f02",
    ZR: "ac1919fb922aed4eb04c630f831ecdea21a23098b132ba59a829d966eabb2b46",
    LV: "532cb6b57f7fa46c4433a0b800b2e9f11e249237f979a34b34eeb44951517017",
    BOARD: "8a928c14438a8c83a2300d83513505124aee6a61171d63f191e4d037bb33ff06",
}


def pinned(path):
    s.need(path in PINS, "未登记的源码资料。")
    gui = path in (ZR, LV, BOARD)
    data = subprocess.run(
        [
            "/usr/bin/git",
            "--no-replace-objects",
            "-C",
            s.GUI if gui else s.ROOT,
            "cat-file",
            "blob",
            (s.COMMIT if gui else BASE) + ":" + path,
        ],
        env={**s.CLEAN, "GIT_NO_LAZY_FETCH": "1"},
        check=True,
        capture_output=True,
        timeout=18,
    ).stdout
    s.need(s.sha(data) == PINS[path], "公开源码指纹不符。")
    return data.decode()


def declaration(source, name):
    found = []
    for node in ast.parse(source).body:
        if isinstance(node, (ast.AnnAssign, ast.Assign)):
            targets = node.targets if isinstance(node, ast.Assign) else [node.target]
            if any(isinstance(t, ast.Name) and t.id == name for t in targets):
                found.append(node.value)
    s.need(len(found) == 1, "公开声明缺失或重复。")
    return found[0]


@dataclass(frozen=True)
class Area:
    number: int
    label: str
    base: int
    length: int
    declared: int


def registry():
    table = declaration(pinned(TABLE), "C200_RESOURCES")
    entries = []
    for element in table.elts:
        s.need(
            isinstance(element, ast.Call) and element.func.id == "ResourceSpec",
            "旧版清单格式已变化。",
        )
        item, _, label, base, length, content = map(ast.literal_eval, element.args[:6])
        entries.append(Area(item, label, base, length, content))
    s.need(len(entries) == len({r.number for r in entries}) == 12, "记录项目不完整。")
    return entries


def profiles():
    sets = []
    for path, name in [(UI, "UI_ROM_IDS"), (VIDEO, "VIDEO_ROM_IDS")]:
        values = ast.literal_eval(declaration(pinned(path), name))
        s.need(
            len(set(values)) == len(values) and all(type(n) is int for n in values),
            "配置编号无效。",
        )
        sets.append(set(values))
    ui, video = sets
    records = [l for l in pinned(NOTE).splitlines() if "**ROM profile:**" in l]
    s.need(len(records) == 1 and "\x60ui\x60" in records[0], "历史记录缺少 UI 配置。")
    ids = [int(n, 16) for n in re.findall(r"0x[0-9a-fA-F]+\b", records[0])]
    s.need(set(ids) == ui and len(ids) == len(ui), "历史选择与源代码不符。")
    # Check the published session actually filters the listed IDs in its file loop.
    peer = pinned(UI)
    s.need(
        'elif args.rom_profile == "ui":' in peer
        and "include_ids = set(UI_ROM_IDS)" in peer
        and "include_ids=include_ids," in peer,
        "未确认旧版菜单筛选条件传入。",
    )
    text = pinned(SESSION)
    s.need(
        "if self.include_ids is not None and int(key, 16) not in self.include_ids:\n                continue"
        in text,
        "找不到旧版清单筛选条件。",
    )
    return ui, video


def within(r, area):
    return area.base <= r.address and r.address + r.length <= area.base + area.length


def join(specs, entries, ui, video):
    models.disjoint((r.address, r.length) for r in specs)
    models.disjoint((a.base, a.length) for a in entries)
    s.need(
        len({r.name for r in specs}) == len(specs) > 0
        and len({a.number for a in entries}) == len(entries) > 0,
        "清单编号或文件名重复。",
    )
    s.need(
        all(
            type(a.number) is int
            and 0 <= a.number <= 255
            and type(a.declared) is int
            and 0 < a.declared <= a.length
            for a in entries
        )
        and all(
            r.source in ("generated", "main", "factory")
            and type(r.body_length) is int
            and 0 <= r.body_length <= r.length
            and (r.body_length == 0) == (r.source == "generated")
            for r in specs
        ),
        "资源种类或内容长度不合法。",
    )
    groups = {}
    for spec in specs:
        matches = [a for a in entries if within(spec, a)]
        s.need(len(matches) == 1, "加载项没有唯一的旧版对应区间。")
        groups.setdefault(matches[0], []).append(spec)
    s.need(
        {a.number for a in groups} == video and ui <= video, "历史配置覆盖范围不符。"
    )
    rows = []
    for area, files in sorted(groups.items(), key=lambda x: x[0].number):
        s.need(
            sum(r.length for r in files) == area.length, "加载项未完整覆盖历史区间。"
        )
        rows.append(
            {
                "item": f"{area.number:02X}",
                "role_in_source": area.label,
                "listed_in_ui": area.number in ui,
                "listed_in_video": area.number in video,
                "bank_bytes": area.length,
                "declared_content_bytes": area.declared,
                "body_from_camera": sum(
                    r.body_length for r in files if r.source == "factory"
                ),
                "body_from_main": sum(
                    r.body_length for r in files if r.source == "main"
                ),
                "public_bytes": sum(r.length - r.body_length for r in files),
                "loaders": {r.name: r.source for r in files},
                "necessity_for_native_menu": "unmeasured",
            }
        )
    return rows


def live_view(specs, entries):
    header = pinned(LV)
    board = pinned(BOARD)

    def constant(key):
        return int(
            re.search(r"#define ZR_NOR_LV_" + key + r"\s+(0x[0-9a-fA-F]+)u", header)[1],
            0,
        )

    base = int(re.search(r"address - (0x[0-9A-Fa-f]+)", header)[1], 0)
    copies = [base + constant(k) for k in ("COPY0", "COPY1")]
    size = constant("SIZE")
    area = next(row for row in entries if row.number == 0x0D)
    s.need(area.base == copies[0] and area.length == size, "实时取景模型和旧表不一致。")
    models.disjoint(
        [(c, size) for c in copies] + [(r.address, r.length) for r in specs]
    )
    s.need(
        "zr_nor_lv_section_frame" in board and "zr-nor-lv-section-framed" in board,
        "未匹配实时取景模型。",
    )
    return {
        "item": "0D",
        "copies": len(copies),
        "bytes_each": size,
        "overlap_with_zr_loaders": 0,
        "first_matches_historical_area": True,
        "physical_calibration": False,
    }


def historical_boot():
    text = pinned(EARLY)
    supplied = next(row for row in text.splitlines() if "**Inputs loaded:**" in row)
    missing = supplied.partition("Missing external captures")[2]
    s.need(
        "item09-default-rom" in supplied
        and "eg2210_0200i0.b" in supplied
        and all(
            "\x60" + n + "\x60" in missing
            for n in ("0x64", "0x0C", "0x13", "0x43", "0x50", "0x62")
        )
        and "left absent" in missing
        and "\x600x50\x60..\x600x62\x60" in missing,
        "无法核实早期加载场景。",
    )
    labels = [
        "4-core SMP RTOS init",
        "UI language init",
        "Graphics, LCD control",
        "Orientation sensor I2C3 setup",
        "RUN_STATE_DEBUG",
    ]
    positions = [text.index(label) for label in labels]
    rebuilt = pinned(REBUILD)
    s.need(
        positions == sorted(positions)
        and "zr_orientation_written" in text
        and "Stage 2" in text
        and "did not run" in text
        and "zr_orientation_transfer()" in rebuilt
        and "booted past" in rebuilt,
        "早期运行和后续重编记录不匹配。",
    )
    return {
        "reported_only": True,
        "reported_main": True,
        "listed_resource_ids": ["09"],
        "reported_body_file_count": 0,
        "stages": ["scheduler", "language_init", "lcd_setup", "sensor_setup"],
        "reported_stop": "unmodeled_orientation_read",
        "menu_seen_in_this_run": False,
        "subsequent_local_board_rebuild_reported": True,
        "matches_gui_board_proven": False,
    }


def count_profiles(profiles):
    args = {
        name: data["arguments"]
        for name, data in profiles.items()
        if "arguments" in data
    }
    s.need(
        all(
            isinstance(d, dict)
            and d.get("device_input") == "hardware-captured"
            and d.get("orientation_input") == "hardware-captured"
            and d.get("orientation_peer") is True
            and d.get("resource_group_input") == "diagnostic-ENDM"
            and d.get("resource_integrity_input") == "diagnostic-ENDM"
            for d in args.values()
        ),
        "旧配置的静态和实时输入不符。",
    )
    omitted = sorted(
        name for name, v in args.items() if "sequence_resource_input" not in v
    )
    supplied = sum(
        v.get("sequence_resource_input") == "captured-primary-with-framing"
        for v in args.values()
    )
    s.need(
        len(args) == 14
        and supplied == 12
        and omitted == ["zr-landscape-english.json", "zr-landscape-raw.json"],
        "旧配置的序列资源输入不符。",
    )
    return {
        "profiles_with_arguments": len(args),
        "both_orientation_inputs": len(args),
        "declared_sequence_resource": supplied,
        "no_sequence_declaration": omitted,
    }


def prior_profiles():
    directory = "tools/zr/profiles"
    names = (
        h.git(h.ZR, "ls-tree", "-r", "--name-only", h.BASE, directory)
        .decode()
        .splitlines()
    )
    s.need(
        len(names) == 20
        and all(re.fullmatch(directory + r"/[\w-]+\.json", p) for p in names),
        "旧配置目录已变化。",
    )
    files = {p: h.git(h.ZR, "cat-file", "blob", h.BASE + ":" + p) for p in names}
    manifest = json.dumps(
        {p: s.sha(d) for p, d in files.items()}, sort_keys=True, separators=(",", ":")
    )
    s.need(s.sha(manifest.encode()) == PROFILE_SET, "旧配置指纹不匹配。")
    prior = count_profiles(
        {
            p.split("/")[-1]: json.loads(d, object_pairs_hook=inputs.unique)
            for p, d in files.items()
        }
    )
    source = h.public(h.ZR, h.BASE, "tools/zr/zr_orientation_input.py", DRIVER).decode()
    items = [row[0] for row in ast.literal_eval(declaration(source, "ITEMS"))]
    peer = h.public(h.ZR, h.BASE, "tools/zr/probe_zr_mcu.py", PEER).decode()
    s.need(
        items == [0x18, 0x43]
        and "if args.sequence_resource_input:\n        from zr_resource0c_input import attach"
        in peer
        and "if args.orientation_input:\n        from zr_orientation_input import attach"
        in peer
        and "if args.orientation_peer:" in peer,
        "旧版参数和实时设备声明不匹配。",
    )
    group = next(
        l for l in pinned(INPUTS).splitlines() if "Resource group \x600x13\x60" in l
    )
    s.need(
        "includes \x600x18\x60 and \x600x22\x60" in group, "C 2.00 旧分组声明不匹配。"
    )
    return {
        "parent": h.BASE,
        "profile_version": "C 1.11",
        "read_only_source": True,
        **prior,
        "orientation_items": [f"{i:02X}" for i in items],
        "c200_group_containing_18": "13",
        "c200_usage_proven": False,
    }


def check():
    specs = s.inventory(s.read_public("tools/prepare_firmware.py"))
    entries = registry()
    ui, video = profiles()
    rows = join(specs, entries, ui, video)
    ui_files = {
        p: role
        for row in rows
        if row["listed_in_ui"]
        for p, role in row["loaders"].items()
    }
    return {
        "legacy_ref": BASE,
        "zr_gui_ref": s.COMMIT,
        "declared_items": len(entries),
        "ui_id_count": len(ui),
        "video_id_count": len(video),
        "reported_ui_ids_match_source": True,
        "video_only_ids": sorted(f"{n:02X}" for n in video - ui),
        "mapped_ui_loaders": len(ui_files),
        "mapped_ui_camera_files": sum(role == "factory" for role in ui_files.values()),
        "mapped_ui_camera_bytes": sum(
            r["body_from_camera"] for r in rows if r["listed_in_ui"]
        ),
        "roles": rows,
        "prior_profiles": prior_profiles(),
        "early_boot": historical_boot(),
        "live_view": live_view(specs, entries),
        "camera_application_replayed": False,
        "ui_layout_equivalence_proven": False,
    }
