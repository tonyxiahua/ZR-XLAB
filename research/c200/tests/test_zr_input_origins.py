"""Symbolic status tokens, tiny text fixtures and colorless buffers. No guest."""

import json
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace

import pytest

from dev.c200.d25 import archive, compat, navigation, run, stage
from dev.c200.d25 import profile as p
from dev.c200.native import menu, screen
from dev.c200.native import source as s
from dev.c200.origins import audit, verify


@pytest.mark.parametrize(
    "keys",
    [
        ("--menu-check", "--run"),
        ("--menu-check", "--lab"),
        ("--menu-check", "--compare"),
        ("--default09", "--prepared"),
        ("--default09", "--order-check"),
        ("--default09", "--dialog"),
        ("--menu-check", "--check"),
    ],
)
def test_modes_separate(keys):
    with pytest.raises(SystemExit):
        run.arguments(keys)


def test_can_request_earlier_milestone():
    args = run.arguments(["--menu-check", "--tx-first", "--default09"])
    assert args.menu_check and not args.run and args.default09 and args.tx_first


class RowIO:
    """Symbolic highlights with distinct unrendered buffers for the continuity check."""

    def __init__(self, row=0, fault=None):
        self.row = row
        self.fault = fault
        self.presses = []
        self.samples = 0
        self.seq = 0
        self.focus = "tabs"
        self.tab = menu.SETUP

    def ready(self):
        return self.sample()

    def sample(self):
        self.samples += 1
        step = len(self.presses)
        pixels = bytearray(screen.lcd.RGB_SIZE)
        pixels[0] = 10 if self.focus == "tabs" else self.row
        f = screen.Frame(
            "session",
            7,
            self.seq,
            self.samples,
            self.samples,
            self.samples + 12,
            self.focus,
            self.tab,
            self.row if self.focus == "list" else None,
            bytes(pixels),
        )
        if step == 2 and self.fault:
            if self.fault == "pid":
                return replace(f, pid=42)
            if self.fault == "run":
                return replace(f, run="different")
            if self.fault == "missing":
                return replace(f, row=None)
            if self.fault == "stale_scan":
                return replace(f, ticks=0)
            if self.fault == "stale_compose":
                return replace(f, count=1)
            if self.fault == "static":
                return replace(f, seq=1)
            if self.fault == "wrong_tab":
                return replace(f, tab=menu.VIDEO)
            if self.fault == "drift" and self.samples == 5:
                return replace(f, seq=f.seq + 1)
            if self.fault == "jump":
                return replace(f, row=4)
            if self.fault == "no_change":
                return replace(f, rgb=bytes(len(pixels)))
        if step == 3:
            if self.fault == "wrong_row":
                return replace(f, row=5)
            if self.fault == "short":
                return replace(f, rgb=b"short")
            if self.fault == "wrong_label":
                pixels[(screen.W * (160 + 96 * self.row) + 333) * 3] = 1
            if self.fault == "status_bar":
                pixels[-1] = 1
            return replace(f, rgb=bytes(pixels))
        return f

    def press(self, key):
        self.presses.append(key)
        if self.focus == "tabs":
            assert key == "right"
            self.focus = "list"
        else:
            assert key in ("up", "down")
            self.row += 1 if key == "down" else -1
        self.seq += 1
        return self.sample()


@pytest.mark.parametrize("initial", range(7))
@pytest.mark.parametrize("fault", [None, "status_bar"])
def test_round_trip_is_not_version_confirmation(initial, fault):
    io = RowIO(initial, fault)
    receipt = {"responsive_menu_confirmed": False, "native_menu_confirmed": False}
    navigation.Walk(io, receipt).row_trip()
    assert io.presses == ["right"] + (["down", "up"] if initial < 6 else ["up", "down"])
    assert receipt["stage"] == "setup_round_trip"
    assert receipt["same_return_image"] is (not fault)
    assert receipt["menu_attempts"] == 0 and not receipt["native_menu_confirmed"]
    assert not receipt["responsive_menu_confirmed"]  # Device and logs still required.
    assert "version_c200_read_twice" not in receipt
    assert [r["row"] for r in receipt["menu_samples"]] == [
        initial,
        initial + (1 if initial < 6 else -1),
        initial,
    ]
    for r in receipt["menu_samples"]:
        assert (
            r["scans"][1] > r["scans"][0]
            and r["compositions"][1] > r["compositions"][0]
        )
    assert "session" not in json.dumps(receipt)


