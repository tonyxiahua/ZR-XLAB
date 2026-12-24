"""Measure Nikon's public setup-menu illustrations without distributing them.

Optional --fetch visits only the documented Nikon manual. The output is a
table of hashes, page links, tab/row observations and checks. These are
reference illustrations, not fresh camera or emulator menu captures.
"""

import argparse
import base64
import hashlib
import io
import json
import re
import struct
import subprocess
import tarfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CACHE = ROOT / "build" / "checks" / "c200-lab" / "manual"
EDITS = [
    "ar",
    "bg",
    "cs",
    "da",
    "de",
    "el",
    "en",
    "es",
    "et",
    "fi",
    "fr",
    "hu",
    "id",
    "it",
    "ja",
    "kk",
    "ko",
    "lt",
    "lv",
    "nl",
    "no",
    "pl",
    "pt",
    "ro",
    "ru",
    "sk",
    "sl",
    "sr",
    "sv",
    "tr",
    "zh-cn-prc",
    "zh-cn",
    "zh-tw",
]
HOST = "https://onlinemanual.nikonimglib.com/zr/"
GUI = "fb2815b6c8a584e8e0d8a00fe18af24964ebd915"


def digest(data):
    return hashlib.sha256(data).hexdigest()


def url(edition, page):
    if edition not in EDITS or not re.fullmatch(
        r"03-06\.html|09-06\.html|images/s[0-9]{4}\.svg", page
    ):
        raise ValueError("unexpected manual asset")
    return HOST + edition + "/" + page


def cached(edition, page, fetch):
    link = url(edition, page)
    p = CACHE / (edition + "-" + page.replace("/", "-"))
    if p.exists():
        return p.read_bytes()
    if not fetch:
        raise FileNotFoundError("missing public guide page, run with --fetch")
    for delay in (0.45, 1.5, 5):
        time.sleep(delay)
        proc = subprocess.run(
            [
                "curl",
                "-q",
                "--proto",
                "=https",
                "--max-time",
                "24",
                "--max-filesize",
                "1800000",
                "--fail",
                "--silent",
                "--show-error",
                link,
            ],
            capture_output=True,
            check=False,
            timeout=28,
        )
        data = proc.stdout
        if proc.returncode or len(data) < 5000 or len(data) > 1800000:
            continue
        if (
            page.endswith("html")
            and b"<main" in data
            and b"</main>" in data
            or page.endswith("svg")
            and re.search(rb"data:image/(?:png|jpeg);base64,", data)
        ):
            p.parent.mkdir(exist_ok=True, parents=True)
            tmp = p.with_suffix(".part")
            tmp.write_bytes(data)
            tmp.replace(p)
            return data
    raise ValueError("manual asset unavailable: " + link)


def read_panel(svg):
    # Do not execute or render SVG. Read only the single embedded PNG or JPEG.
    items = re.findall(rb'data:image/(png|jpeg);base64,([^"]+)', svg)
    if len(items) != 1:
        raise ValueError("need exactly one manual panel")
    b = base64.b64decode(b"".join(items[0][1].split()), validate=True)
    if items[0][0] == b"jpeg":
        if b.startswith(b"\xff\xd8\xff") and b.endswith(b"\xff\xd9"):
            return b  # dimensions independently checked by Pillow in the sandbox
        raise ValueError("invalid JPEG")
    if not b.startswith(b"\x89PNG\r\n\x1a\n") or b[12:16] != b"IHDR":
        raise ValueError("invalid panel")
    w, h = struct.unpack_from(">II", b, 16)
    if not (1250 <= w <= 1310 and 780 <= h <= 820):
        raise ValueError(f"new LCD resolution {w} x {h}")
    return b


def source(edition, fetch):
    result = {}
    for section, page in (("setup", "09-06.html"), ("initial", "03-06.html")):
        doc = cached(edition, page, fetch)
        main = doc.decode().split("<main", 1)[1].split("</main>", 1)[0]
        panels = re.findall(r'<img[^<>]*?src="(images/s[0-9]{4}\.svg)"', main)
        if not panels:
            raise ValueError(f"{edition} no panel on {page}")
        key = panels[0]
        panel = read_panel(cached(edition, key, fetch))
        result[section] = {
            "url": url(edition, page),
            "page_sha256": digest(doc),
            "svg": url(edition, key),
            "panel_sha256": digest(panel),
            "panel": panel,
            "language_link_in_setup": 'href="09-06-04.html"' in main
            if section == "setup"
            else None,
        }
    return edition, result


