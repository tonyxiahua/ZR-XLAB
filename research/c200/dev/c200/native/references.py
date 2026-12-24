"""Run recognition controls against public, pinned illustrations. No QEMU, no boot claim."""

import base64
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from dev.c200 import menu_atlas
from dev.c200.native import menu, screen, vision
from dev.c200.native import source as s

Z8 = "b01d1a6ab7c4db0db5419e74cc57f4c0366f84cf"
VERSION_ROWS = {
    "en": "5da75ce0f6f26a4bb1d52d4f79d81d4a24d6c8de4c5768b2dd9b6598bb5e17b0",
    "ja": "489e96e8d3d91c98f34f3c0a6952d6540140c4f19153aaca9eb865f3a95d4134",
    "zh-cn": "759d9083b4b2a8a21d21188a47f0a9e4cfd1df64baece525c10b81730b1b7882",
    "zh-tw": "2f43bd2856079350c2df2fca64d1497b190c6926c6223c1c9257c5eb03455548",
}
ZR = {
    "menu": "1407e4743ea7321e50dd13f437a706142db0feeae9f4c71089c58145b11fc4ef",
    "live-view": "a60b2772abd9bf20c39c6a28ea80affc5578a4a60e37d9d6f491751556fe42ed",
    "recording": "dadee1fafbdf3d2df0f513ae2a60cdb7e5ac348da32888105b5050d531fedc32",
}
PATCH = {
    "log-settings": "e7a8ce621bbe7bc277319fa9e62687bb456171b2cc5f54ec109b25f5886ef872",
    "opengate-frame-rates": "2caca19a8ca17ad9818caa33d9e9d95c5688c5251a21d468937e6fb7b764bfad",
    "video-file-type-nraw32": "cdfedd960ec0985c6d705661b9c33a3aa70a4d669d4e56c909c0d59c1b768be5",
}
GUIDES = {
    "en": "d39851f733168643d098d00ca188ed6c99d451e614510e8ab05ad560b7a08e35",
    "ja": "801910cd52205b94b8d9f40cc88175b17dd5507331431bfba739fbc89986958a",
    "zh-cn": "b949ea8bf4079ef3e9e06c64b9e7701d67c5da5796419af407fd9106e394232f",
    "zh-tw": "9b1350f9f13164c7a0699729e3bf0c2f68b9ebe9fec11302e21689a30b6f57ed",
}


def pixels(data, expected, delta=None):
    s.need(s.sha(data) == expected, "公开对照图版本不符。")
    crop = "" if delta is None else f"crop=794:496:{103 + delta[0]}:{251 + delta[1]},"
    result = subprocess.run(
        [
            "/opt/homebrew/bin/ffmpeg",
            "-v",
            "error",
            "-nostdin",
            "-protocol_whitelist",
            "pipe",
            "-f",
            "image2pipe",
            "-i",
            "pipe:0",
            "-vf",
            crop + "scale=1280:800:flags=neighbor",
            "-frames:v",
            "1",
            "-pix_fmt",
            "rgb24",
            "-f",
            "rawvideo",
            "pipe:1",
        ],
        env=s.CLEAN,
        input=data,
        capture_output=True,
        check=True,
        timeout=10,
    )
    s.need(len(result.stdout) == screen.lcd.RGB_SIZE, "对照图画幅不符。")
    return result.stdout


def picture(name):
    folder, ref = (
        (s.GUI, s.COMMIT) if name in ZR else (s.GUI.parent / "NikonFirmwarePatch", Z8)
    )
    return subprocess.check_output(
        ["/usr/bin/git", "-C", folder, "show", f"{ref}:docs/images/{name}.png"],
        env=s.CLEAN,
        timeout=10,
    )


