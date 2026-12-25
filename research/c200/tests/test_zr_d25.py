"""Unit-sized text tokens and symbolic observations only. Do not run a guest."""

import json
import os
import shlex
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace

import pytest

from dev.c200.d25 import (
    build,
    compat,
    controls,
    navigation,
    qualify,
    run,
    stage,
    verify,
)
from dev.c200.d25 import profile as p
from dev.c200.native import host, menu, screen
from dev.c200.native import source as s


def spec():
    # Deliberately unrelated sizes, addresses and program, never a usable bank.
    return p.Profile(
        "nikon-zr-lab,example=on",
        tuple(
            p.Bank(k, 1024 * i, 301 if k == 9 else 13, 293 if k == 9 else 5)
            for i, k in enumerate(p.UI)
        ),
    )


def text_marker(bank):
    return b"test!" + bytes(bank.content - 5) + b"\xff" * 4 + b"ENDM"


def item(bank):
    return {
        "file": bank.name,
        "flash_addr": hex(bank.address),
        "sha256": s.sha(text_marker(bank)),
        "bytes": bank.length,
    }


def manifest(pr):
    return {
        "items": {hex(b.number): item(b) for b in reversed(pr.banks)},
        "loader_args": ["-device", "ignored", "-drive", "unexpected"],
    }


@pytest.fixture
def corpus(tmp_path, monkeypatch):
    pr = spec()
    folder = tmp_path / "source"
    folder.mkdir(mode=0o700)
    source = folder / p.MAIN_NAME
    source.write_bytes(b"plain text, no camera")
    monkeypatch.setattr(s, "MAIN_SIZE", source.stat().st_size)
    monkeypatch.setattr(s, "MAIN", s.sha(source.read_bytes()))
    monkeypatch.setattr(p, "executable", lambda kind, **kw: Path("/usr/bin/false"))
    for b in pr.banks:
        (folder / b.name).write_bytes(text_marker(b))
    d = manifest(pr)
    d["items"].update({hex(k): {"file": "../../excluded"} for k in p.UNSELECTED})
    (folder / p.MANIFEST).write_text(json.dumps(d))
    (folder / "zr-c200-item-0c.bin").symlink_to(tmp_path / "absent")
    return pr, folder, source


def inspection(corpus):
    return stage.inspect(*corpus, update=None)


@pytest.mark.parametrize("kind", ["bridge", "timed"])
def test_only_selected_staged_without_original_commands(tmp_path, corpus, kind):
    pr, folder, src = corpus
    report, main, chosen = inspection(corpus)
    assert main == src and report["can_stage"] and tuple(chosen) == pr.banks
    root = tmp_path / "copy"
    root.mkdir()
    fw = stage.prepare(pr, root, folder, main, chosen)
    assert {f.name for f in fw.iterdir()} == {p.MAIN_NAME, *[b.name for b in pr.banks]}
    assert all(f.stat().st_mode & 0o777 == 0o400 for f in fw.iterdir())
    dummy = SimpleNamespace(runs_root=root / "work")
    stage.bind(dummy, pr, root, chosen, kind)
    args, *_ = dummy._build_argv(root / "session")
    assert (
        host.value(args, "-kernel") == str(fw / p.MAIN_NAME)
        and args.count("-device") == 8
    )
    assert host.value(args, "-smp") == "4" and host.value(args, "-m") == "1024M"
    assert host.value(args, "-nic") == "none" and host.value(args, "-monitor") == "none"
    assert not (
        {"-drive", "-qtest", "-gdb", "-S", "-semihosting", "ignored"} & set(args)
    )
    assert all("0c.bin" not in v for v in args)
    props = host.properties(args)
    assert props[p.NACK] == "on" and props["zr-nonstop-unknown"] == "off"
    assert (p.TIMING in props) == (kind == "timed")
    assert {x for x in args if x.startswith("loader,file=")} == {
        f"loader,file={fw / b.name},addr={hex(b.address)},force-raw=on"
        for b in pr.banks
    }
    assert (folder / p.MANIFEST).is_file() and (
        folder / "zr-c200-item-0c.bin"
    ).is_symlink()
    (fw / pr.banks[-1].name).unlink()
    with pytest.raises((s.Stop, OSError)):
        dummy._build_argv(root / "session")


@pytest.mark.parametrize("idx", range(8))
@pytest.mark.parametrize(
    "missing", ["manifest_entry", "file", "changed", "link", "size"]
)
def test_fails_closed_before_assembly(corpus, idx, missing):
    pr, folder, _ = corpus
    bank = pr.banks[idx]
    path = folder / bank.name
    if missing == "manifest_entry":
        doc = manifest(pr)
        del doc["items"][hex(bank.number)]
        (folder / p.MANIFEST).write_text(json.dumps(doc))
    elif missing == "file":
        path.unlink()
    elif missing == "link":
        dest = path.rename(folder / "other")
        path.symlink_to(dest)
    elif missing == "changed":
        path.write_bytes(b"w" + path.read_bytes()[1:])
    else:
        path.write_bytes(b"?")
    report, _, _ = inspection(corpus)
    assert not report["can_stage"] and not report["process_created"]
    assert report["banks"][bank.label] != "matched"
    assert sum(v == "matched" for v in report["banks"].values()) == 7


