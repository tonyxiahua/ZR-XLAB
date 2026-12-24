"""Native LCD sampling and bounded OCR. Never persist screen contents or transcripts."""

import contextlib
import json
import os
import re
import subprocess
import threading
import time
import unicodedata
from dataclasses import dataclass
from pathlib import Path

from dev.c200 import observe_lcd as lcd

from . import guide
from . import source as s

W, H = lcd.WIDTH, lcd.HEIGHT
TESS = Path("/opt/homebrew/bin/tesseract")
VIEWER = Path("/opt/homebrew/bin/ffplay")
LANGS = {"auto": "eng+jpn+chi_sim+chi_tra", **guide.OCR}
PPM = b"P6\n1280 800\n255\n"
PRIOR = "6b50b047f749b3f8af6ef66e87f01f19eb4f9b435df302ef0ba1af2d535f84c4"
VERSION = guide.VERSIONS
VIDEO = {
    "file_type": (
        "videofiletype",
        "動画記録ファイル形式",
        "视频文件类型",
        "短片檔案類型",
    ),
    "tone": ("tonemode", "階調モード", "色调模式", "色調模式"),
    "frame_size": (
        "framesize/framerate",
        "画像サイズ/フレームレート",
        "画面尺寸/帧频",
        "帧尺寸/帧频",
        "畫面大小/每秒幅數",
    ),
}


def normalize(line):
    return guide.normalize(line)


def selected(text):
    """The *highlight* alone can authorize entering a known submenu."""
    rows = [normalize(r) for r in text.splitlines() if normalize(r)]
    if len(rows) != 1:
        return None
    line = rows[0]
    if line in VERSION:
        return "firmware"
    if line in guide.LANGUAGE:
        return "language"
    for name, labels in VIDEO.items():
        if line in labels:
            return name
    return None


def version_page(text):
    rows = {normalize(r) for r in text.splitlines()}
    versions = [r for r in rows if re.fullmatch(r"c:?[0-9]+\.[0-9]+", r)]
    return (
        bool(rows.intersection(VERSION))
        and len(versions) == 1
        and versions[0] in {"c2.00", "c:2.00"}
    )


def read_text(ppm, language, mode, *, boxes=False, single_model=False):
    s.need(
        len(ppm) == len(PPM) + lcd.RGB_SIZE and ppm.startswith(PPM), "画面尺寸不符。"
    )
    # In Kazakh row OCR, English fallback can turn the Cyrillic short
    # language label into a high-confidence unrelated Latin word.
    model = "kaz" if language == "kk" and boxes and mode == 11 else LANGS[language]
    if single_model:
        model = guide.TITLES[language][0]
    result = subprocess.run(
        [
            TESS,
            "stdin",
            "stdout",
            "-l",
            model,
            "--psm",
            str(mode),
            *(["tsv"] if boxes else []),
        ],
        env={**s.CLEAN, "OMP_THREAD_LIMIT": "1"},
        capture_output=True,
        input=ppm,
        timeout=15,
        check=True,
    )
    return result.stdout.decode("utf-8", errors="replace")


def row_labels(tsv):
    """Only clear, exact, single-line labels in the left text column."""
    rows = {}
    for line in tsv.splitlines():
        t = line.split("\t", 11)
        if len(t) != 12 or t[0] != "5" or not t[11].strip():
            continue
        x, y, w, h = map(int, t[6:10])
        center = y + h / 2
        # Arabic menus use a right-aligned label column. Only accept RTL script
        # in the extra space; the value and icon column is further right.
        right_aligned = x + w <= 1000 and any(
            unicodedata.bidirectional(ch) == "AL" for ch in t[11]
        )
        if (
            x < 135
            or (x >= 890 and not right_aligned)
            or w <= 0
            or h <= 0
            or x + w > W
            or y + h > H
        ):
            continue
        index = round((center - 154) / 96)
        if not 0 <= index < 7 or abs(center - (154 + 96 * index)) > 40:
            continue
        rows.setdefault(index, []).append((x, t[1:5], float(t[10]), t[11]))
    labels = {}
    for index, tokens in rows.items():
        # The ZR's Chinese setup menus also print the literal "(Language)"
        # after the localized name. OCR can split the preceding glyphs.
        if len(tokens) == 1 and any(
            180 <= x <= 480 and conf >= 90 and normalize(word) == "(language)"
            for x, _, conf, word in tokens
        ):
            labels[index] = "language"
            continue
        if not all(t[1] == tokens[0][1] and t[2] >= 55 for t in tokens):
            continue
        rtl = any(
            unicodedata.bidirectional(ch) in {"AL", "R"}
            for token in tokens
            for ch in token[3]
        )
        # Tesseract gives Arabic words in reading order. Left-to-right sorting
        # would reverse a correct multi-word title.
        label = selected(" ".join(t[3] for t in (tokens if rtl else sorted(tokens))))
        if label:
            labels[index] = label
    return labels


