"""Offline, fail-closed comparison of Nikon's ZR guides and release listings.

These are *public-interface* observations. A missing guide entry says nothing
about bytes in an installed firmware image. No camera or firmware is opened.
"""
from __future__ import annotations

import argparse
from collections import Counter
from hashlib import sha256
from html import unescape
import json
from pathlib import Path
import re
import sys
from unicodedata import normalize

if __package__:
    from . import zr_guide_sources as refs
else:
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import zr_guide_sources as refs


def require(condition, message):
    if not condition:
        raise ValueError(message)


def text(fragment):
    # Strip search/navigation and inactive contents before counting visible text.
    fragment = re.sub(r"<!--.*?-->|<(script|style|nav|template)\b.*?</\1>",
                      " ", fragment, flags=re.I | re.S)
    fragment = unescape(re.sub("<[^>]+>", " ", fragment))
    return " ".join(normalize("NFKC", fragment).split())


def bodies(source, tag):
    return re.findall(rf"<{tag}\b[^>]*>(.*?)</{tag}>", source, flags=re.I | re.S)


def one(source, tag):
    result = bodies(source, tag)
    require(len(result) == 1, f"Expected one {tag}, found {len(result)}")
    return result[0]


def data_rows(table):
    return [[text(c) for c in bodies(row, "td")] for row in bodies(one(table, "tbody"), "tr")]


def targets(html):
    # Nikon repeats the entire table of contents outside the actual page body.
    # Count stable destination IDs, not translated labels or repeated links.
    before = re.split(r"<main\b", html, 1)[0]
    links = re.findall(r'<a\b[^>]*data-target="([0-9-]+)"[^>]*href="([^"]+)"', before)
    require(len(links) >= 300 and all(v == k + ".html" for k, v in links),
            "Guide topic index missing or format changed")
    return {k for k, _ in links}


def setup_rows(html):
    body = one(one(html, "main"), "table")
    links = re.findall(r'href="(09-06-\d+)\.html"', one(body, "tbody"))
    require(len(links) == len(set(links)) >= 30 and {"09-06-51", "09-06-05"} <= set(links),
            "Setup table truncated or changed")
    return links


def languages(pages):
    def guide(lang, page="09-06"):
        return pages[f"zr/{lang}/{page}.html"]

    expected = set(refs.EDITIONS)
    ref = guide("en")
    ids = targets(ref)
    ref_rows = setup_rows(ref)
    require("09-06-04" in ref_rows and set(refs.DELTA) <= ids,
            "English language or C 2.00 control missing")
    summary = {}
    for lang in refs.EDITIONS:
        doc = guide(lang)
        require(set(re.findall(r'data-lang-dir="([^"]+)"', doc)) == expected,
                f"{lang}: edition set changed")
        toc, rows = targets(doc), setup_rows(doc)
        present = "09-06-04" in rows
        require(present == ("09-06-04" in toc), f"{lang}: menu and index disagree")
        require(set(refs.DELTA) <= toc, f"{lang}: C 2.00 supplement missing")
        rec = {"topics": len(toc), "setup_items": len(rows), "language_item": present,
               "topics_removed_vs_en": sorted(ids - toc), "topics_added_vs_en": sorted(toc - ids),
               "setup_removed_vs_en": sorted(set(ref_rows) - set(rows)),
               "setup_added_vs_en": sorted(set(rows) - set(ref_rows))}
        if lang in refs.FOCUS:
            startup = text(one(guide(lang, "03-06"), "main"))
            saved = one(one(guide(lang, "09-06-33"), "main"), "table")
            require(len(data_rows(saved)) >= 100 and len(startup) >= 350,
                    f"{lang}: insufficient onboarding/save evidence")
            # All six checked editions use the literal token Language when referenced.
            rec["startup_language_token"] = bool(re.search(r"\[\s*Language\s*\]", startup))
            rec["save_table_language_token"] = bool(re.search(r"Language", text(saved)))
        summary[lang] = rec
    z8 = {}
    for key in refs.CONTROL:
        title = text(one(one(pages[key], "main"), "h1"))
        z8[key.split("/")[1]] = "Language" in title
    require(all(z8.values()), "Z8 language page positive control missing")
    return {"zr_guide_editions": summary, "z8_language_heading": z8,
            "listed": sum(r["language_item"] for r in summary.values())}


