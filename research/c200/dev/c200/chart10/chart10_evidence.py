# SPDX-License-Identifier: GPL-2.0-or-later
"""Read-only host measurements. No grade, pixel conversion, export or device I/O."""
import hashlib
import re
import struct
import subprocess
from collections import Counter
from fractions import Fraction
from itertools import chain, pairwise
from pathlib import Path
from typing import Any

Record = dict[str, Any]
HEX = r"[0-9a-f]{64}"
SAMPLE = rf"({HEX}),([0-9]{{1,3}}),([0-9]{{1,3}}),([0-9]{{1,3}})"
TRACE = re.compile(
    rf"XLAB_GRID10 pts=([0-9]{{1,20}}) visible=([0-9]{{1,4}})x([0-9]{{1,4}}) vcl=({HEX}) "
    rf"source={SAMPLE} recon={SAMPLE} delta=([0-9]{{1,3}}),([0-9]{{1,6}}),([0-9]{{1,4}}) "
    rf"pixels=({HEX})(?=[ \t]*\r?$)", re.MULTILINE
)


def visible_hashes(movie: Path, stream: Record, pts: list[int]) -> list[str]:
    """Use the demuxer's clock. Hash native visible Y, Cb and Cr without line padding."""
    w, h = stream["width"], stream["height"]
    if stream["pix_fmt"] != "yuv420p10le" or not pts:
        raise ValueError("Expected native ten-bit I420 frames")
    result = subprocess.run([
        "ffmpeg", "-nostdin", "-v", "error", "-xerror", "-noautorotate", "-copyts",
        "-protocol_whitelist", "file", "-i", str(movie), "-map", "0:v:0",
        "-fps_mode", "passthrough", "-enc_time_base:v", "demux", "-pix_fmt", "+yuv420p10le",
        "-threads:v", "1", "-c:v", "rawvideo", "-avoid_negative_ts", "disabled",
        "-format_version", "1", "-hash", "sha256", "-f", "framehash", "pipe:1",
    ], check=True, capture_output=True, timeout=600)
    if result.stderr:
        raise ValueError("Errors in native framehash decode")
    lines = result.stdout.decode("ascii").splitlines()
    required = ("#format: frame checksums", "#version: 1", "#hash: SHA256",
                "#media_type 0: video", "#codec_id 0: rawvideo", f"#dimensions 0: {w}x{h}")
    if any(lines.count(field) != 1 for field in required):
        raise ValueError("Unrecognized framehash format, codec or dimensions")
    clock, = (line[7:] for line in lines if line.startswith("#tb 0: "))
    try:
        base = Fraction(clock)
        original = Fraction(stream["time_base"])
    except ZeroDivisionError as exc:
        raise ValueError("Invalid frame time base") from exc
    if base <= 0 or original <= 0:
        raise ValueError("Invalid frame time base")
    rows = [line for line in lines if line and not line.startswith("#")]
    out: list[str] = []
    for line, expected in zip(rows, pts, strict=True):
        idx, dts, timestamp, duration, size, digest = (s.strip() for s in line.split(","))
        if (idx != "0" or int(dts) != int(timestamp) or int(duration) < 0
                or int(timestamp) * base != expected * original or int(size) != 3 * w * h
                or not re.fullmatch(HEX, digest)):
            raise ValueError("Native frame size, timestamp or checksum format changed")
        out.append(digest)
    return out


def signature(values: list[int]) -> str:
    if len(values) != 560 or any(not 0 <= v <= 1023 for v in values):
        raise ValueError("Expected 512 ramp and 48 patch measurements in the ten-bit domain")
    return hashlib.sha256(struct.pack("<560H", *values)).hexdigest()


def reference(grey: list[int], colour: list[tuple[int, int, int]]) -> str:
    neutral = [(v, 512, 512) for v in grey]
    return signature([*range(96, 608), *chain.from_iterable(neutral + colour)])


def sample(fields: tuple[str, ...]) -> Record:
    digest, d, e, f = fields
    distinct, exact, uniform = int(d), int(e), int(f)
    if not (1 <= distinct <= 512 and 0 <= exact <= distinct and 0 <= uniform <= 560):
        raise ValueError("Invalid grid counters")
    return {"grid_sha256": digest, "levels": distinct, "at_reference": exact, "flat_windows": uniform}


