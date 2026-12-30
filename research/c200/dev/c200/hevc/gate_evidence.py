# SPDX-License-Identifier: GPL-2.0-or-later
"""Offline comparison for one closed, unmodified virtual MOV and one host log.

Supply the planned frame order independently, before reading either observation.
This measures the marked synthetic scene only. It does not launch a guest,
operate a camera, judge a transfer function or make a release decision.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

import hevc_headers as hevc
import main10_evidence as main10

WIDTH, HEIGHT = 6048, 4032
COLS = (0, 1, 15, 31, 47, 61, 62)
ROWS = (0, 1, 2, 3, 4, 20, 21, 37, 38, 39, 40, 41)
TILES = {"A": "A,21,0,42,21,0,0,0", "B": "B,0,21,42,0,21,0,0"}
N = r"[0-9]{1,20}"
DIGEST = r"[0-9a-f]{64}"
END = r"(?=[ \t]*\r?$)"
LAYOUT = re.compile(
    rf"XLAB_GRID14 seq=({N}) pts=({N}) scene=6048x4032 feed=secondary input=6048x4032 "
    rf"roi=0,0,6048x4032 visible=6048x4032 sampling=sites reused=([01]) vcl=({DIGEST}){END}",
    re.MULTILINE,
)
MARKS = re.compile(
    rf"XLAB_GATE14 pts=({N}) visible=6048x4032 vcl=({DIGEST}) "
    rf"source=([AB],(?:[0-9]+,){{6}}[0-9]+) recon=([AB],(?:[0-9]+,){{6}}[0-9]+) "
    rf"pixels=({DIGEST}){END}", re.MULTILINE,
)
MAX_PICTURES = 256
ROW_BYTES = 2 * 20 * len(COLS)
SIZE = ROW_BYTES * 20 * len(ROWS)


def _centres(axis: tuple[int, ...]) -> list[int]:
    return [96 * site + 12 + 24 * bit for site in axis for bit in range(4)]


def _graph() -> str:
    """Crop Y without scaling. Preserve the decoder's order and ten bits."""
    graph: list[str] = []
    source = "[0:v:0]extractplanes=y,"
    for name, positions, stack in (("x", COLS, "hstack"), ("y", ROWS, "vstack")):
        samples = _centres(positions)
        count = len(samples)
        graph.append(f"{source}split={count}" + "".join(f"[{name}{i}]" for i in range(count)))
        for i, spot in enumerate(samples):
            roi = f"5:ih:{spot - 2}:0" if name == "x" else f"iw:5:0:{spot - 2}"
            graph.append(f"[{name}{i}]crop={roi}:exact=1[o{name}{i}]")
        dest = "[strips]" if name == "x" else "[cells]"
        graph.append("".join(f"[o{name}{i}]" for i in range(count)) + f"{stack}=inputs={count}{dest}")
        source = dest
    return ";".join(graph)


def _inspect(data: memoryview, stride: int, packed: bool) -> str:
    """Read independently from a full luma plane or its lossless window subset."""
    result = set()
    for r, row in enumerate(ROWS):
        for c, col in enumerate(COLS):
            levels = []
            for dy in range(4):
                for dx in range(4):
                    x = (4 * c + dx) * 5 if packed else 96 * col + 10 + 24 * dx
                    y = (4 * r + dy) * 5 if packed else 96 * row + 10 + 24 * dy
                    samples = sorted(data[(y + j) * stride + x + i] for j in range(5) for i in range(5))
                    if samples[-1] > 1023:
                        raise ValueError("Out-of-range luma in a marker")
                    levels.append(samples[12])
            low, high, *bits = levels
            if high - low < 128 or any(3 * low + high < 4 * v < low + 3 * high for v in bits):
                raise ValueError(f"Ambiguous marker ({col}, {row})")
            word = sum((4 * v >= low + 3 * high) << i for i, v in enumerate(bits))
            difference = word ^ (4096 + row * 64 + col)
            if 3 <= row < 39:
                if difference:
                    raise ValueError(f"Changed central marker ({col}, {row})")
            elif difference in (0, 16383):
                result.add("B" if difference else "A")
            else:
                raise ValueError(f"Wrong edge marker ({col}, {row})")
    if len(result) != 1:
        raise ValueError("Different patterns within a single picture")
    return result.pop()


def middle(frame: bytes, width: int, height: int) -> dict:
    if (width, height) != (WIDTH, HEIGHT) or len(frame) != width * height * 3:
        raise ValueError("Expected native planar Main 10 samples")
    return {"pattern": _inspect(memoryview(frame).cast("H"), width, False)}