@pytest.mark.parametrize(
    "fault",
    [
        "pid",
        "run",
        "missing",
        "stale_scan",
        "stale_compose",
        "static",
        "wrong_tab",
        "drift",
        "jump",
        "no_change",
        "wrong_row",
        "short",
        "wrong_label",
    ],
)
def test_stale_or_changed_view_cannot_pass(fault):
    io = RowIO(fault=fault)
    report = {}
    with pytest.raises(s.Stop):
        navigation.Walk(io, report).row_trip()
    assert report["stage"] != "setup_round_trip"
    assert not report.get("native_menu_confirmed")
    if fault not in ("wrong_row", "short", "wrong_label"):
        assert len(io.presses) == 2


@pytest.fixture
def legacy(tmp_path, monkeypatch):
    # Short fixtures exercise file selection only, never valid input to a real loader.
    directory = tmp_path / "source"
    directory.mkdir(mode=0o700)
    banks = []
    specs = []
    rows = {}
    main = directory / "main.bin"
    for pos, n in enumerate(p.UI):
        payload = b"test data " + bytes([pos]) + bytes(287 if n == 9 else 1)
        data = payload + b"ENDM"
        bank = p.Bank(n, pos * 1024, len(data), len(payload))
        banks.append(bank)
        rows[hex(n)] = {
            "file": bank.name,
            "flash_addr": hex(bank.address),
            "bytes": bank.length,
            "sha256": s.sha(data),
        }
        kind = "main" if n == 9 else "generated" if n in (0x50, 0x62) else "factory"
        label = compat.NAMES[n][0]
        specs.append(
            s.Resource(
                label,
                bank.address,
                kind,
                bank.content if n == 0x64 else bank.length,
                b"",
                bank.content,
                s.sha(b"" if n == 0x64 else b"ENDM"),
            )
        )
        if n == 0x64:
            specs.append(
                s.Resource(
                    "resource-64.bin",
                    bank.address + bank.content,
                    "generated",
                    4,
                    b"",
                    0,
                    s.sha(b"ENDM"),
                )
            )
        if n == 9:
            main.write_bytes(b"source" + payload + b"x")
            monkeypatch.setattr(archive, "DEFAULT_DIGEST", s.sha(payload))
            monkeypatch.setattr(s, "MAIN", s.sha(main.read_bytes()))
            monkeypatch.setattr(s, "MAIN_SIZE", main.stat().st_size)
        else:
            (directory / bank.name).write_bytes(data)
    specs.append(s.Resource("resource-0c.bin", 9000, "factory", 1, b"", 1, s.sha(b"")))
    (directory / p.MANIFEST).write_text(
        json.dumps({"items": rows, "loader_args": ["ignore-me"]})
    )
    monkeypatch.setattr(p, "executable", lambda *a, **kw: Path("/usr/bin/false"))
    return (
        p.Profile("unit", tuple(banks)),
        SimpleNamespace(MAIN_DEFAULT9=6, END=b"ENDM"),
        specs,
        directory,
        main,
    )


def change_manifest(path, edit):
    f = path / p.MANIFEST
    doc = json.loads(f.read_text())
    edit(doc["items"])
    f.write_text(json.dumps(doc))


def inspect(legacy):
    return archive.inspect(*legacy, "timed", update=None)