@pytest.mark.parametrize(
    "field,bad",
    [
        ("bytes", True),
        ("bytes", 301.0),
        ("bytes", 0),
        ("flash_addr", "00"),
        ("flash_addr", 0),
        ("file", "../other"),
        ("file", "/var/tmp/a"),
        ("file", "bad,force-raw=off"),
        ("file", None),
        ("sha256", "1" * 63),
        ("sha256", "F" * 64),
        ("sha256", None),
        ("extra", 0),
    ],
)
def test_only_matching_declarations(field, bad):
    pr = spec()
    doc = manifest(pr)
    doc["items"]["0x9"][field] = bad
    with pytest.raises(s.Stop):
        stage.selection(json.dumps(doc), pr.banks)


@pytest.mark.parametrize(
    "raw",
    [
        '{"items":{},"items":{}}',
        '{"items":{"0x09":{}}}',
        '{"items":{"0x9":{},"0x9":{}}}',
        '{"items":{"0xE0":{}}}',
        '{"items":{},"command":[]}',
        "[]",
        '{"items":null}',
    ],
)
def test_no_duplicate_keys_aliases_or_external_command(raw):
    with pytest.raises(s.Stop):
        stage.selection(raw, spec().banks)


def test_record_changed_after_scan(tmp_path, corpus):
    pr, folder, _ = corpus
    result, main, chosen = inspection(corpus)
    assert result["can_stage"]
    (folder / pr.banks[1].name).write_bytes(b"test?" + text_marker(pr.banks[1])[5:])
    with pytest.raises(s.Stop):
        stage.prepare(pr, tmp_path, folder, main, chosen)


def test_mismatched_main_does_not_reach_staging(corpus, tmp_path):
    pr, folder, main = corpus
    raw = main.read_bytes()
    main.write_bytes(b"%" + raw[1:])
    r, _, chosen = inspection(corpus)
    assert not r["can_stage"] and r["main"] == "other_fingerprint"
    with pytest.raises(s.Stop):
        stage.prepare(pr, tmp_path, folder, main, chosen)
    assert not (tmp_path / "firmware").exists()


def test_no_change_to_nondefault_option(corpus):
    pr, folder, main = corpus
    bank = pr.banks[0]
    f = folder / bank.name
    data = bytearray(f.read_bytes())
    data[0x124] = 1
    f.write_bytes(data)
    doc = manifest(pr)
    doc["items"]["0x9"]["sha256"] = s.sha(data)
    (folder / p.MANIFEST).write_text(json.dumps(doc))
    report = stage.inspect(pr, folder, main, update=None)[0]
    assert not report["can_stage"] and report["banks"]["09"] == "not_default_lcd"
    assert f.read_bytes() == data


def test_framing_and_blank_rejection():
    b = spec().banks[1]
    text = text_marker(b)
    assert stage.layout(text, b) == "matched"
    assert stage.layout(text[:5] + bytes(4) + text[9:], b) == "bad_framing"
    assert stage.layout(text[:-1] + b"?", b) == "bad_framing"
    assert stage.layout(text[:-1], b) == "bad_size"
    assert stage.layout(bytes(5) + text[5:], b) == "blank"


@pytest.mark.parametrize(
    "args",
    [
        ["--lab", "--main", "file"],
        ["--compare", "--folder", "f"],
        ["--repeat-build"],
        ["--stage-only", "--lab"],
        ["--bridge", "--lab"],
        ["--lab", "--no-view"],
        ["--run", "--check"],
    ],
)
def test_only_local_cli_modes(args):
    with pytest.raises(SystemExit):
        run.arguments(args)


def test_no_implicit_record_execution(monkeypatch, tmp_path):
    monkeypatch.setattr(p, "read", spec)
    monkeypatch.setattr(p, "executable", lambda k, **kw: Path("/usr/bin/false"))
    monkeypatch.setattr(stage.inputs, "classify", lambda path: "missing")
    monkeypatch.setattr(s, "dependencies", lambda: pytest.fail("no launching"))
    report = {}
    assert (
        run.camera(
            run.arguments(
                ["--run", "--folder", str(tmp_path), "--main", str(tmp_path / "n")]
            ),
            report,
        )
        == 2
    )
    assert not report["process_created"] and not report["native_menu_confirmed"]


