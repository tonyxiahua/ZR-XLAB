"""Compare public setup titles and optional local OCR tests with plain text.

No camera, QEMU, installed language lists, screen captures or settings files.
"""

import argparse
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from dev import audit_zr_c200 as handbook
from dev import zr_guide_sources as src
from dev.c200.d25 import navigation
from dev.c200.native import guide, screen, vision
from dev.c200.native import source as s


def inspect(pages, locale):
    page = pages / "zr" / locale / "09-06.html"
    doc = s.read(page, limit=1_500_000).decode()
    s.need(
        set(re.findall(r'data-lang-dir="([^"]+)"', doc)) == set(guide.TITLES),
        "尼康指南目录有变化。",
    )
    rows = handbook.setup_rows(doc)
    toc = handbook.targets(doc)
    body = handbook.one(handbook.one(doc, "main"), "table")
    labels = {
        key: handbook.text(label)
        for key, label in re.findall(
            r'href="09-06-(\d+)\.html"[^>]*>(.*?)</a>', body, re.DOTALL
        )
    }
    model, _, entry, version = guide.TITLES[locale]
    included = "09-06-04" in rows
    s.need(
        included == ("09-06-04" in toc) == (entry is not None)
        and rows[rows.index("09-06-51") + 1 : rows.index("09-06-05")]
        == (["09-06-04"] if included else [])
        and guide.normalize(labels["35"]) == guide.normalize(version)
        and screen.selected(labels["35"]) == "firmware"
        and (
            not included
            or (
                guide.normalize(labels["04"]) == guide.normalize(entry)
                and screen.selected(labels["04"]) == "language"
            )
        ),
        "设定菜单的实际标题或相邻项与当前识别表不符。",
    )
    return {
        "language_row_in_guide": included,
        "version_row_in_guide": True,
        "model": model,
        "setup_count": len(rows),
    }


def saved_rows(doc, edition):
    """Match whole bracketed table cells. A substring such as Turkish dil is ambiguous."""
    table = handbook.one(handbook.one(doc, "main"), "table")
    rows = handbook.data_rows(table)
    labels = {"[" + v + "]" for v in guide.LANGUAGE}
    hits = [
        i
        for i, row in enumerate(rows, 1)
        if any(guide.normalize(cell) in labels for cell in row)
    ]
    title = guide.TITLES[edition][2]
    s.need(
        len(rows) >= 100 and len(hits) == int(bool(title)),
        "保存表不完整或语言项不明确。",
    )
    if title:
        target = "[" + guide.normalize(title) + "]"
        s.need(
            guide.normalize(rows[hits[0] - 1][-1]) == target,
            "保存表语言项与设定菜单不一致。",
        )
    return len(rows), hits[0] if hits else None


def save_tables(pages, *, online):
    editions = {}
    for edition in src.EDITIONS:
        key = f"zr/{edition}/09-06-33.html"
        if online:
            src.fetch(f"zr/{edition}/09-06.html", pages)
            src.fetch(key, pages)
        listing = inspect(pages, edition)
        data = s.read(pages / key, limit=1_500_000)
        s.need(src.valid(data, key), "保存章节格式不符。")
        count, position = saved_rows(data.decode(), edition)
        editions[edition] = {
            "setup_row_present": listing["language_row_in_guide"],
            "saved_rows": count,
            "saved_language_row": position,
            "save_guide_sha256": s.sha(data),
        }
    return {
        "schema": "zr-guide-save-list/1",
        "origin": src.BASE + "zr/{edition}/09-06-33.html",
        "scope": "published_manual_tables",
        "camera_checked": False,
        "camera_language_count": None,
        "editions": editions,
    }


def offline_vision(root, language, test):
    """A fresh process may replay a whole static example after an early EOF.

    No live camera or emulator code uses this helper. Never retry a failed
    recognition assertion, a malformed reply or a timeout.
    """
    for attempt in range(2):
        folder = root / f"trial-{attempt}"
        folder.mkdir()
        try:
            with vision.worker(folder, language=language) as recognize:
                return test(recognize)
        except vision.WorkerClosed:
            if attempt:
                raise
            print(language, "Vision EOF. Replaying offline sample.", file=sys.stderr)