def collect(fetch):
    def task(lang):
        try:
            return source(lang, fetch)
        except (ValueError, OSError, IndexError, subprocess.SubprocessError) as err:
            return lang, {"error": str(err)}

    with ThreadPoolExecutor(max_workers=3) as pool:
        results = dict(pool.map(task, EDITS))
    errors = {key: v["error"] for key, v in results.items() if "error" in v}
    if errors:
        raise ValueError(str(errors))
    return results


def measure(panels, reference):
    image = json.loads(
        subprocess.check_output(
            ["docker", "image", "inspect", "zr-xlab-gui-board:fb2815b"], timeout=30
        )
    )[0]
    if image["Config"]["Labels"]["org.opencontainers.image.revision"] != GUI:
        raise RuntimeError("wrong image")
    control = subprocess.check_output(
        ["git", "-C", ROOT.parent / "zr-gui", "show", GUI + ":zrui/ai_control.py"],
        timeout=30,
    )
    payload = io.BytesIO()
    with tarfile.open(fileobj=payload, mode="w") as archive:
        files = {"zrui/ai_control.py": control, "panels/reference": reference}
        for key, data in panels.items():
            if re.fullmatch("[a-z-]+", key) is None or key == "reference":
                raise ValueError("unexpected case name")
            files["panels/" + key] = data
        for key, blob in files.items():
            item = tarfile.TarInfo(key)
            item.size = len(blob)
            archive.addfile(item, io.BytesIO(blob))
    script = Path(__file__).with_name("measure_rows.py").read_text()
    cmd = [
        "docker",
        "run",
        "--rm",
        "--read-only",
        "--network",
        "none",
        "--cap-drop",
        "ALL",
        "--security-opt=no-new-privileges",
        "--pids-limit",
        "64",
        "--memory",
        "512m",
        "--tmpfs",
        "/tmp:rw,size=64m",
        "-e",
        "OPENBLAS_NUM_THREADS=1",
        "-i",
        image["Id"],
        "sh",
        "-ec",
        'cd /tmp && tar --no-same-owner -xf - && python3 -I -B -c "$1"',
        "sh",
        script,
    ]
    return json.loads(
        subprocess.check_output(cmd, input=payload.getvalue(), timeout=120)
    )


def analyze(data):
    reference = data["en"]["setup"]["panel"]
    result = measure(
        {
            k + "-" + phase: s["panel"]
            for k, pages in data.items()
            for phase, s in pages.items()
        },
        reference,
    )
    rows = {}
    for k, versions in data.items():
        rows[k] = {}
        for phase, item in versions.items():
            row = {name: value for name, value in item.items() if name != "panel"}
            row.update(result[k + "-" + phase])
            rows[k][phase] = row
    positive = {k for k, v in rows.items() if v["setup"]["language_link_in_setup"]}

    def on_row(phase, r):
        return sorted(
            k for k, v in rows.items() if v[phase]["speech_icon_1_based"] == r
        )

    def selected(r):
        return sorted(
            k for k, v in rows.items() if v["initial"]["selected_row_1_based"] == r
        )

    found = set(on_row("setup", 3))
    confidence = [
        v[phase]["scores"][2]
        for k, v in rows.items()
        for phase in ("setup", "initial")
        if k in positive and not (k == "en" and phase == "setup")
    ]
    negatives = [
        max(v[phase]["scores"])
        for k, v in rows.items()
        for phase in ("setup", "initial")
        if k not in positive
    ]
    total = [v for pages in rows.values() for v in pages.values()]
    return {
        "schema": "zr-guide-panels/1",
        "reference": "en/setup, row 3",
        "independent_calibration": False,
        "connected_camera": False,
        "firmware_version_visible": False,
        "versions": len(rows),
        "panels": len(total),
        "unique_rasters": len({r["panel_sha256"] for r in total}),
        "recognized_setup": sum(
            r["reader"]["menu_open"] and r["reader"]["tab"] == 4 for r in total
        ),
        "link_in_setup": len(positive),
        "icon_row_3_setup": len(found),
        "icon_row_3_initial": len(on_row("initial", 3)),
        "differs_from_html": sorted(positive ^ found),
        "setup_icon_not_detected": on_row("setup", None),
        "initial_icon_not_detected": on_row("initial", None),
        "initial_selection_row3": selected(3),
        "initial_selection_row4": selected(4),
        "third_row_positive_min_excluding_template": min(confidence),
        "no_language_highest_similarity": max(negatives),
        "gui_revision": GUI,
        "results": rows,
    }


