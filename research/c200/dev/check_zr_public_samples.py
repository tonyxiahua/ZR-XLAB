"""Inspect *only metadata* in seven public Nikon sample movies, without transcoding.

Use --clip for a local R3D/MOV. --online reads small HTTP ranges from public
unencrypted ZIPs linked by Nikon Japan. No clip, thumbnail, maker-note dump,
serial number or full archive is written. Reject changed sample metadata.
The output is not proof of a complete ZIP CRC, frame decoding, or sensor timing.
"""
from __future__ import annotations

import argparse
import io
import json
import struct
import subprocess
import zipfile
import zlib
from hashlib import sha256
from pathlib import Path
from urllib.request import Request, urlopen

PAGE = "https://nij.nikon.com/products/lineup/z_cinema/zr/features01.html"
BASE = "https://storage-nps.nikonimaging.com/"
ARCHIVES = {
    "zr-sample-r3d-files/Skin_Tone_Couple/ZR_Skin_Tone_Couple.R3D.zip": 2_360_094_545,
    "zr-sample-r3d-files/firmwareV2/R3DNE.zip": 6_666_546_593,
    "zr-sample-h265-files/firmwareV2/H265_Log3G10.zip": 698_516_846,
}
# Additional Nikon low-light comparison clips are opt-in via c200/before/iso.py.
# Keep the established seven-clip report and its checks unchanged.
ISO_ARCHIVES = {
    "zr-sample-r3d-files/Low-light_Performance/ZR_Low-light_Performance_ISO800.R3D.zip": 2_075_089_143,
    "zr-sample-r3d-files/Low-light_Performance/ZR_Low-light_Performance_ISO6400.R3D.zip": 2_025_270_524,
}
ISO_DIGESTS = {
    "ZR_Low-light_Performance_ISO800.R3D": "0722eec64bf6e929925eeda4d654998b62f0e22c35b6cb6e969bc6c026616773",
    "ZR_Low-light_Performance_ISO6400.R3D": "5cdf4d4d5702bf30a17c024b122f3193f7843c8857fe32077a748b3208a17c87",
}
# DEFLATE seek index for these exact, public *movie files*. Each pair means
# bytes back from the end of the compressed movie and bit alignment. Two
# independent block starts per end-of-file movie metadata box.
WINDOWS = {
    "B004_C296_100938-002.R3D": ((60286, 0), (307144, 0)),
    "B004_C305_1009K2-004.R3D": ((557657, 0), (409542, 1)),
    "B004_C312_1009FF-001.R3D": ((115665, 0), (198248, 0)),
    "B004_C297_1009ZG.MOV": ((31579, 0), (80801, 0)),
    "B004_C304_1009VA.MOV": ((29895, 0), (46290, 0)),
    "B004_C319_1009SJ.MOV": ((20033, 0), (102074, 0)),
}
# Fingerprints are of the moov boxes only, recalculated from the samples.
DIGESTS = {
    "ZR_Skin_Tone_Couple.R3D": "a5fbdaccc554e590c94a05ea6e5551c621e96afd20bcf071435f441212ea6834",
    "B004_C296_100938-002.R3D": "cb5141f0cc91c46260037a2c5e817b3c2d7416008a538ae39e755c5dd0017a8b",
    "B004_C305_1009K2-004.R3D": "e9145b77527e22b31e191d61d1dc3b1ea3f18a5edb243fdf5cf4e92c30498b17",
    "B004_C312_1009FF-001.R3D": "f3173eb6c5df22d20767079038da4fd736e1635e73f49da8888c4c2bc5ac5774",
    "B004_C297_1009ZG.MOV": "683a55d357fc593a7a0dad6402f49cf5219e1f8dd56becf066ffaa3c4031c8cf",
    "B004_C304_1009VA.MOV": "6ddcd28983ec5aecaef85aacbf4d3faf9c0b2004e9d46a214e50e61c680b968b",
    "B004_C319_1009SJ.MOV": "c259219814202c23fd4abca9be7a4836a98b6e2202960407430f991007cb6a01",
}


def require(ok, message):
    if not ok:
        raise ValueError(message)