def plain_renderer(work):
    renderer = work / "plain-text"
    subprocess.run(
        [
            "/usr/bin/swiftc",
            "-O",
            "-warnings-as-errors",
            Path(__file__).with_name("TypeSample.swift"),
            "-o",
            renderer,
        ],
        check=True,
        timeout=90,
        capture_output=True,
    )

    def frame(*lines):
        rgb = subprocess.check_output([renderer, *lines], timeout=12)
        s.need(len(rgb) == vision.SIZE, "测试文字帧不完整。")
        return rgb

    return frame


def synthetic(rows, work):
    frame = plain_renderer(work)
    models = subprocess.check_output(
        [screen.TESS, "--list-langs"], env=s.CLEAN, text=True, timeout=10
    ).splitlines()
    s.need(all(r["model"] in models for r in rows.values()), "缺少识字模型。")

    def measure(lang, recognize):
        row = {}
        _, endonym, label, version = guide.TITLES[lang]
        rgb = frame("LABELS", label or "Sample", version)
        hit = screen.labels(rgb, lang, recognize(rgb))
        row["version_title_read"] = hit.get(1) == "firmware"
        reader = SimpleNamespace(lang=lang, recognize=recognize)
        if label:
            row["language_title_read"] = hit.get(0) == "language"
            test = SimpleNamespace(rgb=frame(label, "English", "Deutsch"))
            row["two_sample_rows_read"] = navigation.Live.language_choices(
                reader, test
            ) == ["de", "en"]
        else:
            s.need(0 not in hit, "无语言标题时发生误读。")
        # Japanese can be a name on another locale's list. Its setup chapter
        # does not itself contain a language entry.
        companion = "de" if lang == "en" else "en"
        sample = frame(label or "Language", endonym, guide.TITLES[companion][1])
        expected = sorted([companion, "zh-cn" if lang == "zh-cn-prc" else lang])
        row["native_name_pair_read"] = (
            navigation.Live.language_choices(reader, SimpleNamespace(rgb=sample))
            == expected
        )
        return row

    for lang, row in rows.items():
        # Measure each Tesseract model independently. Report use of the second
        # engine explicitly when a whole sample has to be replayed with both.
        sample = measure(lang, lambda _: [])
        row["vision_retry"] = not all(sample.values())
        if row["vision_retry"]:
            root = work / lang
            root.mkdir()

            def repeat(recognize, language=lang):
                return measure(language, recognize)

            sample = offline_vision(root, lang, repeat)
        row.update(sample)
        print(
            lang,
            *(str(int(v)) for k, v in row.items() if k.endswith("_read")),
            file=sys.stderr,
            flush=True,
        )


def check(pages, scratch, *, online, render):
    s.need(set(guide.TITLES) == set(src.EDITIONS), "语种表与公开来源不一致。")
    if online:
        for key in guide.TITLES:
            src.fetch(f"zr/{key}/09-06.html", pages)
    rows = {k: inspect(pages, k) for k in guide.TITLES}
    if render:
        synthetic(rows, scratch)
    return {
        "schema": "zr-language-guides/1",
        "editions": rows,
        "plain_text_test": render,
        "firmware_started": False,
        "installed_language_list_verified": False,
        "stock_language_count": None,
        "camera_language_change_tested": False,
    }


if __name__ == "__main__":
    p = argparse.ArgumentParser(
        description="尼康公开的设定菜单标题与本地纯文本识字测试，不接入机身或固件。"
    )
    display = p.add_mutually_exclusive_group()
    display.add_argument(
        "--online", action="store_true", help="临时读取尼康的 33 份公开设定菜单页面。"
    )
    display.add_argument(
        "--manuals",
        type=Path,
        default=src.CACHE,
        help="已有指南根目录，包含 zr 子目录。",
    )
    experiment = p.add_mutually_exclusive_group()
    experiment.add_argument(
        "--save-tables",
        action="store_true",
        help="对照各版设定菜单和保存说明。仅在指定 --online 后读取网页。",
    )
    experiment.add_argument(
        "--render",
        action="store_true",
        help="在 macOS 上渲染纯文字并实测系统与 Tesseract 识别。",
    )
    args = p.parse_args()
    with tempfile.TemporaryDirectory() as folder:
        root = Path(folder)
        pages = root if args.online else args.manuals
        if args.save_tables:
            result = save_tables(pages, online=args.online)
        else:
            result = check(pages, root, online=args.online, render=args.render)
        print(json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True))
