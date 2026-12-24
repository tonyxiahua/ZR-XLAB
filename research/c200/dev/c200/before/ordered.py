"""Offline multilingual text layout controls for the ordered language reader.

No emulator, camera menus, settings files, screenshots or device data. This
measures host OCR on plain system fonts, not which items a camera can show.
"""

import json
import subprocess
import sys
import tempfile
from pathlib import Path

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from dev.c200.before import locales
from dev.c200.d25 import language_cycle
from dev.c200.native import guide, screen
from dev.c200.native import source as s


def measure(render, available):
    labels = sorted(language_cycle.KNOWN)
    controls = [labels[i : i + 7] for i in range(0, len(labels), 7)]
    controls.extend(
        [
            ["zh-cn", "zh-tw", "ja", "en", "ko"],
            ["ja", "en", "zh-cn"],
            ["en", "de", None],
            ["en", "de", "ja", None, "zh-tw"],
        ]
    )
    outcomes = []
    for codes in controls:
        names = [guide.TITLES[c][1] if c else "Unknown" for c in codes]
        ppm = screen.PPM + render("Language", *names)
        expected = [] if None in codes else codes
        first = language_cycle.read_page(ppm, "auto", ())
        second = language_cycle.read_page(ppm, "auto", available)
        s.need(
            first in ([], expected) and second == expected,
            "混排文字读错、漏读或误收未知行。",
        )
        outcomes.append(
            {
                "sample": codes,
                "base_accepted": bool(first),
                "ordered_result": second,
            }
        )
    return {
        "schema": "zr-language-text-grid/1",
        "scope": "plain_host_text_only",
        "samples": outcomes,
        "firmware_started": False,
        "camera_language_count": None,
        "camera_language_change_tested": False,
    }


if __name__ == "__main__":
    installed = subprocess.check_output(
        [screen.TESS, "--list-langs"], env=s.CLEAN, text=True, timeout=10
    ).splitlines()
    s.need(
        {v[0] for v in guide.TITLES.values()} <= set(installed), "缺少本地识字模型。"
    )
    with tempfile.TemporaryDirectory() as directory:
        renderer = locales.plain_renderer(Path(directory))
        result = measure(renderer, frozenset(installed))
        print(json.dumps(result, indent=2, sort_keys=True))
