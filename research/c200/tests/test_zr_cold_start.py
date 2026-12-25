"""Offline tests. All 'files' here are short, original test strings."""

import json
from contextlib import nullcontext
from types import SimpleNamespace as Box

import pytest

from dev.c200.d25 import profile, stage
from dev.c200.d25 import run as menu
from dev.c200.five import main_folder, run
from dev.c200.main_source import cold, public_ids
from dev.c200.native import inputs, probe
from dev.c200.native import source as s
from dev.c200.resources import board


@pytest.fixture
def local(tmp_path, monkeypatch):
    root = tmp_path.resolve()
    data = {
        "MAIN": b"short target",
        "UPDATE": b"separate update",
        "LEGACY_MAIN": b"older item",
    }
    for key, value in data.items():
        monkeypatch.setattr(s, key, s.sha(value))
        monkeypatch.setattr(s, key + "_SIZE", len(value))
    for obj, name, path in (
        (stage, "OLD", root / "old" / profile.MAIN_NAME),
        (stage, "UPDATE", root / "download" / "update"),
        (inputs, "DEFAULT", root / "firmware"),
    ):
        monkeypatch.setattr(obj, name, path)
    stage.UPDATE.parent.mkdir(mode=0o700)
    return root, stage.UPDATE.parent, data


@pytest.mark.parametrize("alias", ["main-c200.bin", profile.MAIN_NAME])
def test_exact_download_alias_and_explicit_precedence(local, alias):
    root, download, data = local
    candidate = download / alias
    candidate.write_bytes(data["MAIN"])
    wrong = download / "wrong"
    wrong.write_bytes(data["UPDATE"])
    assert stage.selected_main(root, None) == candidate
    assert stage.selected_main(root, wrong) == wrong
    assert inputs.classify(wrong) == "official_update"


def test_both_names_and_stale_first_match(local):
    root, download, data = local
    (download / profile.MAIN_NAME).write_bytes(data["LEGACY_MAIN"])
    newer = download / "main-c200.bin"
    newer.write_bytes(data["MAIN"])
    assert stage.selected_main(root, None) == newer
    newer.unlink()
    assert inputs.classify(stage.selected_main(root, None)) == "legacy_c111_main"


@pytest.mark.parametrize(
    "kind", ["symlink", "generic", "shared", "directory", "placeholder"]
)
def test_automatic_download_search_stays_local(local, kind, monkeypatch):
    root, download, data = local
    unrelated = download / "main.bin"
    unrelated.write_bytes(data["MAIN"])
    alias = download / "main-c200.bin"
    if kind == "shared":
        alias.write_bytes(data["MAIN"])
        download.chmod(0o777)
    elif kind == "symlink":
        alias.symlink_to(unrelated)
    elif kind == "directory":
        alias.mkdir()
    elif kind == "placeholder":
        alias.write_bytes(data["MAIN"])
        # Mark ordinary regular files as offline for this test.
        monkeypatch.setattr(stage.stat, "SF_DATALESS", 1, raising=False)
        original = type(alias).lstat

        def lstat(path):
            if path == alias:
                return Box(st_mode=original(path).st_mode, st_flags=1)
            return original(path)

        monkeypatch.setattr(type(alias), "lstat", lstat)
    assert list(stage.downloaded_mains()) == []
    assert stage.selected_main(root, None) is None


@pytest.mark.parametrize(
    "arg", ["--menu", "--load-only", "--version", "--survey-languages"]
)
def test_c111_cannot_reach_staging_or_fallback(local, monkeypatch, capsys, arg):
    root, download, data = local
    (download / "main-c200.bin").write_bytes(data["MAIN"])
    older = root / profile.MAIN_NAME
    older.write_bytes(data["LEGACY_MAIN"])
    monkeypatch.setattr(run.live, "camera", lambda *_: pytest.fail("unexpected VM"))
    assert run.main([arg, "--main", str(older), "--json"]) == 2
    log = capsys.readouterr().out
    report = json.loads(log)
    assert report["main"] == "legacy_c111_main"
    assert report["stage"] == "main_identity" and not report["process_created"]
    assert not report["can_stage"] and str(root) not in log
    run.describe(report)
    assert "C 1.11" in capsys.readouterr().out