class Observations:
    """Symbols only. These never cross the LCD or QEMU boundary."""

    def __init__(self, attempt=4, problem=None):
        self.keys = []
        self.attempt = attempt
        self.problem = problem
        self.n = 0
        self.seq = 1
        self.name = "hud"
        self.reads = 0
        self.series = [
            ("left", "tab0"),
            ("down", "tab1"),
            ("down", "tab2"),
            ("down", "tab3"),
            ("down", "tab4"),
            ("right", "first"),
            ("up", "last"),
            ("right", "version"),
            ("left", "last"),
        ]

    def ready(self):
        return self.sample()

    def settle(self):
        return self.sample()

    def shooting(self, f):
        return self.problem != "unidentified" and f.rgb == b"hud"

    def sample(self):
        self.n += 1
        if self.name.startswith("tab"):
            focus = ("tabs", int(self.name[-1]), None)
        else:
            focus = {
                "hud": (None, None, None),
                "open": ("list", 0, 0),
                "first": ("list", 4, 0),
                "last": ("list", 4, 5),
                "version": (None, None, None),
            }[self.name]
        f = screen.Frame(
            "unit",
            123,
            self.seq,
            self.n,
            self.n,
            31 + self.n,
            *focus,
            self.name.encode(),
        )
        if (
            self.problem in ("late", "late_six")
            and self.name == "hud"
            and len(self.keys) == (1 if self.problem == "late" else 6)
        ):
            self.name = "open"
            self.seq += 1
        if self.problem == "ambiguous" and self.name == "hud":
            f = replace(f, row=5)
        if self.keys and self.name == "hud":
            if self.problem == "still":
                f = replace(f, ticks=1)
            if self.problem == "cross":
                f = replace(f, pid=234)
        if self.problem == "stale_highlight" and self.name == "open":
            f = replace(f, seq=1)
        if self.problem == "moved" and self.name == "version" and self.reads:
            f = replace(f, seq=f.seq + 1)
        return f

    def press(self, key):
        self.keys.append(key)
        if self.name == "hud":
            assert key == "menu"
            if len(self.keys) == self.attempt:
                self.name = "open"
                self.seq += 1
        else:
            expected, self.name = self.series.pop(0)
            assert expected == key
            self.seq += 1
        return self.sample()

    def labels(self, f):
        if self.name == "last":
            return {} if self.problem == "no_label" else {5: "firmware"}
        return {}

    def enabled(self, f):
        return self.problem != "disabled"

    def page(self, f):
        self.reads += 1
        return (self.problem != "wrong_version" or self.reads == 1), []


@pytest.mark.parametrize("attempt", range(1, 7))
def test_historical_navigation_order(attempt):
    r = {}
    io = Observations(attempt)
    navigation.Walk(io, r).version()
    assert io.keys == ["menu"] * attempt + list(p.TRACE[4:]) + ["left"]
    assert r["menu_attempts"] == attempt and r["native_menu_confirmed"]
    assert r["matches_recorded_keys"] == (attempt == 4)
    assert [v["button"] for v in r["key_trace"]] == io.keys
    assert all(
        set(v) == {"button", "tab", "row", "focus", "scan_frames", "composed_frames"}
        for v in r["key_trace"]
    )
    assert set(io.keys) == menu.KEYS and io.reads == 2 and not io.series
    assert not r["matches_prior_note"]
    first, second = r["version_observations"]
    for field in ("scan_frames", "composed_frames"):
        a, b = first[field]
        c, d = second[field]
        assert a < b == c < d
    for pair in (first, second):
        assert set(pair) == {"scan_frames", "composed_frames", "heading_and_c200"}
        assert pair["heading_and_c200"] is True


def test_late_response_prevents_closing_menu():
    io = Observations(problem="late")
    r = {}
    navigation.Walk(io, r).version()
    assert r["menu_attempts"] == 1 and r["native_menu_confirmed"]


def test_sixth_press_late_response():
    io = Observations(7, problem="late_six")
    r = {}
    navigation.Walk(io, r).version()
    assert r["menu_attempts"] == 6 and r["native_menu_confirmed"]
    assert io.keys.count("menu") == 6


@pytest.mark.parametrize(
    "fault",
    [
        "unidentified",
        "ambiguous",
        "still",
        "cross",
        "stale_highlight",
        "disabled",
        "wrong_version",
        "moved",
    ],
)
def test_uncertain_display_stops(fault):
    r = {}
    io = Observations(problem=fault)
    with pytest.raises(s.Stop):
        navigation.Walk(io, r).version()
    assert not r.get("native_menu_confirmed")
    if fault in {"unidentified", "ambiguous"}:
        assert not io.keys
    if fault in {"still", "cross"}:
        assert io.keys == ["menu"]
    if fault == "disabled":
        assert io.keys[-1] == "up"


def test_no_seventh_menu():
    io = Observations(7)
    with pytest.raises(s.Stop):
        navigation.Walk(io, {}).version()
    assert io.keys == ["menu"] * 6


@pytest.mark.parametrize(
    "values,ok",
    [
        (["1/60", "F1.6"], True),
        (["1/125", "ISO"], True),
        (["Ｆ－－", "ＩＳＯ"], True),
        (["MENU", "ISO"], False),
        (["1/80", "1/50"], False),
        (["F1.8", "REC"], False),
    ],
)
def test_shooting_requires_two_distinct_indicators(values, ok):
    words = [{"confidence": 0.8, "y": 761, "text": x} for x in values]
    assert navigation.exposure(words) is ok
    assert not navigation.exposure([dict(w, y=50) for w in words])
    assert not navigation.exposure([dict(w, confidence=0.1) for w in words])


