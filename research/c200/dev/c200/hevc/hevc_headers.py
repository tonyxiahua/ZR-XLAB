# SPDX-License-Identifier: GPL-2.0-or-later
"""Read-only checks for a closed, local MOV and its matching host log.

This path checks the output of this particular x265 experiment. It cannot
identify a camera, a transfer curve, optical precision or sensor throughput.
"""
from __future__ import annotations

import hashlib
import json
import re
import subprocess
import sys
from collections import Counter
from fractions import Fraction
from itertools import accumulate
from pathlib import Path
from typing import Any, BinaryIO

Record = dict[str, Any]
TRACE = re.compile(
    r"XLAB_HEVC10 seq=([0-9]{1,20}) pts=([0-9]{1,20}) coded=([0-9]{1,4})x([0-9]{1,4}) "
    r"visible=([0-9]{1,4})x([0-9]{1,4}) rate=([0-9]{1,7})/([0-9]{1,7}) "
    r"floor=([0-9]{1,2}) requested=([0-9]{1,2}) high=([01]) "
    r"early_skip=([01]) headers=([a-f0-9]{64}) vcl=([a-f0-9]{64})(?=[ \t]*\r?$)", re.MULTILINE
)
# (MaxLumaPs, MaxLumaSr) indexed by the bits reported by the decoder, not
# the host's encoder option. These do not cover DPB, CPB, bit rate or slices.
LIMITS = {
    30: (36864, 552960), 60: (122880, 3686400), 63: (245760, 7372800),
    90: (552960, 16588800), 93: (983040, 33177600),
    120: (2228224, 66846720), 123: (2228224, 133693440),
    150: (8912896, 267386880), 153: (8912896, 534773760), 156: (8912896, 1069547520),
    180: (35651584, 1069547520), 183: (35651584, 2139095040), 186: (35651584, 4278190080),
}


def _floor(stream: Record, rate: Fraction) -> int:
    w, h = stream["coded_width"], stream["coded_height"]
    if (not 0 < stream["width"] <= w <= 8192 or not 0 < stream["height"] <= h <= 8192
            or (w | h | stream["width"] | stream["height"]) & 1 or stream.get("has_b_frames") != 0):
        raise ValueError("Unexpected picture extent or reordering")
    if (stream.get("color_range") != "pc" or stream.get("color_space") != "bt709"
            or stream.get("chroma_location") != "center"
            or any(stream.get(k) not in (None, "unknown", "unspecified")
                   for k in ("color_transfer", "color_primaries"))):
        raise ValueError("MOV colour tags conflict with the unlabelled full-range experiment")
    for level, (pixels, samples) in LIMITS.items():
        if w * h <= pixels and max(w, h) ** 2 <= pixels * 8 and w * h * rate <= samples:
            return level
    raise ValueError("Unsupported coded picture size or sample rate")


def _extradata(stream: Record) -> bytes:
    """Read only the hex column in ffprobe -show_data, never the ASCII gutter."""
    size = stream["extradata_size"]
    if type(size) is not int or not 23 <= size <= 1 << 20:
        raise ValueError("Expected a bounded HEVC configuration record")
    lines = stream["extradata"].strip("\n").split("\n")
    if len(lines) != (size + 15) // 16:
        raise ValueError("Truncated or extra HEVC configuration lines")
    raw = bytearray()
    for line in lines:
        if not line.startswith(f"{len(raw):08x}: "):
            raise ValueError("Unexpected ffprobe hex offset")
        chunk = bytes.fromhex(line[10:49])
        if len(chunk) != min(16, size - len(raw)):
            raise ValueError("Incomplete ffprobe hex column")
        raw.extend(chunk)
    return bytes(raw)


def _ptl(nal: bytes, kind: int) -> tuple[int, int]:
    """Check the general profile/tier byte and level in a single-layer VPS or SPS."""
    # After the 2-byte NAL header, VPS has 32 header bits and SPS has 8.
    # Skip emulation prevention *bytes* only, with no bitstream re-encoding.
    fields = bytearray()
    skip = 4 if kind == 32 else 1
    zeros = 0
    for value in nal[2:]:
        if zeros == 2 and value == 3:
            zeros = 0
            continue
        fields.append(value)
        if len(fields) == skip + 12:
            return fields[skip], fields[-1]
        zeros = zeros + 1 if value == 0 else 0
    raise ValueError("Short profile_tier_level")