@pytest.mark.parametrize("declared", [True, False])
@pytest.mark.parametrize("scope", ["content", "bank"])
def test_only_09_may_be_recreated(tmp_path, monkeypatch, legacy, declared, scope):
    pr, prep, specs, folder, main = legacy
    if not declared:
        change_manifest(folder, lambda d: d.pop("0x9"))
    if scope == "bank":
        monkeypatch.setattr(
            archive, "DEFAULT_DIGEST", s.sha(main.read_bytes()[6:-1] + b"ENDM")
        )
    old = {f.name: f.read_bytes() for f in folder.iterdir()}
    before, *_ = stage.inspect(pr, folder, main, update=None)
    assert not before["can_stage"]
    status, selected, files = inspect(legacy)
    assert status["can_stage"] and status["default09_digest_scope"] == scope
    assert tuple(files) == pr.banks and selected == main
    saved = archive.stage_copy(pr, prep, specs, tmp_path, folder, main, files)
    assert {f.name for f in saved.iterdir()} == {
        p.MAIN_NAME,
        *(b.name for b in pr.banks),
    }
    assert (saved / pr.banks[0].name).read_bytes() == main.read_bytes()[6:-1] + b"ENDM"
    assert {f.name: f.read_bytes() for f in folder.iterdir()} == old
    assert not status["native_menu_confirmed"] and not status["process_created"]


@pytest.mark.parametrize("index", range(1, 8))
def test_every_old_body_file_required(index, legacy):
    pr, _, _, folder, _ = legacy
    (folder / pr.banks[index].name).unlink()
    status, _, files = inspect(legacy)
    assert not status["can_stage"] and not files


@pytest.mark.parametrize("mode", ["hidden", "corrupt", "original", "symlink"])
def test_never_override_an_existing_09(legacy, mode, tmp_path):
    pr, _, _, folder, main = legacy
    default = folder / pr.banks[0].name
    if mode == "hidden":
        change_manifest(folder, lambda d: d.pop("0x9"))
    if mode == "symlink":
        default.symlink_to(tmp_path / "absent")
    else:
        data = main.read_bytes()[6:-1] + b"ENDM"
        default.write_bytes(data if mode == "original" else b"untouched")
    status, _, files = inspect(legacy)
    assert not status["can_stage"] and not files
    assert status["banks"]["09"] == "already_supplied"
    if mode != "symlink":
        assert default.read_bytes() == (data if mode == "original" else b"untouched")
    else:
        assert default.is_symlink()


@pytest.mark.parametrize(
    "fault", ["changed_record", "main", "new_file", "one_bank", "fingerprint"]
)
def test_archive_staging_rechecks_each_input(legacy, tmp_path, monkeypatch, fault):
    pr, prep, specs, folder, main = legacy
    report, _, chosen = inspect(legacy)
    assert report["can_stage"]
    if fault == "changed_record":
        change_manifest(folder, lambda d: d["0x13"].update(sha256="1" * 64))
    elif fault == "new_file":
        (folder / pr.banks[0].name).write_bytes(b"unchanged")
    elif fault == "main":
        main.write_bytes(b"?" * s.MAIN_SIZE)
    elif fault == "one_bank":
        (folder / pr.banks[3].name).write_bytes(b"?" * pr.banks[3].length)
    else:
        monkeypatch.setattr(archive, "DEFAULT_DIGEST", "f" * 64)
    with pytest.raises(s.Stop):
        archive.stage_copy(pr, prep, specs, tmp_path, folder, main, chosen)
    assert not (tmp_path / "firmware").exists()


@pytest.mark.parametrize(
    "fault", ["legacy_digest", "published_digest", "unknown_option"]
)
def test_archive_preflight_rejects_disagreement(legacy, monkeypatch, fault):
    _, prep, _, folder, _ = legacy
    if fault == "legacy_digest":
        change_manifest(folder, lambda d: d["0x9"].update(sha256="1" * 64))
    elif fault == "published_digest":
        monkeypatch.setattr(archive, "DEFAULT_DIGEST", "0" * 64)
    else:
        prep.END = b"fake"
    with pytest.raises(s.Stop):
        inspect(legacy)


