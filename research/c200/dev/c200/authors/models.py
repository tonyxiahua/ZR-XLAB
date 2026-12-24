"""Run the two public Z8 synthetic-ROM generators in empty temp directories.

Only counts and intersection lengths leave this module. No synthetic file is
passed to the ZR loader or a camera application.
"""

import sys
import tempfile
from collections import Counter
from pathlib import Path
from types import SimpleNamespace

from dev.c200.authors import history as h
from dev.c200.native import source as s

PINS = {
    h.Z8_OLD: "5e14de68f3d8725a379d4e148d3204a8ac5e7fcb8764dc28bae63ba792e82a1b",
    h.Z8_HEAD: "f3d8fffba06a8f70f3bc6a2226f20eec3511378ee93631a06ac01e223453f870",
}


def synthesize(revision, *, blocks=None):
    s.need(sys.flags.isolated and sys.dont_write_bytecode, "需要隔离的 Python 入口。")
    raw = h.public(h.Z8, revision, "tools/rom_inputs.py", PINS[revision])
    with tempfile.TemporaryDirectory(prefix="zr-compare-", dir="/tmp") as temp:
        tool = Path(temp) / "rom_inputs.py"
        tool.write_bytes(raw)
        folder = Path(temp) / "model"
        folder.mkdir(mode=0o700)
        model = SimpleNamespace(out=folder, command=[], data={})
        s.load(tool, "z8_public_fixtures").attach(model)
        receipt = model.data["synthetic_rom_inputs"]
        s.need(
            receipt["hardware_calibration"] is False
            and receipt["guest_code_modified"] is False,
            "合成输入的声明已变化。",
        )
        rows = []
        for row in receipt["rows"]:
            file = folder / row["file"]
            s.need(
                file.parent == folder
                and s.digest(file, length=row["bytes"]) == row["sha256"],
                "合成输入与工具记录不符。",
            )
            rows.append((int(row["address"], 0), row["bytes"], row["sha256"]))
            if blocks is not None and row["bytes"] == 131072:
                data = s.read(file, limit=131072)
                blocks.append(
                    {
                        "terminator": data.endswith(b"ENDM"),
                        "nonzero_before_trailer": len(data[:-4]) - data[:-4].count(0),
                    }
                )
        s.need(len(rows) == len(list(folder.iterdir())), "合成文件数量不符。")
        return sorted(rows)


def disjoint(spans):
    end = 0
    for a, length in sorted(spans):
        s.need(
            type(a) is int and type(length) is int and a >= end and length > 0,
            "区间重叠或格式错误。",
        )
        end = a + length


def compare(rows, specs):
    disjoint((a, n) for a, n, _ in rows)
    disjoint((r.address, r.length) for r in specs)
    starts = exact = intersections = overlap = 0
    lengths = {r.length for r in specs}
    slots = set()
    for a, n, _ in rows:
        for spec in specs:
            b = spec.address
            starts += int(a == b)
            exact += int(a == b and n == spec.length)
            size = min(a + n, b + spec.length) - max(a, b)
            if size > 0:
                overlap += size
                intersections += 1
                slots.add(spec.name)
    return {
        "files": len(rows),
        "bytes": sum(n for _, n, _ in rows),
        "lengths": {str(n): c for n, c in Counter(n for _, n, _ in rows).items()},
        "same_length_files": sum(n in lengths for _, n, _ in rows),
        "same_base_pairs": starts,
        "same_base_and_length_pairs": exact,
        "intersections": intersections,
        "overlap_bytes": overlap,
        "overlapping_zr_files": len(slots),
        "overlapping_zr_roles": sorted({r.source for r in specs if r.name in slots}),
    }


def check():
    specs = s.inventory(s.read_public("tools/prepare_firmware.py"))
    observations = {}
    outputs = {}
    for ref, digest in PINS.items():
        a = synthesize(ref)
        b = synthesize(ref)
        s.need(a == b, "两次合成结果不一致。")
        outputs[ref] = set(a)
        observations[ref] = {
            **compare(a, specs),
            "source_sha256": digest,
            "two_runs_identical": True,
        }
    return {
        "zr_roles": {
            role: {
                "files": sum(r.source == role for r in specs),
                "bytes": sum(r.length for r in specs if r.source == role),
                "nonpadding_bytes": sum(
                    r.body_length for r in specs if r.source == role
                ),
            }
            for role in ("factory", "main", "generated")
        },
        "z8_versions": observations,
        "unchanged_z8_files": len(outputs[h.Z8_OLD] & outputs[h.Z8_HEAD]),
        "fed_to_zr": False,
        "calibration_record": False,
    }
