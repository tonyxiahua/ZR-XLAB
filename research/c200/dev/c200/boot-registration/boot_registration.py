# SPDX-License-Identifier: GPL-2.0-or-later
"""Bind a private, cold PHOTO session to QEMU's initial loader registrations.

No card, guest inspection, input preparation or stored command execution.
Only the process-local aggregate enters the child environment. Never publish
this value, the originating machine's files or a run directory.
"""
import hashlib
import os
from itertools import pairwise
from pathlib import Path

import c200_inputs
import identity

_ENV = "ZR_XLAB_MENU_ROMS"
_OK = "xlab-zr-registered-v1"
_BARS = "93cb9fb7747f69d22c0b2d191507afd706971be85d523d7a81d2a3317afcc60a"
_COUNTERS = ("monitors", "writes", "reads", "samples")
PROPS = (_OK, "zr-orientation-fixture", "zr-orientation-state",
         "zr-nor-lv-section-model", "zr-nor-lv-section-framed", "statistics-state")


def require_host(binary: Path) -> None:
    """Fail early on pre-registration builds. The live QOM property is required too."""
    host = binary.read_bytes()
    if not all(p.encode("ascii") in host for p in (_OK, _ENV, "ZR-XLAB-menu-roms/1")):
        raise ValueError("Rebuild the PHOTO menu host with boot registration")


def bind(argv: list[str], inputs: dict, env: dict) -> None:
    """Set an expected aggregate for this launch only, after all option rewriting."""
    if (_ENV in env or argv.count("-kernel") != 1 or argv[-1] == "-kernel"
            or argv.count("-M") != 1 or "-machine" in argv or argv[-1] == "-M"
            or not argv[argv.index("-M") + 1].startswith("nikon-zr-lab,")):
        raise ValueError("Expected one ZR PHOTO machine and one stock MAIN")
    image = Path(argv[argv.index("-kernel") + 1])
    flags = identity.machine_flags(argv)
    bars = Path(flags.get("statistics-raw", ""))
    root = bars.parent
    if (not image.is_absolute() or not bars.is_absolute() or bars.name != "bars.raw"
            or any(flags.get(k) != "on" for k in ("bootstrap-fixtures", "i2c-fixture",
                    "zr-orientation-fixture", "zr-nor-lv-section-model", "statistics-model"))):
        raise ValueError("Need the stock PHOTO orientation, live view and statistics models")
    slots = c200_inputs.ROMS
    layout = c200_inputs.layout
    prepared = layout.command(root, image, slots)
    wanted = [s for s in prepared if s.startswith("loader,")]
    actual = [s for prev, s in pairwise(argv) if prev == "-device"]
    if len(slots) != 10 or actual != wanted or argv[-1] == "-device":
        raise ValueError("Need the exact ten raw loaders, in order and without other devices")
    c200_inputs.stock(image)
    # Re-open the files even if the upstream startup cache is active.
    hashes = {}
    for name, length in c200_inputs.FILES.items():
        path = root / name
        if not path.is_file() or path.stat().st_size != length:
            raise ValueError("Missing or resized PHOTO input")
        hashes[name] = identity.sha256(path)
    if (inputs.get("main_sha256") != layout.MAIN_SHA256 or inputs.get("roms") != len(slots)
            or hashes["bars.raw"] != _BARS
            or inputs.get("bundle_sha256") != c200_inputs.group_digest(hashes)):
        raise ValueError("Selected PHOTO files or the fixed colour bars changed")
    rows = [(0x40160000, "K", layout.MAIN_SIZE, image, layout.MAIN_SHA256)]
    rows.extend((addr, "R", size, root / name, hashes[name]) for name, addr, size in slots)
    stream = hashlib.sha256(b"ZR-XLAB-menu-roms/1\n")
    end = 0
    for addr, role, length, path, digest in sorted(rows):
        if addr < end or length <= 0 or addr + length >= 1 << 64:
            raise ValueError("Overlapping or out-of-range PHOTO loader")
        end = addr + length
        path_id = hashlib.sha256(os.fsencode(path)).hexdigest()
        row = f"{role} {addr:016x} {length:016x} {path_id} {digest}\n"
        stream.update(row.encode("ascii"))
    env[_ENV] = stream.hexdigest()


def observed(qom: dict) -> dict:
    """Retain only booleans and decimal counters. Model activity can be zero."""
    pose = qom["zr-orientation-state"]
    stats = qom["statistics-state"]
    framed = qom["zr-nor-lv-section-framed"]
    if (qom[_OK] is not True or qom["zr-orientation-fixture"] is not True
            or qom["zr-nor-lv-section-model"] is not True or type(framed) is not bool
            or not isinstance(pose, dict) or pose.get("enabled") is not True
            or pose.get("identity_verified") is not False
            or pose.get("physical_protocol_verified") is not False):
        raise RuntimeError("Inconsistent initial registration or orientation model")
    if (not isinstance(stats, dict) or stats.get("enabled") is not True
            or stats.get("full_isp") is not False or stats.get("source_sha256") != _BARS
            or type(stats.get("source_samples")) is not int
            or stats["source_samples"] != 6016 * 4016):
        raise RuntimeError("Expected the fixed PHOTO statistics input in QEMU")
    if (any(type(pose.get(k)) is not int or not 0 <= pose[k] < 1 << 64 for k in _COUNTERS)
            or pose["samples"] > pose["reads"]):
        raise RuntimeError("Inconsistent orientation counters")
    return {"registered": qom[_OK], "bars_match": stats["source_sha256"] == _BARS,
            "pose_enabled": pose["enabled"], "lv_framed": framed,
            **{k: str(pose[k]) for k in _COUNTERS}}


def receipt(before: dict, after: dict, started: int, finished: int) -> dict:
    if (any(int(after[k]) < int(before[k]) for k in _COUNTERS)
            or int(after["samples"]) - int(before["samples"]) > int(after["reads"]) - int(before["reads"])
            or (before["lv_framed"] and not after["lv_framed"])):
        raise RuntimeError("Registration observations changed inconsistently")
    return {"version": 1, "roms": 11, "started_ns": str(started), "finished_ns": str(finished),
            "before": before, "after": after}