def release_listings(pages):
    # Compare button destinations within each column. No URL is followed or output.
    buttons = []
    for key in refs.LISTINGS:
        doc = pages[key]
        links = re.findall(r'href="(https://crossgate\.nikonimglib\.com/[^"]+)"', doc)
        require(len(links) == 2 and "ZR__0200.bin" in doc and "112.60" in doc,
                f"{key}: unexpected release listing")
        buttons.append(tuple(map(unescape, links)))
    return {"listing_languages": list(refs.REGIONS), "name": "ZR__0200.bin",
            "displayed_size_mb": "112.60", "button_count_per_page": 2,
            "same_button_targets_by_position": len(set(buttons)) == 1}


def normalized_search(source):
    body = text(source).casefold()
    sep = r"[\s‐‑‒–—−_\-.\u00ad]*"
    terms = {
        "S-Log3": ("s", "log", "3"),
        "S-Gamut3": ("s", "gamut", "3"),
        "Log3G10": ("log", "3", "g", "10"),
        "Open Gate": ("open", "gate"),
        "desqueeze": ("de", "squeeze"),
        "R3D NE": ("r3d", "ne"),
        "3D LUT": ("3d", "lut"),
    }
    return [name for name, parts in terms.items()
            if re.search(r"(?<![a-z0-9])" + sep.join(parts) + r"(?![0-9])", body)]


def tone_modes(movie, update):
    table = bodies(movie, "table")[0]
    modes = {}
    for row in data_rows(table):
        key = row[0].strip(" []")
        labels = [a.strip() for a in re.findall(r"\[([^\]]+)\]", row[1])]
        require(key not in modes, "Duplicated video file type")
        unrelated = {"Video quality (N-RAW)", "Base ISO sensitivity"}
        modes[key] = [a for a in labels if a not in unrelated]
        require(set(modes[key]) <= {"SDR", "HLG", "N-Log", "Log3G10"},
                f"Review unexpected tone label in {key}")
    require(len(modes) == 7, "Video file type table changed")
    movie_text = text(movie)
    require(re.search(r"H\.265 8-bit \(MOV\) \] and \[ H\.264 8-bit \(MP4\) \] use \[ SDR \]",
                      movie_text), "Missing 8-bit SDR rule")
    for key in ("H.265 8-bit (MOV)", "H.264 8-bit (MP4)"):
        require(modes.get(key) == [], "Review 8-bit tone options")
        modes[key] = ["SDR"]
    h265 = "H.265 10-bit (MOV)"
    require(h265 in modes and modes.get("R3D NE 12-bit (R3D)") == ["Log3G10"],
            "Missing or changed RED controls")
    heading = text(one(update, "h1"))
    require("New tone mode" in heading and "Log3G10" in heading and h265 in heading
            and "Log3G10" not in modes[h265], "Cannot apply C 2.00 tone supplement")
    merged = {k: v.copy() for k, v in modes.items()}
    merged[h265].append("Log3G10")
    return {"guide_base": modes, "with_2.00_supplement": merged}