@pytest.mark.parametrize("bad", [b"", bytes(1280 * 800 * 3)])
def test_no_blank_or_truncated_hud(bad):
    assert not navigation.visible(bad)


def test_bright_dark_edges_are_insufficient():
    rgb = b"\xff" * (1280 * 100 * 3) + bytes(1280 * 700 * 3)
    f = screen.Frame("example", 0, 0, 0, 0, 0, None, None, None, rgb)
    assert navigation.visible(rgb)
    reader = SimpleNamespace(is_recording=lambda _: False)
    assert not navigation.eligible(f, reader, lambda _: [])
    reader.is_recording = lambda _: True
    assert not navigation.eligible(
        f, reader, lambda _: pytest.fail("do not OCR when recording")
    )


def test_test_inputs_cannot_use_other_programs(tmp_path):
    for name in (
        *controls.PROGRAMS,
        *controls.DIALOG_PROGRAMS,
        *controls.ORDER_PROGRAMS,
        *controls.b.IMAGES,
    ):
        (tmp_path / (name + ".img")).write_text("unverified")
        with pytest.raises(s.Stop):
            controls.program(tmp_path, name)


def test_d25_table_matches_test_source():
    assert set(controls.CONFIG) == set(controls.PROGRAMS) - {"receiver", "legacy"}
    for name, digest in controls.SOURCES.items():
        assert s.digest(build.HERE / (name + ".S")) == digest
    assert s.sha(build.unified("peer-timing.diff")) == build.TIMING_PATCH
    assert s.sha(build.unified("tx-first.diff")) == build.ORDER_PATCH
    assert s.sha(build.unified("orientation-nack.diff")) == build.PATCH
    assert list(controls.cases()) == [v[:4] for v in verify.observations()]
    assert set(build.TESTED) == set(build.REBUILT) == set(verify.BOARDS)
    assert set(build.TESTED.values()).isdisjoint(build.REBUILT.values())
    assert p.TRACE == ("menu",) * 4 + ("left",) + ("down",) * 4 + (
        "right",
        "up",
        "right",
    )
    assert tuple(int(i, 16) for i in verify.IDS) == p.UI and 12 not in p.UI


@pytest.mark.parametrize(
    "field,wrong",
    [
        ("nacks", 9),
        ("unknown_lines", 1),
        ("status", "debug"),
        ("reads", 1),
        ("samples", 1),
        ("virtual_ns", 0),
        ("virtual_ns", True),
    ],
)
def test_sensor_evidence_detects_changes(field, wrong):
    case = ("timed", True, "ten", None, 10, 2, 3)
    good = verify.sensor({"virtual_ns": 10}, case)
    bad = dict(good)
    bad[field] = wrong
    with pytest.raises(s.Stop):
        verify.exact(bad, verify.sensor(bad, case))


@pytest.mark.parametrize(
    "field,wrong",
    [
        ("samples", 27),
        ("scan_frames", 550),
        ("display_on", True),
        ("power_wall_s", 0.2),
        ("battery_gap_s", 0.05),
        ("held_ns", [300_000_000] * 12),
        ("mcu_tx", 22),
        ("mcu_rx", 30),
    ],
)
def test_transport_is_not_a_camera_session(field, wrong):
    good = verify.buttons(
        {
            "virtual_ns": 18_000_000_000,
            "power_wall_s": 20.1,
            "battery_gap_s": 1,
            "held_ns": [350_000_000] * 12,
        },
        6,
    )
    bad = dict(good)
    bad[field] = wrong
    with pytest.raises(s.Stop):
        verify.exact(bad, verify.buttons(bad, 6))


@pytest.fixture
def prepared(tmp_path, monkeypatch):
    pr = spec()
    folder = tmp_path / "modern"
    folder.mkdir(mode=0o700)
    specs = []
    for b in pr.banks:
        marker = text_marker(b)
        name = compat.NAMES[b.number][0]
        kind = (
            "main"
            if b.number == 9
            else "generated"
            if b.number in (0x50, 0x62)
            else "factory"
        )
        length = b.content if kind != "generated" else 0
        blob = marker[:length] if b.number == 0x64 else marker
        specs.append(
            s.Resource(
                name,
                b.address,
                kind,
                len(blob),
                b"",
                length,
                s.sha(blob[length:]),
                blob if kind == "generated" else None,
            )
        )
        if kind == "factory":
            (folder / name).write_bytes(blob)
        if b.number == 9:
            main = folder / "main.bin"
            main.write_bytes(marker[:length])
            prep = SimpleNamespace(MAIN_DEFAULT9=0, END=marker[length:])
        elif b.number == 0x64:
            end = marker[length:]
            specs.append(
                s.Resource(
                    "resource-64.bin",
                    b.address + length,
                    "generated",
                    len(end),
                    b"",
                    0,
                    s.sha(end),
                    end,
                )
            )
    specs.append(
        s.Resource("resource-0c.bin", 0xFFFF, "factory", 7, b"", 7, s.sha(b""))
    )
    (folder / "resource-0c.bin").symlink_to(tmp_path / "excluded")
    monkeypatch.setattr(s, "MAIN_SIZE", main.stat().st_size)
    monkeypatch.setattr(s, "MAIN", s.sha(main.read_bytes()))
    monkeypatch.setattr(p, "executable", lambda n, **kw: Path("/usr/bin/false"))
    return pr, prep, tuple(reversed(specs)), folder, main


