"""No camera files, processes, public network or private folder inventory."""

import json
from pathlib import Path
from types import SimpleNamespace as Row

import pytest

from dev.c200.five import run
from dev.c200.main_source import publication, registration, span
from dev.c200.native import source as s

TREE = "0000000010000000-0000000017ffffff (prio 0, romd): z9.main-image"
MAP = Row(base=0x10000000, entry=0x10001000)
BANK = Row(name="part.one", address=0x16000000, length=123)
ROWS = (
    f'addr=0x{MAP.entry:x} size=0x{s.MAIN_SIZE:x} mem=ram name="/a b/kernel.img"\n'
    f'addr={BANK.address:x} size={BANK.length:x} mem=ram name="/a b/part.one"\n'
)


def match(rows=ROWS, tree=TREE, banks=(BANK,)):
    d = Path("/a b")
    return registration.reconcile(tree, rows, MAP, d, d / "kernel.img", banks)


def test_private_file_names_and_addresses_are_not_serialized():
    # ROM rows may be reordered by QEMU, and displayed with or without 0x.
    result = match("\r\n".join(reversed(ROWS.splitlines())))
    assert result == {
        "kernel_registered_bytes": s.MAIN_SIZE,
        "other_files": 1,
        "other_registered_bytes": 123,
        "in_bounds_without_overlap": True,
    }


@pytest.mark.parametrize(
    "rows",
    [
        ROWS[:-4],
        ROWS + ROWS,
        ROWS.splitlines()[0],
        ROWS.replace(f"{s.MAIN_SIZE:x}", f"{s.MAIN_SIZE - 1:x}"),
        ROWS.replace("10001000", "10001001"),
        ROWS.replace("7b", "7c"),
        ROWS.replace("kernel.img", "wrong.img"),
        ROWS.replace("part.one", "kernel.img"),
        ROWS.replace("16000000", "16000001"),
        ROWS.replace("ram", "bad"),
        ROWS.replace("addr=", "noise addr="),
        ROWS.replace("a b/", "elsewhere/"),
    ],
)
def test_wrong_rom_metadata_is_rejected(rows):
    with pytest.raises(s.Stop):
        match(rows)


@pytest.mark.parametrize(
    "tree",
    [
        "",
        TREE + "\n" + TREE,
        TREE.replace("17fff", "16fff"),
        TREE.replace("main-image", "other"),
    ],
)
def test_window_must_be_exact(tree):
    with pytest.raises(s.Stop):
        match(tree=tree)


def test_overlap_fails_even_if_rom_report_agrees():
    b = Row(name=BANK.name, address=MAP.entry + s.MAIN_SIZE - 1, length=123)
    with pytest.raises(s.Stop, match="重叠"):
        match(ROWS.replace("16000000", f"{b.address:x}"), banks=(b,))


@pytest.mark.parametrize(
    "option",
    [
        "--menu",
        "--version",
        "--stage-only",
        "--compare-five",
        "--verify",
        "--span-test",
        "--languages",
    ],
)
def test_paused_load_excludes_other_modes(option):
    with pytest.raises(SystemExit):
        run.arguments(["--load-only", option])


@pytest.mark.parametrize("option", ["--main", "--prepared", "--main-dir"])
def test_self_test_never_accepts_camera_paths(option):
    with pytest.raises(SystemExit):
        run.arguments(["--span-test", option, "/private"])


def test_diagnostic_headers_are_distinct_and_tail_is_included():
    assert span.WORDS * 8 + span.TAIL + span.HEAD == s.MAIN_SIZE
    assert span.TAIL == 5 and len({*span.IMAGE_PINS, s.MAIN}) == 3
    assert s.digest(Path(span.__file__).with_name("span.S")) == span.SOURCE


def test_lfs_is_counted_not_loaded():
    payload = (
        b"version https://git-lfs.github.com/spec/v1\noid sha256:example\nsize 1\n"
    )
    oid = b"1" * 40
    data = oid + b" blob " + str(len(payload)).encode() + b"\n" + payload + b"\n"
    facts = publication.inspect_blobs(data, [oid], {oid: len(payload)}, "ZR-XLAB")
    assert facts[oid] == {"pointer": True}
    assert "example" not in json.dumps(facts[oid])
    with pytest.raises(s.Stop):
        publication.inspect_blobs(data[:-1], [oid], {oid: len(payload)}, "ZR-XLAB")


def test_preview_markers_do_not_claim_runtime_or_qualification():
    data = b"function toggleMenu(){} function renderMenuBody(){}"

    def check(body):
        raw = b"abc blob " + str(len(body)).encode() + b"\n" + body + b"\n"
        return publication.inspect_blobs(raw, [b"abc"], {b"abc": len(body)}, "preview")[
            b"abc"
        ]

    assert check(data) == {"pointer": False, "local": True, "runtime": False}
    assert check(data + b"fetch('/demo')")["runtime"] is True
    assert check(data + b"<script src='app.js'>")["runtime"] is True
