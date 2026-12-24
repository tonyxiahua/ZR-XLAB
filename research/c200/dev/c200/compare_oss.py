"""Inventory the three public Nikon GPL source releases, without extracting anything.

Use only the official open-source disclosures. This does not process a camera
update, scan executable code, open a private setup or start a guest.
"""

import argparse
import hashlib
import json
import tarfile
from pathlib import Path

RELEASES = {
    "ZR_v2.00": "876ec9b7baf279fabf2e2fbd9f1d6bdb53da250e096949703d5d1c94973f518d",
    "ZR_v1.11": "876ec9b7baf279fabf2e2fbd9f1d6bdb53da250e096949703d5d1c94973f518d",
    "Z8_v3.11": "7e0d1f866dc96fb2b9fab3edb548a97aaa2fd2d64fade3078eac8f81cbed5f2a",
}
BASE = "https://imaging.nikon.com/imaging/oss/en/download/"
MAIN_BYTES = 89_067_221
CALIBRATION_BYTES = 268_435_456
DEFAULT = Path(__file__).resolve().parents[2] / "build/checks/zr-start/public"


def need(value, msg):
    if not value:
        raise ValueError(msg)


def source_members(path, version):
    """Match the exact public source release before visiting its metadata."""
    need(
        not path.is_symlink() and path.is_file(), "expected a local GPL source archive"
    )
    with path.open("rb") as f:
        digest = hashlib.file_digest(f, "sha256").hexdigest()
        need(digest == RELEASES[version], "review a changed source disclosure first")
        f.seek(0)
        records = {}
        with tarfile.open(fileobj=f, mode="r|xz") as outer:
            for item in outer:
                if item.isdir():
                    continue
                name = Path(item.name).name
                need(
                    item.isfile() and name.endswith(".tar.xz") and name not in records,
                    "unexpected outer entry",
                )
                sha = hashlib.sha256()
                count = 0
                with outer.extractfile(item) as component:
                    for chunk in iter(lambda: component.read(262144), b""):
                        count += len(chunk)
                        sha.update(chunk)
                need(count == item.size, "truncated GPL component")
                records[name] = {"bytes": count, "sha256": sha.hexdigest()}
    return {
        "page": BASE + version + ".html",
        "sha256": digest,
        "bytes": path.stat().st_size,
        "components": records,
    }


def inventory(path, previous):
    """Compare regular-file names and contents independently of archive dates."""
    with tarfile.open(path, mode="r|xz") as outer:
        for member in outer:
            if not member.isfile():
                continue
            name = Path(member.name).name
            row = previous["components"][name]
            names_and_content = []
            stats = {
                "regular_files": 0,
                "largest_file_bytes": 0,
                "matching_input_size": 0,
                "launch_json": 0,
            }
            with (
                outer.extractfile(member) as raw,
                tarfile.open(fileobj=raw, mode="r|xz") as archive,
            ):
                for part in archive:
                    if not part.isfile():
                        continue
                    file_hash = hashlib.sha256()
                    with archive.extractfile(part) as stream:
                        for chunk in iter(lambda: stream.read(262144), b""):
                            file_hash.update(chunk)
                    names_and_content.append((part.name, file_hash.hexdigest()))
                    stats["regular_files"] += 1
                    stats["largest_file_bytes"] = max(
                        stats["largest_file_bytes"], part.size
                    )
                    stats["matching_input_size"] += part.size in (
                        MAIN_BYTES,
                        CALIBRATION_BYTES,
                    )
                    stats["launch_json"] += (
                        Path(part.name).name.lower() == "launch.json"
                    )
            stats["regular_file_tree_sha256"] = hashlib.sha256(
                json.dumps(sorted(names_and_content), separators=(",", ":")).encode(
                    "ascii"
                )
            ).hexdigest()
            row["member_metadata"] = stats