def test_compatibility_use_five_whole_inputs_no_0c(tmp_path, prepared):
    r, selected, h = compat.inspect(*prepared, "timed", update=None)
    pr, prep, specs, folder, main = prepared
    assert r["can_stage"] and r["historical_bank_identity_proven"] is False
    assert sum(v == "present" for v in r["banks"].values()) == 5
    assert selected == main
    fw = compat.stage_copy(pr, prep, specs, tmp_path, folder, main, h)
    assert len(list(fw.iterdir())) == 9
    assert all((fw / b.name).read_bytes() == text_marker(b) for b in pr.banks)
    assert (folder / "resource-0c.bin").is_symlink()
    assert (
        not (folder / "resource-09.bin").exists()
        and not (folder / "resource-64.bin").exists()
    )


@pytest.mark.parametrize("bank", [0x13, 0x43, 0x56, 0x5A, 0x64])
def test_every_camera_source_required(prepared, bank):
    folder = prepared[3]
    (folder / compat.NAMES[bank][0]).unlink()
    report, _, hashes = compat.inspect(*prepared, "bridge", update=None)
    assert not report["can_stage"] and not hashes
    assert report["banks"][f"{bank:02X}"] == "missing"


@pytest.mark.parametrize("key", [9, 0x50, 0x62, 0x64])
def test_compatibility_cannot_replace_bad_existing_output(prepared, key):
    (prepared[3] / compat.NAMES[key][-1]).write_bytes(b"corrupt")
    report = compat.inspect(*prepared, "timed", update=None)[0]
    assert not report["can_stage"] and report["banks"][f"{key:02X}"] == "wrong_size"


def test_known_suffix_is_not_authority_for_a_body(prepared):
    folder = prepared[3]
    path = folder / "resource-56.bin"
    path.write_bytes(path.read_bytes()[:5])
    report = compat.inspect(*prepared, "timed", update=None)[0]
    assert not report["can_stage"] and report["banks"]["56"] == "wrong_size"


@pytest.mark.parametrize("delta", [-1, 1])
def test_no_implicit_gap_correction(prepared, delta):
    pr, _, specs, _, _ = prepared
    bad = tuple(
        replace(x, address=x.address + delta) if x.name == "resource-64.bin" else x
        for x in specs
    )
    with pytest.raises(s.Stop):
        compat.groups(pr, bad)


def test_mutation_between_preflight_and_copy(tmp_path, prepared):
    r, _, h = compat.inspect(*prepared, "timed", update=None)
    assert r["can_stage"]
    path = prepared[3] / "resource-56.bin"
    path.write_bytes(b"x" + path.read_bytes()[1:])
    with pytest.raises(s.Stop):
        compat.stage_copy(*prepared[:3], tmp_path, *prepared[3:], h)


def test_default_section_must_match_selected_main(prepared):
    bank = prepared[0].banks[0]
    (prepared[3] / "resource-09.bin").write_bytes(b"z" + text_marker(bank)[1:])
    with pytest.raises(s.Stop):
        compat.inspect(*prepared, "timed", update=None)


@pytest.mark.parametrize(
    "args",
    [
        ["--local-build", "--compare"],
        ["--local-build", "--repeat-build", "--lab"],
        ["--lab", "--stock-orientation"],
        ["--prepared", "--lab"],
        ["--dialog", "--main", "main.bin"],
        ["--dialog", "--folder", "camera"],
        ["--dialog", "--prepared"],
        ["--dialog", "--run"],
        ["--dialog", "--bridge"],
        ["--dialog", "--lab"],
        ["--dialog", "--stock-orientation"],
        ["--dialog", "--local-build", "--repeat-build"],
        ["--dialog", "--tx-first"],
        ["--order-check", "--tx-first"],
        ["--order-check", "--folder", "inputs"],
        ["--order-check", "--main", "camera"],
        ["--order-check", "--local-build"],
        ["--order-check", "--stock-orientation"],
        ["--order-check", "--repeat-build"],
        ["--tx-first", "--lab"],
        ["--tx-first", "--bridge"],
        ["--tx-first", "--local-build"],
    ],
)
def test_no_mixing_local_inputs_and_controls(args):
    with pytest.raises(SystemExit):
        run.arguments(args)


def test_one_switch_baseline(tmp_path, corpus):
    pr, folder, main = corpus
    chosen = inspection(corpus)[2]
    stage.prepare(pr, tmp_path, folder, main, chosen)
    machine = SimpleNamespace(runs_root=tmp_path / "run")
    stage.bind(machine, pr, tmp_path, chosen, "timed", enable_nack=False)
    args = machine._build_argv(machine.runs_root)[0]
    props = host.properties(args)
    assert p.NACK not in props and props[p.TIMING] == "on"
    assert props["zr-nonstop-unknown"] == "off" and args.count("-device") == 8


