"""Check public Nikon setup illustrations, never accepting them as a live list.

The 33 editions reuse a small set of pictures. Test each pinned picture once
with the language it actually shows. Never edit or redistribute the pictures.
"""

import argparse
import json
import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from dev.c200 import menu_atlas as atlas
from dev.c200.before import locales
from dev.c200.d25 import navigation
from dev.c200.native import references, screen
from dev.c200.native import source as s

# The setup illustrations use s0370. "initial" is the first setup screen in
# Nikon's first-steps chapter. The Japanese examples contain no language row.
SETUP = {
    **references.GUIDES,
    "ar": "736897e5dda04cf15f06caac74a89e909422b5501e27d3b40cafa14e50e56063",
    "ko": "6552aab3ee721a23311eb1e6e83e29a0d65f9b8ed1d055795db2630a2e6d89c9",
    "fr": "f1aaf99aae556888faafb3b4bf6821b420e9ae6edf22c21d8e54ddd84a319e58",
    "de": "c3354b6c61a68ccc60f7efd4b619426ca582ceb1bb9814f9034cf69fd198bc48",
    "es": "507b8d601fae096eea5464a3460214512387e51bfee765d65e0bae2dd508c16d",
    "id": "2537e51fd7e5f2f676097faee94c3fb66031bcf595c81f6a1ccb2239ca87b441",
}
INITIAL = {
    "en": "8362054f67259bfb6a1253557020c802f86d84b1cd3d8797492a9abe0fa8868d",
    "ja": "7ac9a517a9569c6440987f65eea857f5539108f76c87671a7928362d99b1770a",
    "zh-cn-prc": "5b6d899aa17fe1d989c92142a4ce43769ba4591fbfe643714d55f10f2c6e0747",
}


def panel_id(edition, phase):
    if phase == "initial":
        return INITIAL.get(edition, INITIAL["en"])
    # Many translations show the identical English illustration.
    code = "zh-cn" if edition == "zh-cn-prc" else edition
    return SETUP.get(code, SETUP["en"])


def verify_cache():
    for code in atlas.EDITS:
        _, pages = atlas.source(code, False)
        for phase in ("initial", "setup"):
            s.need(
                pages[phase]["panel_sha256"] == panel_id(code, phase),
                "官方插图发生变化。请逐一核对。",
            )


def measure(rgb, lang, recognize):
    words = recognize(rgb)
    found = screen.labels(rgb, lang, words)
    candidates = navigation.Live.language_choices(
        SimpleNamespace(lang=lang, recognize=lambda image: words),
        SimpleNamespace(rgb=rgb),
    )
    s.need(not candidates, "把设定页误判为展开的语言列表。")
    s.need(found in ({}, {2: "language"}), "识别到了其他位置或其他菜单项。")
    return bool(found)


def inspect(root, *, online):
    results = {}
    for phase, editions in (("setup", SETUP), ("initial", INITIAL)):
        for code, digest in editions.items():
            label = phase + "-" + code
            filename = (
                "s0370" if phase == "setup" else ("s1600" if code == "en" else "s0616")
            )
            svg = atlas.cached(code, f"images/{filename}.svg", online)
            rgb = references.pixels(atlas.read_panel(svg), digest)
            marker = measure(rgb, code, lambda _: [])
            retry = code != "ja" and not marker
            if retry:
                work = root / label
                work.mkdir()

                def repeat(read, picture=rgb, language=code):
                    return measure(picture, language, read)

                marker = locales.offline_vision(work, code, repeat)
            s.need(marker == (code != "ja"), "语言行的识别与公开插图不符。")
            results[label] = {
                "language_entry_seen": marker,
                "vision_retry": retry,
                "expanded_list_seen": False,
                "sha256": digest,
            }
            print(label, int(marker), int(retry), file=sys.stderr, flush=True)
    return {
        "schema": "zr-setup-illustrations/1",
        "distinct_illustrations": len(results),
        "illustrations": results,
        "firmware_started": False,
        "installed_language_list_verified": False,
        "camera_language_change_tested": False,
    }


def check(*, online=False):
    with tempfile.TemporaryDirectory() as folder:
        root = Path(folder)
        if not online:
            verify_cache()
            return inspect(root, online=False)
        saved = atlas.CACHE
        try:
            atlas.CACHE = root / "references"
            return inspect(root, online=True)
        finally:
            atlas.CACHE = saved


if __name__ == "__main__":
    p = argparse.ArgumentParser(
        description="识别尼康 ZR 指南中的设定菜单示例图，不连接机身或模拟器。"
    )
    p.add_argument(
        "--online",
        action="store_true",
        help="临时读取 13 份不同的官方示例图。默认复核 33 版已缓存指南中的 66 处插图。",
    )
    print(json.dumps(check(online=p.parse_args().online), indent=2, sort_keys=True))