def recognized_rows(words):
    found = {}
    for item in words:
        index = round((item["y"] - 160) / 96)
        if not (
            0 <= index < 7
            and abs(item["y"] - 160 - 96 * index) <= 38
            and 125
            <= item["x"]
            < (
                1000
                if any(unicodedata.bidirectional(ch) == "AL" for ch in item["text"])
                else 460
            )
            and item["confidence"] >= 0.5
        ):
            continue
        name = selected(item["text"])
        if name:
            s.need(found.get(index, name) == name, "整屏文字识别存在歧义。")
            found[index] = name
    return found


def labels(rgb, language, words=()):
    found = recognized_rows(words)
    for index, name in row_labels(
        read_text(PPM + rgb, language, 11, boxes=True)
    ).items():
        s.need(found.get(index, name) == name, "两个识别器读出的菜单名称不同。")
        found[index] = name
    return found


def h265_option(words):
    """A file type *list* has a title, a separate value and a selectable highlight."""
    title = [
        normalize(w["text"]) for w in words if w["y"] < 96 and w["confidence"] >= 0.5
    ]
    if not any(t in VIDEO["file_type"] for t in title):
        return False, None
    hits = []
    for item in words:
        if item["confidence"] < 0.5 or not 95 <= item["x"] < 500:
            continue
        index = round((item["y"] - 154) / 96)
        if not (0 <= index < 7 and abs(item["y"] - 154 - 96 * index) <= 38):
            continue
        name = normalize(item["text"]).replace("‑", "-").replace("‐", "-")
        if re.fullmatch(r"h\.26510(?:-?bit|ビット|位元?)\(mov\)", name):
            hits.append(index)
    s.need(len(hits) <= 1, "H.265 10 位选项不唯一。")
    return True, hits[0] if hits else None


def aligned_version(words):
    """Read the body row when Vision returns separate C and value boxes."""
    tokens = [
        (w["x"], w["y"], normalize(w["text"])) for w in words if w["confidence"] >= 0.5
    ]
    if not any(y < 96 and label in VERSION for x, y, label in tokens):
        return False
    body = [(x, y) for x, y, t in tokens if t in {"c", "c:"} and 96 < y < 600]
    if len(body) != 1:
        return False
    x, y = body[0]
    values = [t for xx, yy, t in tokens if xx > x and abs(yy - y) <= 14 and t]
    return values == ["2.00"]


def panel_labels(text):
    """A single label does not imply a transfer function or gamut pair."""
    labels = set(lcd.hints(text))
    clean = (
        unicodedata.normalize("NFKC", text)
        .casefold()
        .replace("‐", "-")
        .replace("‑", "-")
    )
    for term, label in (
        (r"s-log3", "sony_curve_label"),
        ("log3g10", "red_curve_label"),
    ):
        if re.search(rf"(?<![a-z0-9]){term}(?![a-z0-9])", clean):
            labels.add(label)
    return labels


def page(rgb, language, words=()):
    hits = set()
    matched = False
    for mode in (6, 11):
        text = read_text(PPM + rgb, language, mode)
        hits.update(panel_labels(text))
        matched = matched or version_page(text)
    # Read a heading and its version within one recognition pass. Neither
    # two different frames nor two OCR engines can supply half a match.
    if words:
        text = "\n".join(w["text"] for w in words if w["confidence"] >= 0.5)
        hits.update(panel_labels(text))
        matched = matched or version_page(text) or aligned_version(words)
    return matched, sorted(hits)