def test_directory_distinguishes_all_three_identities_and_same_size(local):
    _, download, data = local
    for name, row in data.items():
        (download / name).write_bytes(row)
    (download / "other").write_bytes(b"?" * len(data["LEGACY_MAIN"]))
    candidate, stats = main_folder.locate(download)
    assert candidate == download / "MAIN"
    assert stats["legacy_c111_main"] == stats["official_update"] == 1
    assert stats["verified_main"] == stats["same_size_other"] == 1
    assert not stats["incomplete"]
    candidate.unlink()
    assert main_folder.locate(download)[0] is None
    assert inputs.classify(download / "other") == "other_size"


def test_historical_row_cannot_borrow_other_version_digest():
    records = {
        "ZR__0200.bin": {
            "camera": "Nikon ZR",
            "version": "C 2.00",
            "size": s.UPDATE_SIZE,
            "sha256": s.UPDATE,
            "main_payload_bytes": s.MAIN_SIZE,
        },
        "ZR__0111.bin": {
            "camera": "Nikon ZR",
            "version": "C 1.11",
            "main_payload_bytes": s.LEGACY_MAIN_SIZE,
            "main_payload_sha256": s.LEGACY_MAIN,
        },
    }

    def check():
        public_ids.manifest(json.dumps({"firmware": records}))

    check()
    records["ZR__0200.bin"]["main_payload_sha256"] = s.LEGACY_MAIN
    with pytest.raises(s.Stop):
        check()
    del records["ZR__0200.bin"]["main_payload_sha256"]
    records["ZR__0111.bin"]["main_payload_sha256"] = s.MAIN
    with pytest.raises(s.Stop):
        check()


def test_provenance_needs_pinned_whole_document_and_whole_tokens():
    with pytest.raises(s.Stop):
        public_ids.report(lambda *_: b"wrong")
    text = f"{s.MAIN_SIZE:,}\n{s.MAIN_SIZE}7\n0{s.MAIN}\n{s.MAIN.upper()}\n{s.MAIN}a\n{s.MAIN[:15]}"
    assert public_ids.hits(text) == {
        "c200_main": {"length_lines": [1], "sha256_lines": [4]}
    }


@pytest.fixture
def fixture(tmp_path, monkeypatch):
    events = []

    class Connection:
        status = probe.PAUSED

        def cmd(self, op):
            if op == "query-status":
                return self.status
            if op == "query-block":
                return []
            if op == "query-cpus-fast":
                return range(4)
            assert op == "cont"
            events.append("continue")
            self.status = board.READY

    kernel = tmp_path / "test"
    args = ["-nic", "none", "-S", "-kernel", str(kernel)]
    m = Box(
        state="running",
        proc=Box(poll=lambda: None),
        qmp=Connection(),
        cmdline=args,
        firmware_fault="",
        persist_settings=False,
        run_dir=tmp_path,
        composed_frames=0,
        stderr_log=None,
        start=lambda: events.append("start"),
    )
    entries = {"kernel_registered_bytes": s.MAIN_SIZE}

    def inspect(*_):
        events.append("inspect")
        return entries.copy()

    def again(*_):
        events.append("again")
        return entries.copy()

    monkeypatch.setattr(cold.registration, "inspect_paused", inspect)
    monkeypatch.setattr(cold.registration, "inventory", again)
    monkeypatch.setattr(board, "elapsed", lambda q: int(q.status == board.READY))
    banks = (Box(number=9),)
    start = cold.Start(None, tmp_path, kernel, banks, lambda: events.append("recheck"))
    return Box(
        machine=m, start=start, report={}, events=events, entries=entries, banks=banks
    )


def test_verified_prelaunch_before_single_continue(fixture):
    f = fixture
    f.start.release(f.machine, f.report)
    assert f.events == ["inspect", "recheck", "continue"]
    assert f.report["cold_start"]["running_confirmed"] is True
    assert not f.report["cold_start"]["same_process_at_end"]
    f.start.confirm(f.machine, f.report)
    assert f.report["cold_start"]["same_process_at_end"]
    with pytest.raises(s.Stop):
        f.start.confirm(f.machine, f.report)
    with pytest.raises(s.Stop):
        f.start.release(f.machine, f.report)
    assert f.events == ["inspect", "recheck", "continue", "again", "recheck"]
    assert f.report["final_inputs_rechecked"] is True
    assert str(f.machine.run_dir) not in json.dumps(f.report)