def pipe_check(rgb):
    # Decode four copies in an invisible SDL test sink. Does not validate
    # a physical display and never presents a sample as a current LCD.
    with tempfile.TemporaryDirectory() as tmp:
        result = subprocess.run(
            screen.display_args(),
            input=rgb * 4,
            capture_output=True,
            timeout=10,
            check=False,
            env=dict(
                s.CLEAN,
                HOME=tmp,
                TMPDIR=tmp,
                SDL_VIDEODRIVER="dummy",
                SDL_AUDIODRIVER="dummy",
                SDL_RENDER_DRIVER="software",
            ),
        )
        s.need(result.returncode == 0 and not result.stderr, "LCD 输出管道检查失败。")
        return result.returncode


def version_row(lang, reader, read_lcd):
    # Some official SVGs contain multiple raster panels. Use only the
    # pinned embedded image for this locale. Never render SVG or annotations.
    raw = menu_atlas.cached(lang, "images/s0858.svg", False)
    items = re.findall(rb'data:image/(?:png|jpeg);base64,([^"]+)', raw)
    src = base64.b64decode(b"".join(items[0].split()), validate=True)
    rgb = pixels(src, VERSION_ROWS[lang])
    state = reader.menu_state(rgb)
    words = read_lcd(rgb)
    labels = screen.labels(rgb, "auto", words)
    mock = screen.Frame(
        "guide", 0, 0, 0, 0, 0, state["focus"], state["tab"], state["row"], rgb
    )
    return {
        "tab": state["tab"],
        "row": state["row"],
        "focus": state["focus"],
        "enabled": menu.Live(None, "auto", read_lcd).enabled(mock),
        "label": labels.get(state["row"]),
        "is_version_page": screen.page(rgb, "auto", words)[0],
    }


def checks():
    with s.dependencies() as (root, _, _), vision.worker(root) as read_lcd:
        s.load(root / "zrui/server.py", "zr_reader")
        reader = sys.modules["ai_control"]
        shifts = []
        zr = {}
        for name, expected in ZR.items():
            data = picture(name)
            rgb = pixels(data, expected, (0, 0))
            version, hints = screen.page(rgb, "en", read_lcd(rgb))
            zr[name] = {
                "menu": reader.menu_state(rgb),
                "rec": reader.is_recording(rgb),
                "version": version,
                "hints": hints,
            }
            if name == "menu":
                code = pipe_check(rgb)
                for dx in (-1, 0, 1):
                    for dy in (-1, 0, 1):
                        area = pixels(data, expected, (dx, dy))
                        state = reader.menu_state(area)
                        found = screen.labels(area, "auto", read_lcd(area))
                        shifts.append(
                            {
                                "x": dx,
                                "y": dy,
                                "tab": state["tab"],
                                "row": state["row"],
                                "lines": {str(k): v for k, v in found.items()},
                            }
                        )
        manual = {}
        for lang, expected in GUIDES.items():
            item = menu_atlas.source(lang, False)[1]["setup"]
            area = pixels(item["panel"], expected)
            state = reader.menu_state(area)
            manual[lang] = {
                "tab": state["tab"],
                "focus": state["focus"],
                "version_entry": version_row(lang, reader, read_lcd),
                "language_rows": [
                    k
                    for k, v in screen.labels(area, "auto", read_lcd(area)).items()
                    if v == "language"
                ],
                "has_manual_link": item["language_link_in_setup"],
            }
        z8 = {}
        for name, expected in PATCH.items():
            rgb = pixels(picture(name), expected)
            version, hints = screen.page(rgb, "en", read_lcd(rgb))
            z8[name] = {"version": version, "hints": hints}
        return {
            "schema": "zr-public-controls/1",
            "zr_gui": s.COMMIT,
            "z8_source": Z8,
            "manual": manual,
            "gui_screens": zr,
            "offsets": shifts,
            "z8_screens": z8,
            "headless_pipe_exit": code,
            "camera_guest_executed": False,
            "native_menu_confirmed": False,
            "camera_features_verified": [],
        }


if __name__ == "__main__":
    print(json.dumps(checks(), ensure_ascii=False, indent=2, sort_keys=True))
