"""Split public declarations into fixed bytes and holes left at board reset.

Only QEMU loader destinations from the public definitions enter this module.
No lookup in any memory dump, body capture or proprietary firmware.
"""

import re
import subprocess
from dataclasses import dataclass, field
from itertools import pairwise

from dev.c200.d25 import compat, profile
from dev.c200.native import inputs
from dev.c200.native import source as s
from dev.c200.resources import lineage

FIVE = (0x13, 0x43, 0x56, 0x5A, 0x64)
PDAF = "zr-pdaf-model"
PDAF_SOURCE = "qemu/nikon-zr-pdaf.h"
PDAF_PIN = "17c50ae641b82c97ec57f112852cf9d7605e3e6bbf6d574b9691d1abcbb9162a"
LEVELS = ("off", "pdaf", "lv", "both")


@dataclass(frozen=True)
class Piece:
    number: int
    kind: str
    address: int
    length: int
    data: bytes | None = field(default=None, repr=False)

    @property
    def label(self):
        return f"{self.number:02X}_{self.kind}"

    @property
    def name(self):
        return self.label.lower() + ".bin"


@dataclass(frozen=True)
class Map:
    pr: profile.Profile
    regions: tuple[Piece, ...]
    # Board and entry locations are derived from published QEMU source, never a guest.
    entry: int
    base: int


def gui(name, digest):
    data = subprocess.run(
        [
            "/usr/bin/git",
            "--no-replace-objects",
            "-C",
            s.GUI,
            "cat-file",
            "blob",
            s.COMMIT + ":" + name,
        ],
        capture_output=True,
        check=True,
        timeout=20,
        env={**s.CLEAN, "GIT_NO_LAZY_FETCH": "1"},
    ).stdout
    s.need(s.sha(data) == digest, "公开模型源码与固定版本不同。")
    return data.decode()


def macro(text, name):
    groups = re.findall(
        "^#define " + name + r"\s+(0x[0-9a-fA-F]+)[Uu]\b", text, re.MULTILINE
    )
    s.need(len(groups) == 1, "公开模型的字段不唯一。")
    return int(groups[0], 0)


def split(pr, specs):
    """Only fixed markers and suffixes can have data, never the interior."""
    result = []
    for bank, parts in compat.groups(pr, specs).items():
        n = bank.number
        if n == 9:
            result.append(Piece(n, "main", bank.address, bank.length))
            continue
        for part in parts:
            if part.source == "generated":
                blob = inputs.public_template(part)
                result.append(Piece(n, "fixed", part.address, len(blob), blob))
                continue
            s.need(
                part.source == "factory"
                and n in FIVE
                and len(part.marker) < part.body_length,
                "机身项声明不符合预期。",
            )
            size = len(part.marker)
            if size:
                result.append(Piece(n, "head", part.address, size, part.marker))
            result.append(
                Piece(n, "unknown", part.address + size, part.body_length - size)
            )
            count = part.length - part.body_length
            if count:
                fill = 0 if n == 0x56 else 255
                s.need(count >= 4, "尾部长度不足。")
                tail = bytes([fill]) * (count - 4) + b"ENDM"
                s.need(s.sha(tail) == part.suffix_digest, "尾部与原版工具声明不符。")
                result.append(
                    Piece(n, "tail", part.address + part.body_length, count, tail)
                )
    return tuple(result)


def check(regions, banks):
    s.need(tuple(b.number for b in banks) == profile.UI, "旧菜单组合有变。")
    for bank in banks:
        start = bank.address
        for p in sorted(
            (p for p in regions if p.number == bank.number), key=lambda p: p.address
        ):
            s.need(
                p.address == start
                and p.length > 0
                and (p.data is None) == (p.kind in ("unknown", "main"))
                and (p.data is None or len(p.data) == p.length),
                "已知区和留空区没有准确衔接。",
            )
            start += p.length
        s.need(start == bank.address + bank.length, "声明没有完全覆盖八项范围。")
    s.need(
        tuple(sorted(p.number for p in regions if p.kind == "unknown")) == FIVE
        and sum(p.length for p in regions if p.kind == "head") == 25
        and sum(p.length for p in regions if p.kind == "unknown") == 2_494_687,
        "五项机身区间发生变化。",
    )


def read(specs, *, prepare=None):
    # History is consulted only for the independent provenance comparison.
    pr = profile.read() if prepare is None else compat.gui_profile(prepare, specs)
    core = split(pr, specs)
    check(core, pr.banks)
    board = lineage.pinned(lineage.BOARD)
    pdaf = gui(PDAF_SOURCE, PDAF_PIN)
    lv = lineage.pinned(lineage.LV)
    base = int(
        re.search(
            r"memory_region_add_subregion\(mem, (0x[0-9a-fA-F]+), &s->image_ram\);",
            board,
        )[1],
        0,
    )
    entry = int(
        re.search(
            r"load_image_targphys\(machine->kernel_filename, (0x[0-9a-fA-F]+),", board
        )[1],
        0,
    )
    a = base + macro(pdaf, "ZR_PDAF_NOR_GROUP14_OFF")
    z = base + macro(pdaf, "ZR_PDAF_NOR_GROUP14_END")
    pos = next(b for b in pr.banks if b.number == 0x43)
    s.need(
        z + 4 - a == 655_360
        and a + 256 == pos.address
        and pos.length == 256
        and pos.address + pos.length <= z,
        "姿态项和对焦模型共用分组的范围不同。",
    )
    start = base + macro(lv, "ZR_NOR_LV_COPY0")
    end = base + macro(lv, "ZR_NOR_LV_COPY1")
    size = macro(lv, "ZR_NOR_LV_SIZE")
    if prepare is None:
        registered = lineage.registry()
        bank = next(b for b in registered if b.number == 0x0D)
        s.need(
            start == bank.base
            and size == bank.length
            and not any(
                b.base < end + size and end < b.base + b.length for b in registered
            ),
            "实时取景模型与历史 0D 范围不同。",
        )
    s.need(
        size == 655_360
        and end > start + size
        and not any(
            part.address < pos + size and pos < part.address + part.length
            for pos in (start, end)
            for part in specs
        ),
        "实时取景副本位置与现版资源区冲突。",
    )
    extras = (
        Piece(0x14, "front", a, 4),
        Piece(0x14, "back", z, 4),
        Piece(0x0D, "copy1", start + size - 8, 8),
        Piece(0x0D, "copy2", end + size - 8, 8),
    )
    regions = tuple(sorted(core + extras, key=lambda p: p.address))
    s.need(
        base <= entry
        and entry + s.MAIN_SIZE <= regions[0].address
        and regions[-1].address + regions[-1].length <= base + 128 * 1024**2
        and len({p.name for p in regions}) == len(regions)
        and all(u.address + u.length <= v.address for u, v in pairwise(regions)),
        "固定实验区域可能重叠。",
    )
    return Map(pr, regions, entry, base)


def public_parts(layout, chosen):
    s.need(type(chosen) is int and 0 <= chosen < 32, "只允许五项组合编号。")
    selected = {v for i, v in enumerate(FIVE) if chosen & (1 << i)}
    return tuple(
        r
        for r in layout.regions
        if r.data is not None and (r.number in selected or r.number in (0x50, 0x62))
    )