@pytest.mark.parametrize(
    "kind",
    [
        "guest_running",
        "process_exit",
        "drift",
        "qmp",
        "clock",
        "unexpected_image",
        "card",
        "network",
        "persist",
        "wrong_file",
        "unpaused",
        "held_twice",
        "time_passed",
        "registration",
        "fault",
    ],
)
def test_no_continue_if_parked_state_wrong(kind, fixture, monkeypatch):
    f = fixture
    m = f.machine

    def fail(*_):
        raise s.Stop("control")

    if kind == "drift":
        f.start.recheck = fail
    elif kind == "registration":
        monkeypatch.setattr(cold.registration, "inspect_paused", fail)
    elif kind == "qmp":
        f.start.recheck = lambda: setattr(m, "qmp", type(m.qmp)())
    elif kind == "guest_running":
        m.qmp.status = board.READY
    elif kind == "process_exit":
        m.proc.poll = lambda: 0
    elif kind == "clock":
        monkeypatch.setattr(board, "elapsed", lambda _: 1)
    elif kind == "fault":
        m.firmware_fault = "test"
    elif kind == "unexpected_image":
        (m.run_dir / "scanout.ppm").touch()
    elif kind == "time_passed":
        m.composed_frames = 1
    elif kind == "persist":
        m.persist_settings = True
    elif kind == "card":
        m.cmdline += ["-drive", "file=test"]
    elif kind == "network":
        m.cmdline[1] = "user"
    elif kind == "wrong_file":
        m.cmdline[-1] = "other"
    elif kind == "unpaused":
        m.cmdline.remove("-S")
    elif kind == "held_twice":
        m.cmdline.append("-S")
    with pytest.raises(s.Stop):
        f.start.release(m, f.report)
    assert "continue" not in f.events
    assert f.report["cold_start"]["resume_requested"] is False


@pytest.mark.parametrize(
    "kind", ["proc", "connection", "inventory", "report", "stopped", "clock"]
)
def test_session_replacement_cannot_complete(fixture, kind, monkeypatch):
    f = fixture
    f.start.release(f.machine, f.report)
    m = f.machine
    if kind == "proc":
        m.proc = Box(poll=lambda: None)
    elif kind == "connection":
        m.qmp = type(m.qmp)()
        m.qmp.status = board.READY
    elif kind == "inventory":
        f.entries.clear()
    elif kind == "report":
        f.report["registration"].clear()
    elif kind == "stopped":
        m.qmp.status = probe.PAUSED
    elif kind == "clock":
        monkeypatch.setattr(board, "elapsed", lambda _: 0)
    with pytest.raises(s.Stop):
        f.start.confirm(m, f.report)
    assert not f.report["cold_start"]["same_process_at_end"]


@pytest.mark.parametrize(
    "change", ["equal_size", "removed", "swapped", "report", "status", "quit"]
)
def test_final_input_identity_and_observations_are_one_use(fixture, change):
    f = fixture
    original = b"these bytes are a test"
    f.start.kernel.write_bytes(original)
    checked = []

    def recheck():
        checked.append(f.machine.qmp.cmd("query-status"))
        s.need(s.digest(f.start.kernel) == s.sha(original), "test data changed")
        if len(checked) == 2 and change == "quit":
            f.machine.proc = None

    f.start.recheck = recheck
    f.start.release(f.machine, f.report)
    f.report.update(
        native_menu_confirmed=True,
        responsive_menu_confirmed=True,
        version_c200_read_twice=True,
        matches_prior_note=True,
        version_observations=[{}, {}],
        language_probe={
            "status": "observed",
            "candidate_codes": ["sample"],
            "scan_cycle": True,
            "cycle_returned": True,
        },
    )
    assert not f.report["final_inputs_rechecked"]
    if change == "equal_size":
        f.start.kernel.write_bytes(b"X" * len(original))
    elif change in ("removed", "swapped"):
        f.start.kernel.unlink()
        if change == "swapped":
            other = f.machine.run_dir / "other"
            other.write_bytes(original)
            f.start.kernel.symlink_to(other)
    elif change == "status":
        f.report["cold_start"] = f.report["cold_start"].copy()
    submitted = f.report.copy() if change == "report" else f.report
    with pytest.raises((s.Stop, FileNotFoundError)):
        f.start.confirm(f.machine, submitted)
    assert not f.report["cold_start"]["same_process_at_end"]
    assert not f.report["final_inputs_rechecked"]
    assert not f.report["native_menu_confirmed"]
    assert not f.report["responsive_menu_confirmed"]
    assert set(f.report).isdisjoint(
        {"matches_prior_note", "version_c200_read_twice", "version_observations"}
    )
    assert f.report["language_probe"] == {
        "status": "inconclusive",
        "candidate_codes": [],
        "scan_cycle": True,
        "cycle_returned": False,
    }
    assert checked == (
        [probe.PAUSED]
        if change in ("report", "status")
        else [probe.PAUSED, board.READY]
    )
    with pytest.raises(s.Stop):
        f.start.confirm(f.machine, f.report)


