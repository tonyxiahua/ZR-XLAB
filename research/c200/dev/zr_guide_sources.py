"""Fetch only public Nikon HTML guide chapters used in the ZR C 2.00 study.

Run explicitly. No firmware, accounts, hardware, cookies, configuration files or
media. The offline audit never calls this module's download routine.
"""
from __future__ import annotations

import argparse
import re
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CACHE = ROOT / "build" / "checks" / "menu-audit"
BASE = "https://onlinemanual.nikonimglib.com/"
EDITIONS = (
    "ar", "bg", "cs", "da", "de", "el", "en", "es", "et", "fi", "fr",
    "hu", "id", "it", "ja", "kk", "ko", "lt", "lv", "nl", "no", "pl",
    "pt", "ro", "ru", "sk", "sl", "sr", "sv", "tr", "zh-cn-prc", "zh-cn", "zh-tw",
)
FOCUS = ("en", "zh-cn-prc", "zh-cn", "zh-tw", "ja", "ko")
DELTA = tuple(f"80-{i:02}" for i in range(1, 10))
VIDEO = ("09-04", "09-04-07", "09-04-05", "09-04-46", "19-01", "19-02", "19-11", "19-12")
BURST = ("18-01", "18-04")
REGIONS = ("en", "ja", "zh-cn", "zh-tw", "ko")
LISTINGS = tuple(f"downloadcenter/{lang}.html" for lang in REGIONS)
CONTROL = ("z8/ja/sum_language_315.html", "z8/en/sum_language_316.html")
# Opt-in table audit. Keep the earlier, narrower default download set stable.
SAVE_PAGES = frozenset(f"zr/{lang}/09-06-33.html" for lang in EDITIONS)


def sources() -> tuple[str, ...]:
    return (*[f"zr/{lang}/09-06.html" for lang in EDITIONS],
            *[f"zr/{lang}/{page}.html" for lang in FOCUS
              for page in ("03-06", "09-06-33")],
            *[f"zr/en/{page}.html" for page in (*DELTA, *VIDEO, *BURST)],
            *CONTROL, *LISTINGS)


def valid(data: bytes, key: str) -> bool:
    if (key not in sources() and key not in SAVE_PAGES) or not 5000 <= len(data) <= 1_500_000:
        return False
    if key in LISTINGS:
        return (b"ZR__0200.bin" in data and b"112.60" in data
                and b"crossgate.nikonimglib.com" in data)
    if not re.search(br"<main(?:\s|>)", data) or b"</main>" not in data:
        return False
    slug = Path(key).stem
    if key.startswith("zr/"):
        return f'data-mr-page-id="{slug}"'.encode() in data
    return slug.encode() in data


def url(key: str) -> str:
    if key not in sources() and key not in SAVE_PAGES:
        raise ValueError("Not in the list of public guide and release pages")
    if key in LISTINGS:
        return f"https://downloadcenter.nikonimglib.com/{Path(key).stem}/download/fw/611.html"
    return BASE + key


def fetch(key: str, dest: Path, refresh: bool = False) -> bool:
    if key not in sources() and key not in SAVE_PAGES:
        raise ValueError("Unknown public guide page")
    target = dest / key
    if not refresh and target.is_file() and valid(target.read_bytes(), key):
        return False
    for attempt in range(3):
        time.sleep((.35, 1.5, 5)[attempt])
        proc = subprocess.run(
            ["curl", "-q", "--proto", "=https", "--fail", "--silent", "--show-error",
             "--max-time", "25", "--max-filesize", "1500000", url(key)],
            capture_output=True, check=False)
        if proc.returncode == 0 and valid(proc.stdout, key):
            target.parent.mkdir(parents=True, exist_ok=True)
            temp = target.with_suffix(".part")
            temp.write_bytes(proc.stdout)
            temp.replace(target)
            return True
    raise RuntimeError(f"HTTP or page validation failed for {key}: {proc.stderr[:100]!r}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--cache", type=Path, default=CACHE)
    ap.add_argument("--refresh", action="store_true", help="Ignore cached pages")
    args = ap.parse_args()
    errors = []
    count = 0
    for route in sources():
        try:
            if fetch(route, args.cache, args.refresh):
                count += 1
                print(f"fetched {route}", flush=True)
        except RuntimeError as exc:
            errors.append(str(exc))
            print(exc, file=sys.stderr)
    print(f"pages={len(sources())} fetched={count} failures={len(errors)}")
    sys.exit(int(bool(errors)))