def test_no_unchecked_local_binary(tmp_path, monkeypatch):
    pr = spec()
    target = tmp_path / "timed"
    target.write_text("text only")
    local = replace(pr, local=(tmp_path, {"timed": s.digest(target)}))
    assert local.binary("timed") == target
    target.write_text("changed")
    with pytest.raises(s.Stop):
        local.binary("timed")
    with pytest.raises(s.Stop):
        replace(local, replay=True).binary("timed")


def test_incomplete_local_receipt(tmp_path):
    with pytest.raises(s.Stop):
        qualify.read(tmp_path)


def test_qualified_source_rechecked(tmp_path, monkeypatch):
    # Inert text tokens can exercise the receipt reader without a runnable file.
    folder = tmp_path / "local"
    folder.mkdir(mode=0o700)
    for k in build.TESTED:
        (folder / k).write_text("only text " + k)
    pins = {k: s.digest(folder / k) for k in build.TESTED}
    for name, value in (
        ("identities", pins),
        ("sources", qualify.provenance()),
        ("observations", {"checked": True}),
    ):
        (folder / (name + ".json")).write_bytes(verify.encode(value))
    for f in folder.iterdir():
        f.chmod(0o400)

    def check(payload, local_pins):
        assert payload == {"checked": True} and local_pins == pins

    monkeypatch.setattr(verify, "lab", check)
    assert qualify.read(folder) == (folder, pins)
    altered = folder / "sources.json"
    altered.chmod(0o600)
    altered.write_text("{}")
    altered.chmod(0o400)
    with pytest.raises(s.Stop):
        qualify.read(folder)


def test_dialog_cases_and_local_receivers():
    assert list(controls.DIALOGS) == list(controls.DIALOG_PROGRAMS)
    assert len(set(controls.DIALOG_PROGRAMS.values())) == 7
    assert list(controls.DIALOGS) == [v[0] for v in verify.DIALOG_CASES[1:]]
    for name, requests, accepted in verify.DIALOG_CASES[1:]:
        first, second, mode, battery = controls.DIALOGS[name]
        assert first in (1, 4) and second in (0, 1, 4) and first != second
        assert int(bool(first)) + int(bool(second)) == requests
        assert ((mode, battery) == (9, 0)) is accepted
    assert controls.DIALOGS["both"][:2] == controls.DIALOGS["reverse"][:2][::-1]
    assert controls.DIALOGS["both"] == controls.DIALOGS["historic"]
    assert controls.DIALOGS["mode"][:2] == controls.DIALOGS["expect_mode_8"][:2]
    assert (
        controls.DIALOGS["battery"][:2] == controls.DIALOGS["expect_other_battery"][:2]
    )
    assert run.arguments(["--dialog", "--local-build"]).local_build
    assert run.arguments(["--dialog", "--repeat-build"]).repeat_build


def dialog_sample():
    row = {
        "power_wall_s": 20.4,
        "battery_gap_s": 1.012,
        "held_ns": [357_000_000] * 12,
        "virtual_ns": 22_000_000_000,
    }
    return {
        "schema": "zr-d25-dialog/1",
        "rebuild": False,
        "binary_sha256": dict(build.TESTED),
        "cases": [verify.answered(row, *case) for case in verify.DIALOG_CASES],
        "processes": 8,
        "elapsed_s": 49.0,
        "camera_files_opened": 0,
        "camera_application_started": False,
        "native_menu_confirmed": False,
        "recovered_historical_exchange": False,
    }


def test_dialog_totals_include_rejected_frame_without_confirmation():
    data = dialog_sample()
    verify.dialogue(data)
    assert [r["mcu_rx"] for r in data["cases"]] == [28, 29, 29, 30, 30, 30, 5, 5]
    assert [r["samples"] for r in data["cases"]] == [28, 29, 29, 30, 30, 30, 4, 4]
    assert [r["mcu_tx"] for r in data["cases"]] == [0, 1, 1, 2, 2, 2, 1, 1]
    assert all(r["sent"] == [] for r in data["cases"][-2:])


@pytest.mark.parametrize(
    "index,field,value",
    [
        (0, "mcu_rx", 30),
        (1, "mcu_tx", 0),
        (2, "dialog", "mode"),
        (3, "mcu_tx", 22),
        (3, "mcu_rx", 28),
        (4, "ack_totals", [30]),
        (5, "battery_gap_s", 0.1),
        (5, "held_ns", [340_000_000] * 12),
        (5, "scan_frames", 550),
        (5, "display_on", True),
        (6, "sent", ["menu"]),
        (6, "samples", 5),
        (7, "mcu_rx", 4),
        (7, "mcu_tx", 0),
        (None, "native_menu_confirmed", True),
        (None, "recovered_historical_exchange", True),
        (None, "camera_files_opened", 1),
        (None, "processes", 7),
        (None, "cases", []),
        (None, "camera_application_started", True),
    ],
)
def test_dialogue_rejects_wrong_traffic_or_native_claims(index, field, value):
    record = dialog_sample()
    block = record if index is None else record["cases"][index]
    block[field] = value
    with pytest.raises(s.Stop):
        verify.dialogue(record)