def test_envelope_is_independent_of_file_content():
    b = p.Bank(80, 100, 12, 6)
    prefix = b"ABCDEF"
    data = prefix + bytes([255, 255]) + b"ENDM"
    assert audit.extension_matches(b, prefix, data)
    assert not audit.extension_matches(b, prefix, data[:-1])
    assert not audit.extension_matches(b, prefix, data.replace(b"E", b"F"))


@pytest.mark.parametrize(
    ("pairs", "same", "start"),
    [
        ([(2, 6), (4, 8), (5, 9)], 3, 0),
        ([(2, 6), (4, 8), (5, 5)], 1, 1),
        ([(2, 2), (4, 4), (5, 5)], 3, 3),
        ([(2, 7), (4, 8), (5, 5)], 0, 1),
    ],
)
def test_spacing_is_never_identity(pairs, same, start):
    assert audit.relative_layout(pairs) == {
        "sections": 3,
        "comparisons": 3,
        "same_spacing": same,
        "same_start": start,
        "same_content_inferred": False,
    }


@pytest.mark.parametrize("kind", ["old", "archive", "gui", "update"])
@pytest.mark.parametrize(
    "mistake",
    [
        "can_stage",
        "process_created",
        "native_menu_confirmed",
        "responsive_menu_confirmed",
    ],
)
def test_evidence_cannot_be_upgraded_to_a_pass(kind, mistake):
    r = verify.blocked(kind)
    assert not r[mistake]
    with pytest.raises(s.Stop):
        verify.d25.exact(dict(r, **{mistake: True}), r)


def test_source_only_record_is_pinned():
    with pytest.raises(s.Stop):
        verify.audit({"schema": "zr-source-audit/1", "native_menu_confirmed": True})


def relocated_case(folder, root, specs=()):
    def command(out, kernel, descriptors):
        args = [
            "unit-token",
            "-kernel",
            str(kernel),
            "-M",
            "nikon-zr-lab,test=on,statistics-raw=" + str(out / "bars.raw"),
        ]
        for name, _, _ in descriptors:
            args += ["-device", str(out / name)]
        return args

    record = {
        "command": command(
            root, root / "other local name.b", [(r.name, None, None) for r in specs]
        )
    }
    (folder / "launch.json").write_text(json.dumps(record))
    return SimpleNamespace(command=command)


@pytest.mark.parametrize(
    "case", ["same", "relocated", "missing", "symlink", "changed", "extra", "duplicate"]
)
def test_only_exact_local_main_from_canonical_record(tmp_path, legacy, case):
    _, _, _, folder, main = legacy
    root = folder if case == "same" else tmp_path
    record = relocated_case(folder, root)
    external = root / "other local name.b"
    external.write_bytes(main.read_bytes())
    local = folder / external.name
    if case == "symlink":
        local.symlink_to(external)
    elif case not in ("same", "missing"):
        data = main.read_bytes()
        local.write_bytes(data if case != "changed" else b"X" + data[1:])
    f = folder / "launch.json"
    if case == "extra":
        cmd = json.loads(f.read_bytes())["command"]
        f.write_text(json.dumps({"command": cmd + ["-extra", "untrusted"]}))
    if case == "duplicate":
        f.write_text('{"command":[],' + f.read_text()[1:])
    assert compat.relocated_main(record, (), folder) == (
        local if case in ("same", "relocated") else None
    )


def test_prepared_path_only_uses_same_folder_rename(legacy, tmp_path, monkeypatch):
    pr, _, specs, folder, main = legacy
    for i, r in enumerate(specs):
        if r.source == "generated":
            marker = b"X" * r.length
            specs[i] = replace(
                r, body_length=0, template=marker, suffix_digest=s.sha(marker)
            )
    record = relocated_case(folder, tmp_path, specs)
    renamed = folder / "other local name.b"
    main.rename(renamed)
    monkeypatch.setattr(stage, "selected_main", lambda folder, explicit: explicit)
    r, selected, _ = compat.inspect(
        pr, record, specs, folder, None, "timed", update=None
    )
    assert (
        r["main_from_record_basename"]
        and r["main"] == "verified_main"
        and selected == renamed
    )
    assert not r["can_stage"]
    assert str(renamed) not in json.dumps(r)
    # The user's explicit choice is authoritative, including when it is missing.
    r, selected, _ = compat.inspect(
        pr, record, specs, folder, main, "timed", update=None
    )
    assert "main_from_record_basename" not in r
    assert r["main"] == "missing" and selected == main