def observe(log: str, ram: list[tuple[str, ...]], cycles: int, expected: str) -> list[list[Record]]:
    """Preserve per-picture diagnostics even if later MOV matching fails."""
    rows = [m.groups() for m in TRACE.finditer(log)]
    if not rows or len(re.findall(r"\bXLAB_GRID10\b", log)) != len(rows) or (ram and len(rows) != len(ram)):
        raise ValueError("Incomplete x265 observations or unavailable reconstruction")
    takes: list[list[Record]] = []
    for index, row in enumerate(rows):
        pts, w, h = map(int, row[:3])
        if pts == 0:
            takes.append([])
        if (not takes or pts != len(takes[-1]) or w * 9 != h * 16 or (w | h) & 1
                or not 1024 <= w <= 8192 or not 576 <= h <= 4320):
            raise ValueError("Invalid grid sequence, aspect or frame size")
        if ram and (tuple(map(int, ram[index][1:4])) != (pts, w, h) or ram[index][-1] != row[3]):
            raise ValueError("S-Log3 transfer trace and encoder trace are out of order")
        src, rec = sample(row[4:8]), sample(row[8:12])
        same, total, maximum = map(int, row[12:15])
        changed = 512 - same
        if not (0 <= changed <= 512 and 0 <= maximum <= 1023 and
                ((changed == 0 and maximum == total == 0) or
                 (changed > 0 and maximum > 0 and
                  maximum + changed - 1 <= total <= maximum * changed))):
            raise ValueError("Implausible paired luma errors")
        if (abs(src["levels"] - rec["levels"]) > changed
                or abs(src["at_reference"] - rec["at_reference"]) > changed
                or (src["grid_sha256"] == rec["grid_sha256"] and changed)
                or any(s["grid_sha256"] == expected and s["at_reference"] != 512
                       for s in (src, rec))):
            raise ValueError("Inconsistent source and reconstruction grid")
        takes[-1].append({"ordinal": pts, "width": w, "height": h, "vcl_sha256": row[3],
                          "source": src, "reconstruction": rec, "ramp_unchanged": same,
                          "ramp_abs_sum": total, "ramp_max_error": maximum,
                          "visible_sha256": row[15]})
    if len(takes) != cycles:
        raise ValueError("Wrong number of instrumented takes")
    return takes


def describe(frames: list[Record], expected: str) -> Record:
    src = [f["source"] for f in frames]
    rec = [f["reconstruction"] for f in frames]
    return {
        "frames": len(frames),
        "source_matches": sum(s["grid_sha256"] == expected for s in src),
        "source_flat_and_matched": sum(s["grid_sha256"] == expected and
                                       s["flat_windows"] == 560 for s in src),
        "source_levels_min": min(s["levels"] for s in src),
        "source_levels_max": max(s["levels"] for s in src),
        "reconstructed_levels_min": min(s["levels"] for s in rec),
        "reconstructed_levels_max": max(s["levels"] for s in rec),
        "reconstructed_at_most_256": sum(s["levels"] <= 256 for s in rec),
        "ramp_mae": sum(f["ramp_abs_sum"] for f in frames) / (512 * len(frames)),
        "ramp_max_error": max(f["ramp_max_error"] for f in frames),
    }


def match(takes: list[list[Record]], masters: dict[str, Record]) -> Record:
    """A take key contains the dimensions and ordered picture and pixel digests.
    Never pick the first filename when duplicate sequences are interchangeable.
    """
    host = [tuple((f["width"], f["height"], f["vcl_sha256"], f["visible_sha256"])
                  for f in t) for t in takes]
    card = {name: tuple((m["stream"]["width"], m["stream"]["height"], v, p)
                        for v, p in zip(m["vcl_sha256"], m["visible_sha256"], strict=True))
            for name, m in masters.items()}
    if Counter(host) != Counter(card.values()):
        raise ValueError("Ordered x265 payloads or reconstructed pixels disagree with decoded MOV")
    assignment: Record = {}
    for name, key in card.items():
        m = masters[name]
        middle, chart = m["sample_index"], m["chart"]
        values = [*chart["ramp_y"], *chain.from_iterable(chart["grey_ycbcr"]),
                  *chain.from_iterable(chart["colour_ycbcr"])]
        digest = signature(values)
        candidates = [i for i, trace in enumerate(host) if trace == key]
        exact = sum(y == i + 96 for i, y in enumerate(chart["ramp_y"]))
        for t in candidates:
            rec = takes[t][middle]["reconstruction"]
            if (digest, chart["distinct_y"], exact) != (
                    rec["grid_sha256"], rec["levels"], rec["at_reference"]):
                raise ValueError("Decoded and reconstructed patch locations or values disagree")
        pixels = m["visible_sha256"]
        assignment[name] = {
            "candidate_takes_one_based": [t + 1 for t in candidates],
            "frames": len(pixels), "distinct_decoded_pictures": len(set(pixels)),
            "adjacent_identical": sum(a == b for a, b in pairwise(pixels)),
            "decoded_middle_grid_sha256": digest,
            "full_range_709_center_reported": (
                m["stream"].get("color_range") == "pc" and
                m["stream"].get("color_space") == "bt709" and
                m["stream"].get("chroma_location") == "center"
            ),
            "stream_color_fields": {k: m["stream"].get(k) for k in
                                    ("color_range", "color_space", "chroma_location",
                                     "color_transfer", "color_primaries")},
        }
    return {"by_clip": assignment, "unique_take_assignment": len(set(host)) == len(host),
            "scope": "Reconstruction and decoded pictures only. A repeated pattern cannot "
                     "measure independent sensor exposures, recording speed or a camera profile."}