@pytest.mark.parametrize("suffix", ["plain", "with space", "it's another path"])
def test_order_build_maps_its_private_working_directory(tmp_path, monkeypatch, suffix):
    root = tmp_path / suffix
    root.mkdir()
    monkeypatch.setenv("CFLAGS", "-Os -DKEEP_THIS=1")
    for key in ("CXXFLAGS", "OBJCFLAGS", "OBJCXXFLAGS"):
        monkeypatch.delenv(key, raising=False)
    monkeypatch.setenv("SOURCE_DATE_EPOCH", "7")
    monkeypatch.setenv("PYTHONHASHSEED", "random")
    env = build.build_environment(root, order=True)
    label = f"-ffile-prefix-map={root.resolve()}=."
    assert shlex.split(env["CFLAGS"]) == ["-Os", "-DKEEP_THIS=1", label]
    for key in ("CXXFLAGS", "OBJCFLAGS", "OBJCXXFLAGS"):
        assert shlex.split(env[key]) == [label]
    assert env["SOURCE_DATE_EPOCH"] == "1797338828"
    assert env["PYTHONHASHSEED"] == "1"
    assert env["TMPDIR"] == str(root)
    assert os.environ["CFLAGS"] == "-Os -DKEEP_THIS=1"
    assert os.environ["SOURCE_DATE_EPOCH"] == "7"
    assert os.environ["PYTHONHASHSEED"] == "random"
    other = build.build_environment(root, order=False)
    assert other["CFLAGS"] == "-Os -DKEEP_THIS=1" and "CXXFLAGS" not in other
    assert other["SOURCE_DATE_EPOCH"] == "7"
    assert other["PYTHONHASHSEED"] == "random"


def test_board_comparison_does_not_confuse_order_and_standard_variants():
    reference = {"timed": build.TESTED["timed"]}
    assert build.build_report(reference, order=False)["same_as_tested"] is True
    assert (
        build.build_report({"timed": "other"}, order=False)["same_as_tested"] is False
    )
    assert build.build_report(reference, order=True) == {
        "builds": reference,
        "order_source_sha256": build.ORDER_BOARD,
    }


def test_order_trials_are_independent():
    assert controls.ORDER_CASES == tuple(v[:2] for v in verify.ORDER_CASES)
    assert set(controls.EARLY) == set(controls.ORDER_PROGRAMS)
    assert controls.EARLY["early"] == controls.DIALOGS["historic"]
    assert controls.EARLY["early_reverse"][:2] == controls.EARLY["early"][:2][::-1]
    assert qualify.provenance(order=True)["order"] == build.ORDER_PATCH
    assert "order" not in qualify.provenance()
    assert run.arguments(["--tx-first", "--prepared", "--check"]).tx_first
    assert run.arguments(["--order-check"]).order_check


def test_first_tx_option_only_on_qualified_subtype(tmp_path):
    base = spec()
    pr = replace(base, tx_first=True)
    with pytest.raises(s.Stop):
        pr.options("timed", True)
    local = replace(pr, local=(tmp_path, {"timed": "test-only"}))
    assert (
        local.options("timed", True)
        == base.options("timed", True) + "," + p.TX_FIRST + "=on"
    )
    assert (
        local.options("timed", False)
        == base.options("timed", False) + "," + p.TX_FIRST + "=on"
    )
    for invalid, kind in (
        (local, "bridge"),
        (replace(local, replay=True), "timed"),
        (replace(pr, local=(tmp_path, build.TESTED)), "timed"),
    ):
        with pytest.raises(s.Stop):
            invalid.options(kind, True)


def order_sample():
    cases = []
    for first, program, wait in verify.ORDER_CASES:
        row = {
            "power_wall_s": 20.1,
            "battery_gap_s": 1.0,
            "held_ns": [] if wait else [351_000_000] * 12,
            "virtual_ns": 22_100_000_000,
            "stalled_ns": 260_000_000,
        }
        cases.append(verify.order_row(row, first, program, wait))
    return {
        "schema": "zr-d25-order/1",
        "binary_sha256": {"timed": "test-only"},
        "cases": cases,
        "processes": 5,
        "elapsed_s": 130.0,
        "camera_files_opened": 0,
        "camera_application_started": False,
        "native_menu_confirmed": False,
        "recovered_historical_exchange": False,
    }


def test_order_replay_cross_cases():
    data = order_sample()
    verify.order_checks(data, local_pins={"timed": "test-only"})
    assert [r["mcu_rx"] for r in data["cases"]] == [30, 2, 2, 30, 30]
    assert [r["mcu_tx"] for r in data["cases"]] == [2, 0, 0, 2, 2]
    for index in (1, 2):
        assert not data["cases"][index]["sent"]
    with pytest.raises(s.Stop):
        verify.order_checks(data, local_pins=build.TESTED)
    with pytest.raises(s.Stop):
        verify.order_checks(data, local_pins={"timed": "other"})