def decoded(movie: Path, count: int) -> str:
    result = subprocess.run([
        "ffmpeg", "-v", "error", "-xerror", "-nostdin", "-noautorotate",
        "-filter_complex_threads", "1", "-protocol_whitelist", "file", "-threads", "1",
        "-i", str(movie), "-filter_complex", _graph(), "-map", "[cells]",
        "-fps_mode", "passthrough", "-frames:v", str(count + 1), "-c:v", "rawvideo",
        "-threads:v", "1", "-pix_fmt", "+gray10le", "-f", "rawvideo", "pipe:1",
    ], check=True, capture_output=True, timeout=600)
    if result.stderr or len(result.stdout) != count * SIZE:
        raise ValueError("Missing or extra marker samples")
    samples = memoryview(result.stdout)
    order = []
    for i in range(count):
        try:
            order.append(_inspect(samples[i * SIZE:(i + 1) * SIZE].cast("H"), ROW_BYTES // 2, True))
        except ValueError as exc:
            raise ValueError(f"Decoded picture {i}, {exc}") from exc
    return "".join(order)


def _identity(path: Path, limit: int) -> tuple[int, int, int, int, int]:
    info = path.stat()
    if path.is_symlink() or not path.is_file() or not 0 < info.st_size <= limit:
        raise ValueError("Expected a bounded local regular file")
    return (info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns)


def _sha(path: Path) -> str:
    with path.open("rb") as source:
        return hashlib.file_digest(source, "sha256").hexdigest()


def inspect(movie: Path, trace: Path, order: str) -> dict:
    """Check one predeclared A → B → A take. Do not search for favourable subsequences."""
    if sys.byteorder != "little" or not 3 <= len(order) <= MAX_PICTURES or not re.fullmatch("A+B+A+", order):
        raise ValueError("Need a little-endian host and an exact 3–256 picture A/B/A plan")
    movie, trace = movie.absolute(), trace.absolute()
    before = (_identity(movie, 4 << 30), _identity(trace, 64 << 20))
    if movie.suffix.lower() != ".mov" or before[0][:2] == before[1][:2]:
        raise ValueError("Expected a closed MOV and a separate single-take log")
    log = trace.read_text(encoding="utf-8")
    ram = main10.RAM.findall(log)
    layout, marks = LAYOUT.findall(log), MARKS.findall(log)
    if (any(log.count(label) != len(order) for label in
            ("XLAB_MAIN10 RAM", "XLAB_GRID14", "XLAB_GATE14", "XLAB_HEVC10"))
            or "XLAB_GRID10" in log or any(len(group) != len(order) for group in (ram, layout, marks))):
        raise ValueError("Need one complete secondary-input take with exact scene, ROI, sites and visible size")
    previous = 0
    pictures = []
    for index, (pattern, row, grid, mark) in enumerate(zip(order, ram, layout, marks, strict=True)):
        seq, stamp, width, height, *bins, size = map(int, row[:-1])
        if (seq <= previous or (stamp, width, height) != (index, WIDTH, HEIGHT)
                or sum(bins) != WIDTH * HEIGHT or size < 1
                or (int(grid[0]), int(grid[1]), int(mark[0])) != (seq, index, index)
                or not (grid[3] == row[-1] == mark[1])):
            raise ValueError(f"Unpaired or out-of-order encoder picture {index}")
        if mark[2] != TILES[pattern] or mark[3] != TILES[pattern]:
            raise ValueError(f"Marker loss before or during encoding at picture {index}")
        if grid[2] == "1" and (not index or order[index - 1] != pattern):
            raise ValueError(f"Unverified reuse at start or transition {index}")
        pictures.append(mark[4])
        previous = seq
    digest = _sha(movie)
    clip = {"width": WIDTH, "height": HEIGHT, "frames": len(order)}
    master = main10.decode(movie, clip, headers=True, chart_reader=middle)
    result = hevc.match(log, ram, {"only": master})
    if pictures != master["visible_sha256"]:
        raise ValueError("Reconstruction and all-plane MOV decode disagree")
    labels = decoded(movie, len(order))
    if labels != order or master["chart"]["pattern"] != labels[master["sample_index"]]:
        raise ValueError("Full-frame middle sample, ordered windows and declared plan disagree")
    if (_sha(movie) != digest or trace.read_text(encoding="utf-8") != log
            or before != (_identity(movie, 4 << 30), _identity(trace, 64 << 20))):
        raise ValueError("Input changed during measurement")
    return {"schema": "zr-gate-closed-mov-v1", "movie_sha256": digest,
            "patterns": labels, "matched_markers": len(order) * len(COLS) * len(ROWS),
            "reused_within_holds": sum(g[2] == "1" for g in layout),
            "rate": master["hevc"]["rate"], "level_idc": master["hevc"]["level_idc"],
            "tier": master["hevc"]["tier"], "headers": result,
            "scope": "Selected synthetic markers, visible samples, coded headers and timeline only. "
                     "No native startup, sensor area, S-Log3, sustained recording or installation verdict."}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("movie", type=Path)
    parser.add_argument("trace", type=Path)
    parser.add_argument("--order", required=True, help="Exact planned run, for example AABBBAA")
    args = parser.parse_args()
    print(json.dumps(inspect(args.movie, args.trace, args.order), indent=2))