def summarize(records):
    need(set(records) == set(RELEASES), "missing releases")
    for version, obj in records.items():
        need(
            obj["sha256"] == RELEASES[version]
            and obj["page"] == BASE + version + ".html",
            "wrong version",
        )
        need(
            obj["bytes"] == (122_460_524 if version.startswith("Z8") else 123_649_884),
            "unexpected archive size",
        )
        for row in obj["components"].values():
            meta = row["member_metadata"]
            need(
                meta["regular_files"] > 0
                and 0 < meta["largest_file_bytes"] < MAIN_BYTES
                and meta["launch_json"] == meta["matching_input_size"] == 0,
                "review additional runtime files",
            )
    a, b, c = (records[n]["components"] for n in RELEASES)
    need(len(a) == len(b) == 12 and len(c) == 9 and a == b, "release inventory changed")
    common = a.keys() & c.keys()
    return {
        "identical_zr_public_sources": True,
        "identical_compressed_components": sorted(
            k for k in common if a[k]["sha256"] == c[k]["sha256"]
        ),
        "same_file_trees": sorted(
            k for k in common if a[k]["member_metadata"] == c[k]["member_metadata"]
        ),
        "same_name_different_trees": sorted(
            k for k in common if a[k]["member_metadata"] != c[k]["member_metadata"]
        ),
        "zr_only_names": sorted(a.keys() - c.keys()),
        "z8_only_names": sorted(c.keys() - a.keys()),
        "regular_files": {
            n: sum(
                v["member_metadata"]["regular_files"]
                for v in release["components"].values()
            )
            for n, release in records.items()
        },
        "ready_to_run_inputs_found": False,
        "can_infer_proprietary_feature_state": False,
    }


def zr_only(path):
    """Recheck the public ZR 2.00 GPL inventory without sourcing older versions."""
    version = "ZR_v2.00"
    need(
        not path.is_symlink() and path.is_file() and path.stat().st_size == 123_649_884,
        "expected the unmodified Nikon ZR v2.00 GPL source archive",
    )
    record = source_members(path, version)
    inventory(path, record)
    items = [row["member_metadata"] for row in record["components"].values()]
    return {
        "bytes": record["bytes"],
        "components": len(items),
        "disclosure_sha256": record["sha256"],
        "launch_json": sum(row["launch_json"] for row in items),
        "matching_input_size": sum(row["matching_input_size"] for row in items),
        "name": version,
        "regular_files": sum(row["regular_files"] for row in items),
    }


def analyze(folder):
    records = {}
    seen = {}
    for version in RELEASES:
        path = folder / (version + "-GPL_sources.tar.xz")
        rec = source_members(path, version)
        if rec["sha256"] in seen:
            original = seen[rec["sha256"]]
            for name, row in rec["components"].items():
                need(row["sha256"] == original[name]["sha256"], "component mismatch")
                row["member_metadata"] = original[name]["member_metadata"]
        else:
            inventory(path, rec)
            seen[rec["sha256"]] = rec["components"]
        records[version] = rec
    return {
        "schema": "zr-disclosures/1",
        "source_archives": records,
        "summary": summarize(records),
    }


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder", type=Path, nargs="?", default=DEFAULT)
    mode = p.add_mutually_exclusive_group()
    mode.add_argument("--verify", type=Path)
    mode.add_argument(
        "--zr-only",
        type=Path,
        metavar="ZR_v2.00-GPL_sources.tar.xz",
        help="只核对尼康公开的 ZR 2.00 GPL 源码包。",
    )
    opts = p.parse_args()
    if opts.zr_only:
        result = zr_only(opts.zr_only)
    elif opts.verify:
        saved = json.loads(opts.verify.read_text())
        result = summarize(saved["source_archives"])
        need(
            saved["schema"] == "zr-disclosures/1" and saved["summary"] == result,
            "inconsistent report",
        )
    else:
        result = analyze(opts.folder)
    print(json.dumps(result, indent=2, sort_keys=True))