def configuration(data: bytes, stream: Record) -> tuple[Record, dict[int, bytes]]:
    """Require a single consistent, 4-byte-length Main 10 parameter-set bundle."""
    if (len(data) < 23 or data[0] != 1 or (data[1] & 0xDF) != 2
            or data[12] not in LIMITS or data[12] != stream.get("level")
            or (data[16] & 3, data[17] & 7, data[18] & 7, data[21] & 3) != (1, 2, 2, 3)):
        raise ValueError("Wrong hvcC profile, depth, level, sampling or framing")
    units: dict[int, bytes] = {}
    pos = 23
    for _ in range(data[22]):
        if pos + 3 > len(data) or data[pos] & 0x40:
            raise ValueError("Malformed hvcC array")
        kind = data[pos] & 63
        count = int.from_bytes(data[pos + 1:pos + 3], "big")
        pos += 3
        if kind not in (32, 33, 34, 39, 40) or not count:
            raise ValueError("Unexpected hvcC array type or count")
        for _ in range(count):
            size = int.from_bytes(data[pos:pos + 2], "big")
            pos += 2
            if size < 3 or pos + size > len(data):
                raise ValueError("Truncated hvcC NAL")
            payload = data[pos:pos + size]
            pos += size
            if payload[:2] != bytes([kind * 2, 1]):
                raise ValueError("Unexpected NAL type, layer or temporal ID")
            if kind >= 39:
                continue
            if kind in units:
                raise ValueError("Ambiguous parameter sets")
            if kind != 34 and _ptl(payload, kind) != (data[1], data[12]):
                raise ValueError("VPS/SPS and MOV profile, tier or level disagree")
            units[kind] = payload
    if pos != len(data) or set(units) != {32, 33, 34}:
        raise ValueError("Missing parameter set or trailing configuration bytes")
    digest = hashlib.sha256()
    for kind in (32, 33, 34):
        digest.update(len(units[kind]).to_bytes(4, "big"))
        digest.update(units[kind])
    return {"parameter_sets_sha256": digest.hexdigest(), "level_idc": data[12],
            "tier": "high" if data[1] & 32 else "main",
            "parameter_set_sizes": [len(units[k]) for k in (32, 33, 34)]}, units


def read(movie: Path, stream: Record) -> tuple[Record, dict[int, bytes]]:
    # Use a separate stream-only pass so packet data never enters JSON.
    columns = ("stream=extradata,extradata_size,codec_tag_string,level,profile,width,height,"
               "coded_width,coded_height,time_base,pix_fmt")
    p = subprocess.run(["ffprobe", "-v", "error", "-protocol_whitelist", "file",
                        "-select_streams", "v:0", "-show_streams", "-show_data",
                        "-show_entries", columns, "-of", "json", str(movie)],
                       check=True, capture_output=True, timeout=120)
    if p.stderr or len(p.stdout) > (8 << 20):
        raise ValueError("Error or unusually large HEVC configuration")
    item, = json.loads(p.stdout)["streams"]
    keys = ("codec_tag_string", "level", "profile", "width", "height", "coded_width",
            "coded_height", "time_base", "pix_fmt")
    if (stream["codec_tag_string"] not in ("hvc1", "hev1") or stream["profile"] != "Main 10"
            or stream["pix_fmt"] != "yuv420p10le" or any(stream[k] != item[k] for k in keys)):
        raise ValueError("The two original MOV stream descriptions disagree")
    return configuration(_extradata(item), stream)


def in_band(file: BinaryIO, header: bytes, size: int, units: dict[int, bytes]) -> None:
    """Check repeated parameter sets as well. Called with the NAL header consumed."""
    expected = units[(header[0] >> 1) & 63]
    if size != len(expected) or header + file.read(size - 2) != expected:
        raise ValueError("In-band parameter set differs from hvcC")


def luma(frame: bytes, width: int, height: int) -> Record:
    """Visible native 10-bit Y only. Exact nearest-rank quantiles, no rescale."""
    count = width * height
    if (sys.byteorder != "little" or min(width, height) < 2 or width > 8192 or height > 4320
            or (width | height) & 1 or len(frame) != count * 3):
        raise ValueError("Expected one native planar 10-bit 4:2:0 frame")
    hist = [0] * 1024
    for code in memoryview(frame).cast("H")[:count]:
        if code >= 1024:
            raise ValueError("Out-of-range ten-bit luma")
        hist[code] += 1
    cumulative = list(accumulate(hist))
    # Exact integer products, including pictures above 23,860,929 pixels.
    def nearest_rank(percent: int) -> int:
        return next(i for i, n in enumerate(cumulative) if 100 * n >= percent * count)

    return {"samples": count, "min": next(i for i, n in enumerate(hist) if n),
            "p10": nearest_rank(10), "median": nearest_rank(50), "p90": nearest_rank(90),
            "max": nearest_rank(100), "distinct": sum(bool(n) for n in hist)}


def _positive(value: str) -> Fraction:
    if not re.fullmatch(r"[1-9][0-9]{0,12}/[1-9][0-9]{0,12}", value):
        raise ValueError("Missing or unusable MOV clock ratio")
    return Fraction(value)