@pytest.mark.parametrize("action", ["menu", "version", "language", "survey", "timeout"])
def test_real_observer_orders_steps_but_fixture_is_not_lcd_evidence(
    fixture, action, monkeypatch
):
    f = fixture
    m = f.machine
    report = f.report
    report.update(configuration="only09", menu_check=action in ("menu", "timeout"))
    if action in ("language", "survey"):
        report.update(language_probe={"ocr": "auto", "scan_cycle": action == "survey"})
    monkeypatch.setattr(menu, "check_ui", lambda *_: ())
    monkeypatch.setattr(menu, "check_optional_models", lambda *_: None)
    monkeypatch.setattr(menu.vision, "worker", lambda *a, **kw: nullcontext(None))
    monkeypatch.setattr(menu.screen, "display", lambda *_: nullcontext(None))
    monkeypatch.setattr(
        menu.host,
        "PeripheralNotices",
        lambda *_: Box(result=lambda: {"unknown_lines": 0}),
    )
    monkeypatch.setattr(menu.host, "registered_loaders", lambda *_: f.banks)
    monkeypatch.setattr(menu.host, "session_summary", lambda *_: {"status": "observed"})
    monkeypatch.setattr(menu.host, "stop", lambda *_: f.events.append("close"))
    monkeypatch.setattr(board, "get", lambda _, key: key != board.NONSTOP)
    monkeypatch.setattr(menu.navigation, "Live", lambda *_: Box())
    monkeypatch.setattr(menu.navigation, "counters", lambda *_: {})
    monkeypatch.setattr(menu.navigation, "initial_wait", lambda *_: None)

    class Actions:
        def row_trip(self):
            f.events.append("row")
            if action == "timeout":
                raise menu.navigation.LCDTimeout("empty")
            report.update(stage="setup_round_trip")

        def version_from_setup(self):
            f.events.append("version")
            report.update(native_menu_confirmed=True, version_c200_read_twice=True)

        def observe_languages(self):
            f.events.append("language")

        def survey_languages(self):
            f.events.append("survey")
            self.row_trip()
            self.version_from_setup()
            self.observe_languages()

    monkeypatch.setattr(menu.navigation, "Walk", lambda *_: Actions())

    def run_observation():
        menu.observe(
            m,
            m.run_dir,
            Box(tx_first=True, banks=f.banks),
            "timed",
            report,
            True,
            fragments=f.banks,
            start=f.start,
        )

    order = ["start", "inspect", "recheck", "continue"]
    if action == "timeout":
        with pytest.raises(menu.navigation.LCDTimeout):
            run_observation()
        assert not report.get("responsive_menu_confirmed")
        assert not report["cold_start"]["same_process_at_end"]
        assert f.events == [*order, "row", "close"]
    else:
        run_observation()
        if action == "survey":
            order.append("survey")
        order.append("row")
        if action != "menu":
            order.append("version")
        if action in ("language", "survey"):
            order.append("language")
        assert f.events == [*order, "again", "recheck", "close"]
        assert report["final_inputs_rechecked"] is True
        assert (
            report["responsive_menu_confirmed"]
            and report["cold_start"]["same_process_at_end"]
        )
        assert report.get("native_menu_confirmed", False) is (action != "menu")
    assert report["closed"]