def validate(r):
    rows = r["results"]
    if (
        set(rows) != set(EDITS)
        or r["versions"] != 33
        or r["panels"] != 66
        or any(
            r[k] is not False
            for k in (
                "connected_camera",
                "firmware_version_visible",
                "independent_calibration",
            )
        )
    ):
        raise ValueError("edition coverage changed")
    unique = set()
    for lang, cases in rows.items():
        if set(cases) != {"setup", "initial"}:
            raise ValueError("missing setup or initial screen")
        for name, scene in cases.items():
            unique.add(scene["panel_sha256"])
            if not scene["reader"]["menu_open"] or scene["reader"]["tab"] != 4:
                raise ValueError(f"setup tab not recognized in {lang} {name}")
            if (
                scene["url"]
                != url(lang, "09-06.html" if name == "setup" else "03-06.html")
                or len(scene["scores"]) != 7
                or not all(0 <= s <= 1 for s in scene["scores"])
            ):
                raise ValueError("invalid manual source or row similarity")
            first, second = sorted(scene["scores"], reverse=True)[:2]
            measured = (
                scene["scores"].index(first) + 1
                if first >= 0.72 and first - second >= 0.20
                else None
            )
            if measured != scene["speech_icon_1_based"]:
                raise ValueError("inconsistent icon detection")
            index = scene["reader"]["row"]
            if (index + 1 if index is not None else None) != scene[
                "selected_row_1_based"
            ]:
                raise ValueError("inconsistent list cursor")
            if scene["speech_icon_1_based"] != (None if lang == "ja" else 3):
                raise ValueError(f"unexpected Language icon in {lang} {name}")
        if cases["setup"]["language_link_in_setup"] != (lang != "ja"):
            raise ValueError(f"unexpected Language link in {lang}")
        expected = 4 if lang == "zh-cn-prc" else 3
        if cases["initial"]["selected_row_1_based"] != expected:
            raise ValueError(f"unexpected initial selection in {lang}")
    if (
        r["differs_from_html"]
        or r["recognized_setup"] != 66
        or len(unique) != r["unique_rasters"]
        or r["icon_row_3_setup"] != 32
        or r["icon_row_3_initial"] != 32
        or r["link_in_setup"] != 32
        or r["setup_icon_not_detected"] != ["ja"]
        or r["initial_icon_not_detected"] != ["ja"]
        or r["initial_selection_row4"] != ["zh-cn-prc"]
    ):
        raise ValueError("pixel vs guide mismatch")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--fetch", action="store_true", help="fetch missing public guide assets only"
    )
    parser.add_argument(
        "--screen", type=Path, help="optional existing LCD-only PNG or JPEG, read-only"
    )
    args = parser.parse_args()
    if args.screen is not None:
        if (
            args.screen.is_symlink()
            or not args.screen.is_file()
            or args.screen.stat().st_size > 6_000_000
        ):
            raise ValueError("expected a small regular LCD capture")
        ref = source("en", args.fetch)[1]["setup"]["panel"]
        result = measure({"sample": args.screen.read_bytes()}, ref)["sample"]
        print(
            json.dumps(
                {
                    "observation": result,
                    "interpretation": "A non-match is inconclusive. No region, firmware or list of languages inferred.",
                },
                indent=2,
            )
        )
        return
    report = analyze(collect(args.fetch))
    print(json.dumps(report, ensure_ascii=False, indent=2))
    validate(report)


if __name__ == "__main__":
    main()