@pytest.mark.parametrize(
    "fault",
    [None, "block", "cpu", "loaders", "unknown", "mismatch", "wrong_label", "tx_first"],
)
def test_public_host_gate_and_cleanup(tmp_path, monkeypatch, fault):
    from contextlib import nullcontext

    events = []
    report = {
        "menu_check": True,
        "responsive_menu_confirmed": False,
        "native_menu_confirmed": False,
    }

    def cmd(name):
        if name == "query-block":
            return [None] if fault == "block" else []
        assert name == "query-cpus-fast"
        return list(range(3 if fault == "cpu" else 4))

    qmp = SimpleNamespace(cmd=cmd)
    machine = SimpleNamespace(
        qmp=qmp,
        start=lambda: events.append("start"),
        proc=SimpleNamespace(poll=lambda: None),
        stderr_log=None,
        state="running",
    )
    pr = SimpleNamespace(tx_first=True, banks=tuple(p.UI))

    def check_default_ui(no_view, ocr):
        assert no_view is True and ocr == "auto"

    monkeypatch.setattr(run, "check_ui", check_default_ui)
    monkeypatch.setattr(run.vision, "worker", lambda root: nullcontext(None))
    monkeypatch.setattr(
        run.host,
        "PeripheralNotices",
        lambda _: SimpleNamespace(
            result=lambda: {"unknown_lines": int(fault == "unknown")}
        ),
    )
    monkeypatch.setattr(
        run.board,
        "get",
        lambda q, k: {
            p.NACK: True,
            run.board.NONSTOP: False,
            p.TIMING: True,
            p.TX_FIRST: fault != "tx_first",
        }[k],
    )
    monkeypatch.setattr(
        run.host,
        "registered_loaders",
        lambda *a: p.UI[1:] if fault == "loaders" else p.UI,
    )
    monkeypatch.setattr(
        run.host,
        "session_summary",
        lambda *a: {"status": "mismatch" if fault == "mismatch" else "observed"},
    )
    monkeypatch.setattr(run.host, "stop", lambda m: events.append("stop"))
    monkeypatch.setattr(screen, "display", lambda *a: nullcontext())
    monkeypatch.setattr(navigation, "counters", lambda q: {})
    monkeypatch.setattr(navigation, "initial_wait", lambda q: None)
    monkeypatch.setattr(navigation, "Live", lambda *a: RowIO(fault=fault))
    if fault:
        with pytest.raises(s.Stop):
            run.observe(machine, tmp_path, pr, "timed", report, True)
    else:
        run.observe(machine, tmp_path, pr, "timed", report, True)
    assert events == ["start", "stop"] and report["closed"]
    assert report["responsive_menu_confirmed"] is (fault is None)
    assert not report["native_menu_confirmed"]


def test_public_sources_cannot_be_redirected(tmp_path):
    from dev.c200.origins import public

    with pytest.raises(s.Stop):
        public.fetch(tmp_path, ("unauthorized", "other", (), ()))
    assert not list(tmp_path.iterdir())
    start = (s.ROOT, s.GUI, public.h.WORK, public.build.LAB, s.CLEAN)
    with pytest.raises(TimeoutError), public.sources_only(tmp_path):
        assert public.build.LAB == public.h.WORK == tmp_path
        assert (
            s.CLEAN["GIT_NO_LAZY_FETCH"] == "1" and s.CLEAN["GIT_ALLOW_PROTOCOL"] == ""
        )
        raise TimeoutError
    assert start == (s.ROOT, s.GUI, public.h.WORK, public.build.LAB, s.CLEAN)