class PublicZip(io.RawIOBase):
    """Bounded, read-only byte ranges for ZipFile's central directory and selected members."""

    def __init__(self, key):
        self.limit = (ARCHIVES | ISO_ARCHIVES)[key]
        self.url = BASE + key
        self.pos = self.received = 0
        self.cache = {}

    def seekable(self):
        return True

    def tell(self):
        return self.pos

    def seek(self, pos, whence=0):
        pos += (0, self.pos, self.limit)[whence]
        if pos < 0:
            raise OSError("Negative seek")
        self.pos = pos
        return pos

    def read(self, size=-1):
        a = self.pos
        b = self.limit if size < 0 else min(self.limit, a + size)
        if b <= a:
            return b""
        for (lo, hi), data in self.cache.items():
            if lo <= a and b <= hi:
                self.pos = b
                return data[a-lo:b-lo]
        lo = min(a, self.limit - 65536)
        hi = min(self.limit, max(b, lo + 65536))
        require(self.received + hi - lo <= 3 * 1024**2, "Public ZIP range budget exceeded")
        interval = f"{lo}-{hi-1}"
        req = Request(self.url, headers={"Range": f"bytes={interval}", "Accept-Encoding": "identity"})
        with urlopen(req, timeout=30) as reply:
            require(reply.status == 206 and reply.geturl() == self.url and
                    reply.headers.get("Content-Range") == f"bytes {interval}/{self.limit}",
                    "Unexpected URL, archive size or server ignored Range")
            data = reply.read(hi - lo + 1)
        require(len(data) == hi - lo, "Invalid range length")
        self.received += len(data)
        self.cache[(lo, hi)] = data
        self.pos = b
        return data[a-lo:b-lo]


def unpack_tail(tail, windows, size):
    """Discard earlier movie bytes, including any that depend on external byte history."""
    require(8 <= size <= 65536 and len(set(windows)) == 2, "Bad movie index")
    boxes = set()
    for length, shift in windows:
        require(0 < length <= len(tail) and 0 <= shift <= 7, "Wrong DEFLATE window")
        src = (int.from_bytes(tail[-length:], "little") >> shift).to_bytes(length, "little")
        # DEFLATE literally copies any prior history bytes it references. A
        # byte from unknown history cannot agree under these opposite fills.
        for byte in (0, 255):
            dc = zlib.decompressobj(-15, zdict=bytes([byte]) * 32768)
            result = dc.decompress(src, 1_000_000)
            require(dc.eof and not dc.unconsumed_tail and len(dc.unused_data) <= int(shift > 0)
                    and len(result) >= size, "Truncated or unexpected ZIP member")
            boxes.add(result[-size:])
    require(len(boxes) == 1, "Movie metadata depends on missing bytes or disagrees across windows")
    return boxes.pop()


def read_movie(reader, archive, info):
    name = Path(info.filename).name
    pins = DIGESTS | ISO_DIGESTS
    require(name in pins and not info.flag_bits & 1 and info.compress_type == zipfile.ZIP_DEFLATED,
            "Unexpected, protected or unsupported archive member")
    with archive.open(info) as member:
        header = member.read(128)
    require(header[:8] == struct.pack(">I4s", 20, b"ftyp"), "Missing file-type box")
    if name not in WINDOWS:
        size, kind = struct.unpack_from(">I4s", header, 20)
        require(kind == b"moov" and 8 <= size <= 600000, "Unexpected baseline box")
        with archive.open(info) as member:
            moov = member.read(20 + size)[20:]
    else:
        start = 28 if header[24:28] == b"wide" else 20
        media, kind = struct.unpack_from(">I4s", header, start)
        if media == 1:
            media = struct.unpack_from(">Q", header, start + 8)[0]
            require(media >= 16, "Invalid extended media length")
        require(kind == b"mdat" and media >= 8, "Missing media data box")
        size = info.file_size - start - media
        reader.seek(info.header_offset)
        local = reader.read(30)
        require(local.startswith(b"PK\x03\x04"), "Bad public archive entry")
        n, extra = struct.unpack_from("<HH", local, 26)
        end = info.header_offset + 30 + n + extra + info.compress_size
        length = max(n for n, _ in WINDOWS[name])
        reader.seek(end - length)
        moov = unpack_tail(reader.read(length), WINDOWS[name], size)
    require(moov[:8] == struct.pack(">I4s", size, b"moov")
            and sha256(moov).hexdigest() == pins[name], f"Changed movie metadata in {name}")
    return header[:20], moov


