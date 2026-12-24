"""Read the documented ISO and ISO2 tags from five public Nikon R3D NE samples.

The two field names never establish two sensor reads or the selected base.
No frames, proxy tracks, sound or identifying fields are kept. Source for the
public fields: https://exiftool.sourceforge.net/TagNames/Nikon.html#ISOInfo
"""

import argparse
import json
import struct
import subprocess
import sys
import zipfile
from pathlib import Path

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from dev import check_zr_public_samples as media

V2 = "zr-sample-r3d-files/firmwareV2/R3DNE.zip"
NAMES = set(media.ISO_DIGESTS) | {n for n in media.WINDOWS if n.endswith(".R3D")}
FIELDS = (
    "ISO",
    "ISO2",
    "ISOExpansion",
    "ISOExpansion2",
    "Model",
    "Software",
    "FrameWidth",
    "FrameHeight",
    "FrameCount",
    "ExposureTime",
    "FNumber",
    "ElectronicVR",
    "CropHiSpeed",
)


def iso_info(nctg):
    records = [
        (fmt, count, payload)
        for tag, fmt, count, payload in media.nctg_entries(nctg)
        if tag == 0x2000025
    ]
    media.require(len(records) == 1, "Missing or ambiguous Nikon ISOInfo")
    fmt, count, payload = records[0]
    media.require((fmt, count) == (7, 14), "Unexpected ZR ISOInfo sample format")
    first, expansion, second, other = struct.unpack_from(">B3xHB3xH", payload)
    media.require(
        expansion == other == 0, "Extended ISO samples are outside this comparison"
    )
    return {"ISO": 100 * 2 ** (first / 12 - 5), "ISO2": 100 * 2 ** (second / 12 - 5)}


def inspect(name, ftyp, moov, exiftool):
    meta = media.child(media.child(media.child(moov, b"moov"), b"udta"), b"NCDT")
    tags = media.child(meta, b"NCTG")
    expected = {**media.nikon_tags(tags), **iso_info(tags)}
    expected["CropHiSpeed"] = " ".join(map(str, expected["CropHiSpeed"]))
    command = [str(exiftool), "-config", "", "-n", "-j", "-G1"]
    command += ["-Nikon:" + field for field in FIELDS]
    data = ftyp + moov + struct.pack(">I4s", 8, b"mdat")
    raw = json.loads(subprocess.check_output(command + ["-"], input=data, timeout=25))[
        0
    ]
    values = {key: raw["Nikon:" + key] for key in FIELDS}
    media.require(
        all(values[k] == v for k, v in expected.items()), "Metadata disagreement"
    )
    media.require(
        values["Model"] == "NIKON ZR"
        and values["ISOExpansion"] == values["ISOExpansion2"] == 0,
        "Unexpected camera or expanded ISO mode",
    )
    return {"sample": name, "moov_sha256": media.sha256(moov).hexdigest(), **values}


def compare(exiftool):
    data = {}
    sizes = {}
    for key in (*media.ISO_ARCHIVES, V2):
        with media.PublicZip(key) as reader, zipfile.ZipFile(reader) as archive:
            for info in archive.infolist():
                name = Path(info.filename).name
                if name not in NAMES:
                    continue
                media.require(name not in data, "Duplicate sample")
                media.require(
                    (key == V2 and name in media.WINDOWS)
                    or Path(key).name == name + ".zip",
                    "Sample not expected in this archive",
                )
                data[name] = inspect(
                    name, *media.read_movie(reader, archive, info), exiftool
                )
            sizes[Path(key).name] = reader.received
    media.require(set(data) == NAMES and len(data) == 5, "Missing sample")
    return {
        "source": media.PAGE,
        "schema": "zr-public-iso/1",
        "http_range_payload_bytes": sizes,
        "comparison": sorted(data.values(), key=lambda d: d["sample"]),
        "base_iso_read_directly": False,
        "simultaneous_gain_verified": False,
        "video_frames_decoded": 0,
        "camera_connected": False,
    }


if __name__ == "__main__":
    p = argparse.ArgumentParser(
        description="交叉核对公开 ZR 样片的 ISO 字段与画幅。仅读取文件头和索引。"
    )
    p.add_argument(
        "--online",
        action="store_true",
        required=True,
        help="从尼康日本页面列出的三个公开样片压缩包读取有限范围。",
    )
    p.add_argument(
        "--exiftool",
        required=True,
        type=Path,
        help="已安装的 ExifTool 程序路径。实测版本 13.68。",
    )
    args = p.parse_args()
    print(
        json.dumps(
            compare(args.exiftool.resolve(strict=True)), sort_keys=True, indent=2
        )
    )
