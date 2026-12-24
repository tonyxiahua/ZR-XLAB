"""Differential tests for two published reset timers; no guest, media or live inputs.

Only a self-authored comparison kernel runs. The deliberately misplaced six-byte
marker and guards in this file are never exported to the application launcher.
"""

from itertools import groupby, product

from dev.c200.d25 import qualify
from dev.c200.native import host, inputs
from dev.c200.native import source as s
from dev.c200.resources import board, lineage

from . import lab, layout, watch

CASES = ("off", "no_copy", "first", "second", "bad_counter", "bad_tail")
SCOPE = ("14_front", "43_head", "43_unknown", "14_back", "0D_copy1", "0D_copy2")


def shapes(mapping):
    spans = {r.label: r for r in mapping.regions}
    group = spans["14_front"].address
    capacity = spans["14_back"].address + 4 - group
    slots = tuple(spans[k].address + 8 - capacity for k in ("0D_copy1", "0D_copy2"))
    count = layout.macro(lineage.pinned(lineage.LV), "ZR_NOR_LV_DATA")
    marker = spans["43_head"].data
    s.need(
        (capacity, count, len(marker)) == (655360, 245926, 6)
        and slots[0] + capacity < slots[1]
        and slots[1] + capacity <= group
        and group + 256 == spans["43_head"].address,
        "测试分组重叠或超出范围。",
    )
    return slots, group, capacity, count, marker


def controls(shape, early, pdaf, case, *, expect_item):
    """A few ASCII markers exercise the two public models in blank virtual RAM."""
    slots, group, capacity, count, marker = shape
    s.need(case in CASES and (not expect_item or early), "未登记的对照。")
    parts = []

    def place(n, addr, data):
        parts.append(layout.Piece(n, f"control_{len(parts)}", addr, len(data), data))

    # Exercise both sides of the zeroed boundary on each copy.
    for slot in slots:
        place(0x0D, slot, b"A")
        place(0x0D, slot + count - 1, b"BC")
    if case in ("first", "second", "bad_counter", "bad_tail"):
        counter = 0xFFFFFFF1 if case == "bad_counter" else 8
        tag = b"TEST" if case == "bad_tail" else b"ENDM"
        place(
            0x0D,
            slots[int(case == "second")] + capacity - 8,
            counter.to_bytes(4, "little") + tag,
        )
    place(0x43, group + (0 if early else 256), marker)
    expected = {addr: bytearray(capacity) for addr in (*slots, group)}
    for part in parts:
        origin = next(k for k in expected if k <= part.address < k + capacity)
        index = part.address - origin
        expected[origin][index : index + part.length] = part.data
    replaced = case in ("no_copy", "bad_counter", "bad_tail")
    if replaced:
        expected[slots[0]][:count] = bytes(count)
        expected[slots[0]][-8:] = b"\x01\0\0\0ENDM"
    if pdaf:
        expected[group][:4] = b"MIIN"
        expected[group][-4:] = b"ENDM"
    runs = []
    for addr, contents in expected.items():
        if expect_item and addr == group:
            addr += 256
            contents = marker
        for byte, matched in groupby(contents):
            length = sum(1 for _ in matched)
            runs.append((addr, length, byte))
            addr += length
    return tuple(sorted(parts, key=lambda p: p.address)), runs, replaced


def cases():
    yield from ((*x, False) for x in product((False, True), (False, True), CASES))
    for pdaf in (False, True):
        yield True, pdaf, "no_copy", True


def run(*, header_data=None):
    local = qualify.read(qualify.ORDER, order=True)
    if header_data is None:
        header_data = watch.header()
    with s.dependencies() as (root, prepare, specs), host.isolated(root):
        mod = s.load(root / "zrui/server.py", "zr_timers_test")
        mapping = layout.read(specs, prepare=prepare)
        shape = shapes(mapping)
        board.compile_programs(root)
        plugin = watch.compile_counter(root, mapping, header_data)
        records = []
        for i, (early, pdaf, case, negative) in enumerate(cases()):
            work = root / f"timer-{i}"
            work.mkdir(mode=0o700)
            pieces, runs, changed = controls(
                shape, early, pdaf, case, expect_item=negative
            )
            for item in pieces:
                inputs.private_file(work / item.name, item.data)
            kernel = lab.assemble(work, root, runs)
            level = layout.LEVELS[int(pdaf) + 2 * int(case != "off")]
            pr = lab.prepared_profile(mapping, pieces, local, level)
            result = lab.exercise(mod, mapping, plugin, pr, work, kernel, None)
            actual = result.pop("coverage")
            for p in mapping.regions:
                n = p.length if p.label in SCOPE else 0
                if negative and p.number != 0x0D:
                    n = int(p.label == "43_head")
                s.need(
                    actual[p.label]
                    == {"loads": n, "bytes": n, "unique": n, "stores": 0},
                    "留空区域或分组对照提前中止。",
                )
            s.need(
                result["pose"] == [0 if negative else 2] * 3
                and result["models"] == [pdaf, changed]
                and result["frames"] == 0,
                "测试标识、分组定时器或边界不匹配。",
            )
            records.append(
                dict(
                    result,
                    placement="inventory" if early else "loader",
                    lv=case,
                    pdaf=pdaf,
                    require_item=negative,
                )
            )
    return {
        "schema": "zr-five-boundary/1",
        "board_sha256": local[1]["timed"],
        "counter_source": watch.PLUGIN_PIN,
        "guest": "own_arm_only",
        "records": records,
        "positive_bytes_each": 3 * shape[2],
        "camera_application_started": False,
        "native_menu_confirmed": False,
    }
