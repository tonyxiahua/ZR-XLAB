"""Observe one frame from an existing local zr-gui server without input.

GET requests only. Never looks for a server or starts one, never accesses the
camera or a guest's storage. Only sample quality, recognized public labels and
a digest are printed. No screen, paths, identifiers or OCR transcripts saved.
"""

import argparse
import hashlib
import http.client
import json
import re
import subprocess
import time
import unicodedata

WIDTH, HEIGHT = 1280, 800
RGB_SIZE = WIDTH * HEIGHT * 3
LANGS = {"en": "eng", "ja": "jpn+eng", "zh-cn": "chi_sim+eng", "zh-tw": "chi_tra+eng"}


def hints(text):
    """Return co-occurring label candidates in one OCR pass, never settings."""
    text = unicodedata.normalize("NFKC", text).replace("‑", "-").replace("‐", "-")
    rows = [
        re.sub(r"\s+", "", s.casefold()).replace("×", "x")
        for s in text.splitlines()
        if s.strip()
    ]
    panel = "\n".join(rows)
    items = set()
    if re.search(r"firmwareversion|ファームウェアバージョン|固件版本|韌體版本", panel):
        items.add("firmware_heading")
        if re.search(
            r"(?<![a-z0-9])c[ \t]*:?[ \t]*2[ \t]*[.][ \t]*00(?![a-z0-9])",
            text.casefold(),
        ):
            items.add("firmware_c200_candidate")
    if re.search(r"language|言語|语言|語言", panel):
        items.add("language_label")
        known = {
            "english",
            "日本語",
            "简体中文",
            "繁體中文",
            "中文(简体)",
            "中文(繁體)",
            "español",
            "français",
            "deutsch",
            "italiano",
            "한국어",
        }
        # Limit inference: a heading or one current value is not a language list.
        choices = [{name for name in known if name in row} for row in rows]
        if (
            sum(bool(names) for names in choices) >= 2
            and len(set().union(*choices)) >= 2
        ):
            items.add("several_language_rows_candidate")
    if any("s-log3" in row and "s-gamut3.cine" in row for row in rows):
        items.add("sony_pair_same_row")
    if any("log3g10" in row and "redwidegamutrgb" in row for row in rows):
        items.add("red_pair_same_row")
    if any("n-raw" in row and "3:2" in row for row in rows):
        items.add("nraw_3_2_label")
    if "r3dne" in panel:
        items.add("r3d_ne_label")
        if (
            re.search(
                r"framesize/framerate|画面尺寸/帧频|帧尺寸/帧频|畫面大小/每秒幅數|画像サイズ/フレームレート",
                panel,
            )
            and re.search(r"(?<![0-9])6048x4032(?![0-9])", panel)
            and "n-raw" not in panel
        ):
            items.add("r3d_ne_6048x4032_candidate")
    return sorted(items)


def recognize(data, language="en"):
    # Always run page segmentation independently. Don't join pieces from two
    # passes, languages or unrelated frames into a Sony/RED or version pair.
    candidates = set()
    for mode in ("6", "11"):
        res = subprocess.run(
            ["tesseract", "stdin", "stdout", "-l", LANGS[language], "--psm", mode],
            input=data,
            capture_output=True,
            timeout=16,
            check=True,
        )
        candidates.update(hints(res.stdout.decode("utf-8", errors="replace")))
    return sorted(candidates)


def reason(a, b, seq, rgb):
    """Evidence required beyond a boot timer. A pass only qualifies a sample."""
    for s in (a, b):
        if s.get("state") != "running" or s.get("firmware_fault"):
            return "not_running_or_faulted"
        if not s.get("run_id") or type(s.get("pid")) is not int or s["pid"] <= 0:
            return "no_process_identity"
        if (s.get("uptime_s") or 0) < 12:
            return "settling"
        if (s.get("width"), s.get("height")) != (WIDTH, HEIGHT):
            return "unknown_geometry"
    if (a["run_id"], a["pid"]) != (b["run_id"], b["pid"]) or b["uptime_s"] < a[
        "uptime_s"
    ]:
        return "session_changed"
    if b["composed_frames"] <= a["composed_frames"]:
        return "no_composition_growth"
    if not rgb or len(rgb) != RGB_SIZE:
        return "incomplete_frame"
    if not (0 < a["seq"] <= seq <= b["seq"]):
        return "frame_outside_interval"
    # A narrow brightness range or a single bright pixel is too little for
    # a menu reading. Test each pixel's green channel on a regular sparse grid.
    samples = sorted(rgb[1::51])
    if samples[-101] - samples[100] < 32:
        return "insufficient_text_contrast"
    return "sample_eligible"


def get(port, frame=False):
    if type(port) is not int or not (1 <= port <= 65535):
        raise ValueError("an explicit local zr-gui port is required")
    endpoint = "/api/frame" if frame else "/api/status"
    limit = RGB_SIZE if frame else 262144
    client = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
    try:
        client.request("GET", endpoint)
        r = client.getresponse()
        if frame and r.status == 204:
            return 0, b""
        mime = "application/octet-stream" if frame else "application/json"
        if r.status != 200 or r.headers.get_content_type() != mime:
            raise ValueError("zr-gui status or frame unavailable")
        body = r.read(limit + 1)
        if len(body) > limit:
            raise ValueError("oversize response")
        if not frame:
            return json.loads(body)
        if (
            int(r.getheader("X-Frame-Width", "0")),
            int(r.getheader("X-Frame-Height", "0")),
        ) != (WIDTH, HEIGHT):
            raise ValueError("unknown frame dimensions")
        return int(r.getheader("X-Frame-Seq", "0")), body
    finally:
        client.close()


def observe(port, language):
    result = {
        "schema": "zr-lcd-observation/1",
        "source": "local_emulator_ui",
        "camera_features_verified": [],
        "hints": [],
        "screen_saved": False,
    }
    a = get(port)
    if a.get("state") != "running" or not a.get("pid") or a.get("firmware_fault"):
        return dict(result, outcome="no_running_guest")
    time.sleep(0.5)
    seq, rgb = get(port, True)
    b = get(port)
    verdict = reason(a, b, seq, rgb)
    if verdict == "sample_eligible":
        ppm = f"P6\n{WIDTH} {HEIGHT}\n255\n".encode() + rgb
        result["hints"] = recognize(ppm, language)
        result["lcd_rgb_sha256"] = hashlib.sha256(rgb).hexdigest()
        result["ocr_model"] = language
    return dict(result, outcome=verdict)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument(
        "--port", required=True, type=int, help="An existing local zr-gui instance"
    )
    cli.add_argument("--language", choices=tuple(LANGS), default="en", help="OCR only")
    opts = cli.parse_args()
    try:
        print(json.dumps(observe(opts.port, opts.language), indent=2, sort_keys=True))
    except (
        OSError,
        ValueError,
        KeyError,
        TypeError,
        http.client.HTTPException,
        subprocess.SubprocessError,
    ):
        cli.exit(
            2,
            "No usable local LCD observation. Check the UI state and OCR installation.\n",
        )