@pytest.mark.parametrize(
    "index,field,value",
    [
        (0, "mcu_tx", 22),
        (0, "tx_first", False),
        (1, "mcu_rx", 4),
        (1, "waiting_state", 5),
        (1, "stalled_ns", 249_999_999),
        (1, "stalled_ns", 22_100_000_000),
        (1, "queued", 0),
        (2, "tx_first", False),
        (2, "held_ns", [360_000_000]),
        (2, "samples", 3),
        (2, "waiting_state", 2),
        (2, "mcu_tx", 1),
        (2, "queued", 1),
        (3, "dialog", "early"),
        (4, "scan_frames", 550),
        (None, "cases", []),
        (None, "recovered_historical_exchange", True),
        (None, "native_menu_confirmed", True),
        (None, "camera_files_opened", 1),
    ],
)
def test_no_false_positive_on_crossed_order(index, field, value):
    data = order_sample()
    (data if index is None else data["cases"][index])[field] = value
    with pytest.raises(s.Stop):
        verify.order_checks(data, local_pins={"timed": "test-only"})


@pytest.mark.parametrize(
    "pair, expected",
    [
        ((2, 1), "receive"),
        ((5, 2), "transmit"),
        ((2, 2), None),
        ((5, 1), None),
        ((True, 1), None),
    ],
)
def test_virtual_link_direction_requires_same_state_and_clock(
    monkeypatch, pair, expected
):
    state, queued = pair
    status = {
        "enabled": True,
        "rx_frames": 2,
        "tx_frames": 0,
        "state": state,
        "rx_queued": queued,
    }
    q = SimpleNamespace(cmd=lambda op: controls.b.READY)
    monkeypatch.setattr(controls.b, "get", lambda q, k: json.dumps(status))
    monkeypatch.setattr(navigation.time, "sleep", lambda t: None)
    elapsed = iter([1, 10_000, 250_000_000, 250_000_001])
    monkeypatch.setattr(controls.b, "elapsed", lambda q: next(elapsed))
    value = navigation.initial_wait(q)
    if expected:
        assert value == {"invitation": expected, "elapsed_ns": 250_000_000}
    else:
        assert value is None


@pytest.mark.parametrize(
    "change",
    [
        "rx_frames",
        "tx_frames",
        "enabled",
        "running",
        "clock",
        "state",
        "queued",
        "timeout",
    ],
)
def test_no_direction_inference_on_transient_or_frozen_link(monkeypatch, change):
    row = {"enabled": True, "rx_frames": 2, "tx_frames": 0, "state": 2, "rx_queued": 1}
    second = {
        **row,
        **{
            "rx_frames": {"rx_frames": 3},
            "tx_frames": {"tx_frames": 1},
            "enabled": {"enabled": False},
            "state": {"state": 5, "rx_queued": 2},
            "queued": {"rx_queued": 3},
        }.get(change, {}),
    }
    state = iter([row, second])
    tm = iter([10, 0 if change == "clock" else 270_000_010])
    monkeypatch.setattr(controls.b, "get", lambda q, k: json.dumps(next(state)))
    monkeypatch.setattr(controls.b, "elapsed", lambda q: next(tm))
    if change == "timeout":
        times = iter([5, 11])
        monkeypatch.setattr(navigation.time, "monotonic", lambda: next(times))
    q = SimpleNamespace(cmd=lambda op: {} if change == "running" else controls.b.READY)
    assert navigation.initial_wait(q) is None


@pytest.mark.parametrize(
    "elapsed,passed",
    [(1, False), (349_999_999, False), (350_000_000, True), (2_000_000_000, False)],
)
def test_key_release_if_host_budget_expired_with_insufficient_guest_time(
    monkeypatch, elapsed, passed
):
    calls = []
    machine = SimpleNamespace(
        qmp=object(), selector57=0, held_keys=set(), _key_sent=set()
    )

    def send(key, mode):
        calls.append((key, mode))
        machine._key_sent = {key} if mode == "down" else set()

    machine.handle_key = send
    monkeypatch.setattr(
        controls.b,
        "get",
        lambda q, k: json.dumps({"state": 5, "rx_frames": len(calls), "rx_queued": 0}),
    )

    def check(m, condition, limit):
        assert condition()

    monkeypatch.setattr(navigation, "until", check)
    times = iter([200, 205])
    monkeypatch.setattr(navigation.time, "monotonic", lambda: next(times))
    ticks = iter([0, elapsed, elapsed])
    monkeypatch.setattr(controls.b, "elapsed", lambda q: next(ticks))
    if passed:
        assert navigation.pulse(machine, "menu") == elapsed
    else:
        with pytest.raises(s.Stop):
            navigation.pulse(machine, "menu")
    assert calls == [("menu", "down"), ("menu", "up")] and not machine._key_sent