@dataclass(frozen=True)
class Frame:
    run: str
    pid: int
    seq: int
    count: int
    ticks: int
    uptime: float
    focus: str | None
    tab: int | None
    row: int | None
    rgb: bytes

    @property
    def menu(self):
        return (
            self.focus in ("tabs", "list")
            and type(self.tab) is int
            and 0 <= self.tab <= 6
        )

    def listed(self, tab):
        return (
            self.menu
            and self.focus == "list"
            and self.tab == tab
            and type(self.row) is int
            and 0 <= self.row <= 6
        )


def continuity(prev, cur, *, change):
    s.need(
        (prev.run, prev.pid) == (cur.run, cur.pid)
        and prev.uptime <= cur.uptime
        and prev.seq <= cur.seq
        and prev.count < cur.count
        and prev.ticks < cur.ticks,
        "相机会话变化或画面停止刷新。",
    )
    if change:
        s.need(
            prev.seq < cur.seq and prev.rgb != cur.rgb, "没有观察到按键后的画面变化。"
        )


def camera_clock(m):
    s.need(m.proc and m.proc.poll() is None and m.qmp, "相机进程已退出。")
    state = m.qmp.cmd("query-status")
    s.need(
        state.get("running") is True and state["status"] == "running",
        "模拟 CPU 没有运行。",
    )
    scan = json.loads(
        m.qmp.cmd(
            "qom-get", {"path": "/machine", "property": "engine1548-scanout-state"}
        )
    )
    s.need(
        scan.get("active") is True
        and (scan.get("width"), scan.get("height")) == (W, H)
        and scan["frames"] > 0,
        "没有有效的相机 LCD 输出。",
    )
    return scan["frames"]


def sample(m, reader, timeout=8):
    first = m.status_dict()
    start = camera_clock(m)
    deadline = time.monotonic() + timeout
    while (
        m.composed_frames < first["composed_frames"] + 2 and time.monotonic() < deadline
    ):
        time.sleep(0.05)
    seq, rgb = m.ai._frame()
    end = camera_clock(m)
    last = m.status_dict()
    s.need(
        lcd.reason(first, last, seq, rgb) == "sample_eligible"
        and end > start
        and not last.get("held_keys"),
        "实时 LCD 证据不完整。",
    )
    s.need(not reader.is_recording(rgb), "录制中，停止菜单导航。")
    menu = reader.menu_state(rgb)
    return Frame(
        last["run_id"],
        last["pid"],
        seq,
        last["composed_frames"],
        end,
        last["uptime_s"],
        menu["focus"],
        menu["tab"],
        menu["row"],
        rgb,
    )


def display_args():
    return [
        VIEWER,
        "-v",
        "error",
        "-nostats",
        "-autoexit",
        "-window_title",
        "ZR · QEMU LCD",
        "-an",
        "-protocol_whitelist",
        "pipe",
        "-f",
        "rawvideo",
        "-pixel_format",
        "rgb24",
        "-video_size",
        "1280x800",
        "-framerate",
        "6",
        "-probesize",
        "32",
        "-analyzeduration",
        "0",
        "-i",
        "pipe:0",
    ]


@contextlib.contextmanager
def display(m, enabled):
    """Display only bytes already composed by the board. No preview on a failed preflight."""
    if not enabled:
        yield
        return
    closed = threading.Event()

    def pump():
        try:
            while not closed.is_set():
                _, rgb = m.ai._frame()
                if len(rgb) == lcd.RGB_SIZE:
                    view.stdin.write(rgb)
                    view.stdin.flush()
                closed.wait(1 / 6)
        except (OSError, ValueError):
            closed.set()

    with subprocess.Popen(
        display_args(),
        stdin=subprocess.PIPE,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        env={**s.CLEAN, "HOME": os.environ["HOME"], "TMPDIR": os.environ["TMPDIR"]},
    ) as view:
        thread = threading.Thread(target=pump, daemon=True)
        thread.start()
        try:
            yield
            s.need(view.poll() is None and not closed.is_set(), "LCD 窗口已关闭。")
        finally:
            closed.set()
            if view.poll() is None:
                view.terminate()
                try:
                    view.wait(timeout=3)
                except subprocess.TimeoutExpired:
                    view.kill()
                    view.wait()
            thread.join(timeout=3)