def frames(movie_table):
    tables = bodies(movie_table, "table")
    require(len(tables) >= 6, "Missing video size tables")
    headers = [(("N-RAW 12-bit, R3D NE 12-bit", "ProRes RAW HQ 12-bit"),
                ("N-RAW / R3D NE", "ProRes RAW HQ")),
               (("ProRes 422 HQ 10-bit", "H.265 10-bit/8-bit", "H.264 8-bit"),
                ("ProRes 422 HQ", "H.265", "H.264"))]
    options = {}
    for idx, (source, columns) in enumerate(headers):
        table = tables[idx]
        require(text(one(table, "thead")) == "Option Video file type " + " ".join(source),
                "Codec headings changed")
        for row in data_rows(table):
            require(len(row) == len(columns) + 1 and set(row[1:]) <= {"4", "—"} and "4" in row,
                    f"Unexpected format markers {row!r}")
            hit = re.fullmatch(
                r"\[ (?:\[(FX|DX)\] )?(\d+)×(\d+); ([\d.]+)p(?: ×([45]) \(slow-motion\))? \](?: [\d, ]+)?",
                row[0])
            require(hit, f"Unparsed frame rate {row[0]!r}")
            area, w, h, fps, slow = hit.groups()
            key = " ".join(i for i in (area, w + "x" + h) if i)
            mode = fps + "p" + (" slow x" + slow if slow else "")
            for col, flag in zip(columns, row[1:]):
                if flag == "4":  # Nikon HTML check-mark font.
                    selected = options.setdefault(col, {}).setdefault(key, [])
                    require(mode not in selected, f"Duplicate rate {key} {mode}")
                    selected.append(mode)
    r3d = [t for t in tables if text(one(t, "thead")) == "Option R3D MP4"]
    require(len(r3d) == 1, "R3D bitrate table missing")
    rates = {}
    for row in data_rows(r3d[0]):
        rate = re.search(r"\[FX\] 6048×3402; ([\d.]+)p", row[0])
        if rate:
            value = re.fullmatch(r"Approx\. (\d+) Mbps", row[1])
            require(value, "R3D bitrate unreadable")
            rates[rate[1] + "p"] = int(value[1])
    require(rates and list(rates) == options["N-RAW / R3D NE"]["FX 6048x3402"],
            "R3D main recording / rate lists disagree")
    sizes = sorted({key.split()[-1] for values in options.values() for key in values})
    full = []
    for size in sizes:
        w, h = map(int, size.split("x"))
        if 2 * w == 3 * h:
            full.append(size)
    return {"mode_groups": options, "sizes": sizes, "exact_3_by_2": full,
            "nominal_r3d_fx_6k_main_mbps": rates}


def coverage(pages):
    docs = {p: one(pages[f"zr/en/{p}.html"], "main")
            for p in (*refs.DELTA, *refs.VIDEO, *refs.BURST)}
    require("firmware version 1.10" in text(docs["80-01"])
            and all("2.00" in text(docs[p]) for p in refs.DELTA), "Firmware guide version drift")
    video = {p: normalized_search(docs[p]) for p in (*refs.DELTA, *refs.VIDEO)}
    require("Log3G10" in video["80-04"] and "3D LUT" in video["80-05"]
            and "R3D NE" in video["19-01"], "Positive control lost")
    require("aspect ratio is 16 : 9" in text(docs["19-11"]), "Recheck video aspect ratio")
    still = text(docs["18-01"])
    high = text(docs["18-04"])
    require(re.search(r"C15 .{0,12}C30 .{0,12}C60 .{0,30}FX .{0,30}DX ", high)
            and re.search(r"C120 .{0,10}The only option.{0,24}DX ", high)
            and "in JPEG format" in high
            and "Image size is fixed at [ Large ]" in high
            and "[ FX (36×24) ] Large (6048 × 4032 pixels)" in still,
            "Recheck the still photography controls")
    return {
        "guide_full_text_hits_by_chapter": video,
        "matched_pages": dict(Counter(term for hits in video.values() for term in hits)),
        "tone_modes": tone_modes(docs["19-01"], docs["80-04"]),
        "video": frames(docs["19-02"]),
        "fx_large_stills": {"size": "6048x4032", "burst_formats": ["C15", "C30", "C60"],
                            "file": "JPEG", "C120": "DX only"}}


def run(cache):
    pages, evidence = {}, {}
    for key in refs.sources():
        data = (cache / key).read_bytes()
        require(refs.valid(data, key), f"Invalid cached source {key}")
        pages[key] = data.decode("utf-8")
        evidence[key] = {"url": refs.url(key), "html_sha256": sha256(data).hexdigest()}
    return {"scope": "Public ZR guide 1.10 + C 2.00 supplement and download-page HTML only. "
                     "No firmware, no hardware and no inference of absence from undocumented status.",
            "language": languages(pages), "firmware_listings": release_listings(pages),
            "recording": coverage(pages), "source_pages": evidence}


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--cache", type=Path, default=refs.CACHE)
    ap.add_argument("--output", type=Path, help="Write results as JSON (default stdout)")
    args = ap.parse_args()
    result = run(args.cache)
    encoded = json.dumps(result, indent=2, sort_keys=True, ensure_ascii=False) + "\n"
    if args.output:
        args.output.write_text(encoded, encoding="utf-8")
    else:
        print(encoded, end="")


if __name__ == "__main__":
    main()