def boxes(data):
    pos = 0
    while pos < len(data):
        require(len(data) - pos >= 8, "Truncated QuickTime header")
        length, kind = struct.unpack_from(">I4s", data, pos)
        require(8 <= length <= len(data) - pos, "Malformed QuickTime length")
        yield kind, data[pos + 8:pos + length]
        pos += length


def child(data, kind):
    matches = [b for name, b in boxes(data) if name == kind]
    require(len(matches) == 1, f"Missing or ambiguous {kind!r}")
    return matches[0]


def nctg_entries(nctg):
    sizes = {1: 1, 2: 1, 3: 2, 4: 4, 5: 8, 6: 1, 7: 1, 8: 2, 9: 4, 10: 8, 11: 4, 12: 8}
    pos = 0
    while pos < len(nctg):
        require(len(nctg) - pos >= 8, "Short Nikon tag header")
        tag, fmt, count = struct.unpack_from(">IHH", nctg, pos)
        require(fmt in sizes, "Unsupported record type")
        pos += 8
        end = pos + count * sizes[fmt]
        require(end <= len(nctg), "Truncated Nikon record")
        yield tag, fmt, count, nctg[pos:end]
        pos = end


def nikon_tags(nctg):
    # Only public ExifTool NCTG fields needed for the camera/geometry comparison.
    wanted = {2: ("Model", 2, 16), 3: ("Software", 2, 32), 34: ("FrameWidth", 3, 1),
              35: ("FrameHeight", 3, 1), 0x1013: ("ElectronicVR", 3, 1),
              0x200001b: ("CropHiSpeed", 3, 7)}
    result = {}
    for tag, fmt, count, raw in nctg_entries(nctg):
        if tag in wanted:
            name, expected, length = wanted[tag]
            require(name not in result and (expected, length) == (fmt, count),
                    "Unexpected tag format")
            if fmt == 2:
                value = raw.split(b"\x00", 1)[0].decode("ascii")
            else:
                numbers = list(struct.unpack(">" + "H" * count, raw))
                value = numbers if count > 1 else numbers[0]
            result[name] = value
    require(len(result) == len(wanted), "Incomplete Nikon fields")
    return result


def crosscheck(data, tags, video, exiftool):
    names = ["ImageWidth", "ImageHeight", "CompressorID", "VideoFrameRate"]
    if tags:
        names += list(tags) + ["FrameCount"]
    cmd = [str(exiftool), "-config", "", "-n", "-j", *["-" + n for n in names], "-"]
    measured = json.loads(subprocess.check_output(cmd, input=data, timeout=20))[0]
    target = dict(tags, ImageWidth=video["width"], ImageHeight=video["height"],
                  CompressorID=video["codec_tag_string"])
    if tags:
        target["CropHiSpeed"] = " ".join(map(str, tags["CropHiSpeed"]))
        target["FrameCount"] = int(video["nb_frames"])
    for k, v in target.items():
        require(measured.get(k) == v, f"ExifTool mismatch on {k}")
    a, b = map(int, video["r_frame_rate"].split("/"))
    require(abs(float(measured["VideoFrameRate"]) - a / b) < .001, "Frame rate mismatch")
    return sorted(names)


def analyze(name, ftyp, moov, exiftool):
    # Media remains absent. Reassemble metadata for header-only, allowlisted reads.
    data = ftyp + moov + struct.pack(">I4s", 8, b"mdat")
    fields = ("format_tags=encoder:stream=codec_tag_string,width,height,r_frame_rate,"
              "nb_frames,color_primaries,color_transfer,color_space,color_range,pix_fmt")
    cmd = ["ffprobe", "-v", "quiet", "-protocol_whitelist", "pipe", "-show_entries", fields,
           "-select_streams", "v:0", "-of", "json", "-i", "pipe:0"]
    probe = json.loads(subprocess.check_output(cmd, input=data, timeout=20))
    video = probe["streams"][0]
    udta = child(child(moov, b"moov"), b"udta")
    tags = {}
    if any(kind == b"NCDT" for kind, _ in boxes(udta)):
        tags = nikon_tags(child(child(udta, b"NCDT"), b"NCTG"))
    elif name.lower().endswith(".r3d"):
        raise ValueError("No Nikon ZR crop record. This R3D is outside the study.")
    record = {"name": name, "moov_sha256": sha256(moov).hexdigest(), "track": video,
              "nikon": tags, "container_encoder": probe.get("format", {}).get("tags", {}).get("encoder")}
    if exiftool:
        record["exiftool_matching_fields"] = crosscheck(data, tags, video, exiftool)
    return record


