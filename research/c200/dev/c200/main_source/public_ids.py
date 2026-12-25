"""Match public file identities only. No binary, attachment or preparation tool.

Six pinned documents are checked in memory. Only document identity and the
line numbers of exact length/digest matches are emitted. The git history check
requests commits and trees with blob filtering and never checks out a file.
"""

import json
import os
import re
import subprocess
import sys
import tempfile
import urllib.request
from pathlib import Path

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from dev.c200.d25.verify import exact
from dev.c200.main_source.menu_reports import Z8_MAIN
from dev.c200.native import inputs
from dev.c200.native import source as s

PINS = {
    "lab": [
        "Anasshlaibi/nikon-zr-opengate-lab",
        "277bdd9fb9dbd8d6fca6e6cc9bea92609c8cc02c",
        "firmware/original/MANIFEST.json",
        "44dffd3e3c4c22a314e4d39b627fb51f5666d29bb431315fb263944bd3ece26b",
    ],
    "upstream": [
        "WonderLantern/zr-qemu",
        "a188b3726b91eab6ae7ea217d0550f62887d10cf",
        "docs/zr-inputs.md",
        "715d5a3510ef8c175aa67178498c5f0c7bf3f3310d3755041fd9e65e7ba4072e",
    ],
    "fork": [
        "admbe/zr-qemu",
        "657f22fc52c54bb28ffb70e2ed33b17811f35a92",
        "docs/zr-inputs.md",
        "715d5a3510ef8c175aa67178498c5f0c7bf3f3310d3755041fd9e65e7ba4072e",
    ],
    "registry": [
        "tonyxiahua/ZR-XLAB",
        "f80ad885131dbbaabd9d6292f7b83b951af68157",
        "docs/zr-qemu-c200-inputs.md",
        "6ce4986e84f43cd0cd142586030cd3bbbe23466ea6589ecff59915e8de7adfe5",
    ],
    "gui": [
        "kaconAh/zr-gui",
        "fb2815b6c8a584e8e0d8a00fe18af24964ebd915",
        "docs/firmware-files.md",
        "34c406e7c570d9bcdf9ef6082c895040f5972f45d691967b22bc7acb38025b85",
    ],
    "z8": [
        "WonderLantern/z8-qemu",
        "c24e33460ab311b8b120b19ba25f532ccef1b391",
        "docs/firmware.md",
        "98b81a0ce1ecf9607107e7a1f113401b7079da6d7ca8a546c90b865771edc6ea",
    ],
}
LIMIT = 32 * 1024
LABELS = {
    "c200_update": (s.UPDATE_SIZE, s.UPDATE),
    "c111_main": (s.LEGACY_MAIN_SIZE, s.LEGACY_MAIN),
    "c200_main": (s.MAIN_SIZE, s.MAIN),
    "z8_c311_main": (81_807_709, Z8_MAIN),
}


def manifest(raw):
    rows = json.loads(raw, object_pairs_hook=inputs.unique)["firmware"]
    current = rows["ZR__0200.bin"]
    prior = rows["ZR__0111.bin"]
    # Keep the two records independent. Never take a digest from an adjacent row.
    exact(
        [
            current[k]
            for k in ("camera", "version", "size", "sha256", "main_payload_bytes")
        ],
        ["Nikon ZR", "C 2.00", s.UPDATE_SIZE, s.UPDATE, s.MAIN_SIZE],
    )
    exact(
        [
            prior[k]
            for k in ("camera", "version", "main_payload_bytes", "main_payload_sha256")
        ],
        ["Nikon ZR", "C 1.11", s.LEGACY_MAIN_SIZE, s.LEGACY_MAIN],
    )
    exact("main_payload_sha256" in current, False)


def hits(text):
    lines = text.casefold().splitlines()
    result = {}
    for label, (size, sha) in LABELS.items():
        number = re.compile(
            r"(?<!\d)" + r"[, _]?".join(f"{size:,}".split(",")) + r"(?!\d)"
        )
        digest = re.compile(r"(?<![a-f0-9])" + sha + r"(?![a-f0-9])")
        matches = {
            name: [i for i, line in enumerate(lines, 1) if pattern.search(line)]
            for name, pattern in (("length_lines", number), ("sha256_lines", digest))
        }
        if any(matches.values()):
            result[label] = matches
    return result


def report(fetch):
    documents = {}
    for key, (repo, rev, path, sha) in PINS.items():
        raw = fetch(repo, rev, path)
        s.need(len(raw) <= LIMIT and s.sha(raw) == sha, "文档身份不符。")
        if key == "lab":
            manifest(raw)
        documents[key] = {
            "repo": repo,
            "commit": rev,
            "path": path,
            "document_sha256": sha,
            "matches": hits(raw.decode("utf-8")),
        }
    return documents


def download(repo, rev, path):
    url = f"https://raw.githubusercontent.com/{repo}/{rev}/{path}"
    with urllib.request.urlopen(url, timeout=20) as response:
        s.need(response.geturl() == url, "资料来源发生重定向。")
        return response.read(LIMIT + 1)


def history():
    repo, rev, path, _ = PINS["lab"]
    with tempfile.TemporaryDirectory(prefix="zr-input-history-") as directory:

        def git(*args):
            return subprocess.run(
                ["/usr/bin/git", "--no-replace-objects", *args],
                cwd=directory,
                env={
                    **s.CLEAN,
                    "HOME": directory,
                    "GIT_CONFIG_NOSYSTEM": "1",
                    "GIT_TERMINAL_PROMPT": "0",
                    "GIT_NO_LAZY_FETCH": "1",
                    "GIT_CONFIG_GLOBAL": os.devnull,
                },
                capture_output=True,
                timeout=45,
                check=True,
            ).stdout.decode()

        git("init", "--quiet", "--bare")
        git(
            "fetch",
            "--quiet",
            "--no-tags",
            "--filter=blob:none",
            f"https://github.com/{repo}.git",
            rev,
        )
        commits = git("rev-list", "--reverse", "--timestamp", rev).splitlines()
        exact(len(commits), 9)
        versions = []
        for row in commits:
            ts, commit = row.split()
            mode, kind, oid, name = git("ls-tree", commit, "--", path).split()
            exact([mode, kind, name], ["100644", "blob", path])
            versions.append(
                {"commit": commit, "committed_unix": int(ts), "manifest_blob": oid}
            )
        exact(len({v["manifest_blob"] for v in versions}), 1)
        return versions


def online():
    documents = report(download)
    return {
        "schema": "zr-public-input-tables/1",
        "documents": documents,
        "manifest_history": history(),
        "matched_identities": {
            label: {"bytes": length, "sha256": digest}
            for label, (length, digest) in LABELS.items()
        },
        "application_files_downloaded": 0,
        "native_menu_confirmed": False,
    }


if __name__ == "__main__":
    if sys.argv[1:] != ["--online"]:
        raise SystemExit("仅加 --online 时读取六份固定公开清单与 Git 版本信息。")
    print(json.dumps(online(), indent=2, sort_keys=True))