def timing(stream: Record, frames: list[Record], pts: list[int]) -> Record:
    """Fail closed on missing, variable or discontinuous time in this fixed-rate experiment."""
    rate = _positive(stream["avg_frame_rate"])
    tick = _positive(stream["time_base"])
    if len(pts) < 2 or len(pts) != len(frames) or tick * rate > 1:
        raise ValueError("Insufficient decoded pictures or clock resolution")
    required = _floor(stream, rate)
    if stream["level"] < required:
        raise ValueError("Coded dimensions or sample rate exceed the declared level")
    step = 1 / (rate * tick)
    previous_end = pts[0]
    max_error = 0
    for index, (sample, stamp) in enumerate(zip(frames, pts, strict=True)):
        duration = int(sample["duration"])
        if duration < 1 or stamp != previous_end:
            raise ValueError("Missing, overlapping or discontinuous MOV samples")
        previous_end = stamp + duration
        error = abs((previous_end - pts[0]) * step.denominator - (index + 1) * step.numerator)
        if error >= step.denominator:
            raise ValueError("MOV clock drift reaches one full tick")
        max_error = max(error, max_error)
    return {"rate": [rate.numerator, rate.denominator],
            "min_picture_level_idc": required,
            "max_error_ticks": [max_error, step.denominator],
            "scope": "MOV timeline only, not measured sensor cadence."}


def match(log: str, ram: list[tuple[str, ...]], masters: dict[str, Record]) -> Record:
    """Pair configuration, dimensions, clock and all VCL entries from the *same* take."""
    rows = TRACE.findall(log)
    if not rows or len(rows) != log.count("XLAB_HEVC10") or len(rows) != len(ram):
        raise ValueError("Missing or partial HEVC header observations")
    host: list[tuple[Any, ...]] = []
    current: tuple[Any, ...] | None = None
    vcl: list[str] = []
    for row, ref in zip(rows, ram, strict=True):
        seq, index, cw, ch, w, h, num, den, floor, requested, high, early_skip = map(int, row[:-2])
        digest, packet = row[-2:]
        if (tuple(map(int, ref[:4])) != (seq, index, w, h) or packet != ref[-1]
                or not 0 < w <= cw <= 8192 or not 0 < h <= ch <= 8192
                or ((w, h) == (6048, 4032) and early_skip)
                or not 0 < num <= 1000000 or not 0 < den <= 1000000
                or 3 * floor not in LIMITS or requested not in (0, floor)
                or (requested and not high)):
            raise ValueError("Incoherent encoder settings or cross-frame header observation")
        descriptor = (cw, ch, w, h, Fraction(num, den), high, digest, floor, requested)
        if not index:
            if current is not None:
                host.append((*current, tuple(vcl)))
            current, vcl = descriptor, []
        if current != descriptor or len(vcl) != index:
            raise ValueError("Unknown start, gap or format change within a take")
        vcl.append(packet)
    if current is not None:
        host.append((*current, tuple(vcl)))
    # The floor is a lower bound, not an assertion about the level actually
    # signalled. Reject differing level policies for otherwise identical takes.
    expected: dict[tuple[Any, ...], tuple[int, int]] = {}
    output: list[tuple[Any, ...]] = []
    for take in host:
        key = (*take[:7], take[-1])
        policy = (take[7], take[8])
        if expected.setdefault(key, policy) != policy:
            raise ValueError("Conflicting policies for an indistinguishable take")
        output.append(key)
    actual: list[tuple[Any, ...]] = []
    for movie in masters.values():
        s = movie["stream"]
        hvc = movie["hevc"]
        key = (s["coded_width"], s["coded_height"], s["width"], s["height"],
               Fraction(*hvc["rate"]), int(hvc["tier"] == "high"),
               hvc["parameter_sets_sha256"], tuple(movie["vcl_sha256"]))
        if key not in expected:
            raise ValueError("MOV and encoder do not share the same headers, clock and pictures")
        minimum, selected = expected[key]
        if (3 * minimum < hvc["min_picture_level_idc"] or hvc["level_idc"] < 3 * minimum
                or (selected and hvc["level_idc"] != 3 * selected)):
            raise ValueError("HEVC level conflicts with the required sample rate or host setting")
        actual.append(key)
    if Counter(output) != Counter(actual):
        raise ValueError("Header and VCL sequence multiplicities disagree")
    return {"takes": len(output), "pictures": len(rows),
            "unique_assignment": len(set(output)) == len(output),
            "scope": "Host parameter sets, profile, tier, level, timeline and ordered pictures. "
                     "Repeated identical takes are interchangeable. No optical or safety verdict."}