def local_header(stream):
    """Skip the media payload. Only plain, unfragmented camera samples are in scope."""
    limit = stream.seek(0, 2)
    pos, parts = 0, {}
    for _ in range(256):
        if pos == limit:
            break
        stream.seek(pos)
        head = stream.read(8)
        require(len(head) == 8, "Short atom header")
        length, kind = struct.unpack(">I4s", head)
        if length == 1:
            extra = stream.read(8)
            require(len(extra) == 8, "Short extended atom")
            head += extra
            length = struct.unpack(">Q", extra)[0]
        elif length == 0:
            length = limit - pos
        require(len(head) <= length <= limit - pos and kind != b"moof", "Invalid or fragmented movie")
        if kind in (b"moov", b"ftyp"):
            require(len(head) == 8 and len(head) <= length <= 16 * 1024**2 and kind not in parts,
                    "Unsupported metadata layout")
            parts[kind] = head + stream.read(length - len(head))
            require(len(parts[kind]) == length, "Truncated metadata")
        pos += length
    require(pos == limit and set(parts) == {b"ftyp", b"moov"}, "Missing or too many atoms")
    return parts[b"ftyp"], parts[b"moov"]


def check_file(path, exiftool=None):
    suffix = path.suffix.lower()
    require(suffix in {".mov", ".r3d"} and path.is_file(), "Expected a regular MOV/R3D file")
    with path.open("rb") as source:
        info = analyze("local" + suffix, *local_header(source), exiftool)
    tags = info["nikon"]
    if not tags:
        status = "no_nikon_geometry"
    else:
        require(tags["Model"].strip() == "NIKON ZR", "Not a Nikon ZR record")
        if tags["Software"].strip() != "NIKON ZR Ver.02.00":
            status = "different_or_unknown_camera_version"
        elif tags["CropHiSpeed"] == [6, 6064, 4040, 6064, 3416, 0, 312] and (
                tags["FrameWidth"], tags["FrameHeight"]) == (6048, 3402):
            track = info["track"]
            status = ("matches_official_6k_16_9_metadata"
                      if (track["codec_tag_string"], track["width"], track["height"])
                      == ("NR3D", 6060, 3410) else "track_and_nikon_geometry_need_review")
        else:
            status = "different_geometry_requires_review"
    return {"geometry_check": status, "movie": info,
            "scope": "No decoded pixels. No conclusion about gamut, view coverage or firmware identity."}


def run(exiftool=None):
    results = {}
    sizes = {}
    for key in ARCHIVES:
        with PublicZip(key) as reader, zipfile.ZipFile(reader) as archive:
            for info in archive.infolist():
                if not info.filename.endswith((".MOV", ".R3D")):
                    continue
                name = Path(info.filename).name
                require(name not in results, "Duplicated clip name")
                results[name] = analyze(name, *read_movie(reader, archive, info), exiftool)
            sizes[Path(key).name] = reader.received
    require(set(results) == set(DIGESTS), "Missing reference clips")
    return {"source": PAGE, "http_range_payload_bytes": sizes, "movies": list(results.values()),
            "scope": "Public QuickTime metadata only. No full-member CRC or image verification. "
                     "A version label does not establish byte identity with retail firmware.",
            "exiftool": subprocess.check_output([str(exiftool), "-config", "", "-ver"], text=True).strip()
            if exiftool else None,
            "ffprobe": subprocess.check_output(["ffprobe", "-version"], text=True).splitlines()[0]}


if __name__ == "__main__":
    args = argparse.ArgumentParser(description=__doc__)
    source = args.add_mutually_exclusive_group(required=True)
    source.add_argument("--online", action="store_true", help="Read public sample ranges")
    source.add_argument("--clip", type=Path, help="Read a local ZR MOV/R3D without network access")
    args.add_argument("--exiftool", type=Path, help="Cross-check using a local ExifTool executable")
    options = args.parse_args()
    result = (run(options.exiftool) if options.online
              else check_file(options.clip, options.exiftool))
    print(json.dumps(result, indent=2, sort_keys=True))
