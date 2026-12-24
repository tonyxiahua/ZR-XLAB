"""Only symbolic sizes, ASCII tokens and non-executed command lists. No real firmware."""

import json
from contextlib import nullcontext
from dataclasses import replace
from types import SimpleNamespace

import pytest

from dev.c200.d25 import archive, compat, profile, stage
from dev.c200.five import boundary, lab, layout, live, run, verify, watch
from dev.c200.native import source as s


@pytest.fixture
def mockset(tmp_path, monkeypatch):
    # Deliberately unlike the camera model. No application test uses these as a kernel.
    original = tmp_path / "original"
    original.mkdir(mode=0o700)
    work = tmp_path / "private"
    work.mkdir(mode=0o700)
    main = original / "short-token"
    payload = b"test" * 12 + bytes(260)
    main.write_bytes(b"demo" + payload + b"end")
    monkeypatch.setattr(s, "MAIN", s.sha(main.read_bytes()))
    monkeypatch.setattr(s, "MAIN_SIZE", main.stat().st_size)
    monkeypatch.setattr(archive, "DEFAULT_DIGEST", s.sha(payload))
    monkeypatch.setattr(stage, "UPDATE", tmp_path / "none")
    constants = {
        9: (b"", payload, b"ENDM"),
        0x13: (b"abcd", b"123", b"ENDM"),
        0x43: (b"abcdef", b"1234", b""),
        0x50: (b"", b"", b"50ENDM"),
        0x56: (b"abcdefg", b"12345", bytes(8) + b"ENDM"),
        0x5A: (b"", b"abcdef", b"\xff" * 4 + b"ENDM"),
        0x62: (b"", b"", b"62ENDM"),
        0x64: (b"abcdefgh", b"1234", b""),
    }
    specs = []
    banks = []
    for i, n in enumerate(profile.UI):
        start = 10000 + i * 1000
        head, body, tail = constants[n]
        data = head + body + tail
        kind = "main" if n == 9 else "factory" if n in layout.FIVE else "generated"
        spec = s.Resource(
            compat.NAMES[n][0],
            start,
            kind,
            len(data),
            head,
            len(head + body),
            s.sha(tail),
            data if kind == "generated" else None,
        )
        specs.append(spec)
        if kind == "factory":
            (original / spec.name).write_bytes(data)
        if n == 0x64:
            extra = b"\xff" * 4 + b"ENDM"
            specs.append(
                s.Resource(
                    compat.NAMES[n][1],
                    start + len(data),
                    "generated",
                    len(extra),
                    b"",
                    0,
                    s.sha(extra),
                    extra,
                )
            )
            data += extra
        declared = {
            9: len(payload),
            0x13: len(data) - 4,
            0x56: len(data) - 4,
            0x5A: len(data) - 8,
            0x64: len(data) - 8,
        }.get(n, len(data))
        banks.append(profile.Bank(n, start, len(data), declared))
    specs.append(s.Resource("resource-0c.bin", 99999, "factory", 1, b"", 1, s.sha(b"")))
    pr = profile.Profile("nikon-zr-lab", tuple(banks))
    m = layout.Map(pr, layout.split(pr, specs), 0, 0)
    prep = SimpleNamespace(MAIN_DEFAULT9=4, END=b"ENDM")
    sample = SimpleNamespace(
        root=work, main=main, prep=prep, specs=specs, m=m, original=original
    )
    board = tmp_path / "timed"
    board.write_bytes(b"never run this file")
    board.chmod(0o700)
    stub = SimpleNamespace(runs_root=work / "work")
    sample.stub = stub
    monkeypatch.setattr(
        live.qualify,
        "read",
        lambda *a, **k: (tmp_path, {"timed": s.sha(board.read_bytes())}),
    )
    monkeypatch.setattr(s, "dependencies", lambda: nullcontext((work, prep, specs)))
    monkeypatch.setattr(layout, "read", lambda incoming, *, prepare: m)
    monkeypatch.setattr(s, "load", lambda *a: None)
    monkeypatch.setattr(live.host, "machine", lambda *a: stub)
    monkeypatch.setattr(
        live.menu,
        "observe",
        lambda *a, **k: pytest.fail("must never start an application"),
    )
    return sample


@pytest.mark.parametrize("mask", range(32))
def test_public_plan_disjoint(mockset, mask):
    m = mockset.m
    rows = live.plan(m, mask)
    assert rows[0] == m.pr.banks[0]
    assert len(rows) == 3 + sum(
        n for i, n in enumerate((2, 1, 2, 1, 2)) if mask & (1 << i)
    )
    selected = {n for i, n in enumerate(layout.FIVE) if mask & (1 << i)}
    assert {x.number for x in rows} == selected | {9, 0x50, 0x62}
    for p in m.regions:
        if p.kind == "unknown":
            assert p.data is None
            assert all(
                p.address >= b.address + b.length or b.address >= p.address + p.length
                for b in rows
            )
    assert all(
        p.kind in {"head", "fixed", "tail"} and p.data and len(p.data) == p.length
        for p in rows[1:]
    )


@pytest.mark.parametrize("invalid", (-1, 32, 1.5, False, None, "3"))
def test_invalid_mask(mockset, invalid):
    with pytest.raises(s.Stop):
        live.plan(mockset.m, invalid)


@pytest.mark.parametrize("n", (None, *layout.FIVE))
def test_reference_only_replaces_the_requested_group(mockset, n):
    m = mockset.m
    rows = live.plan(m, 31, prepared=True, simulate=n)
    assert tuple(b for b in rows if isinstance(b, profile.Bank)) == tuple(
        b for b in m.pr.banks if b.number != n
    )
    if n:
        assert any(b.number == n for b in rows)
        assert all(
            isinstance(b, layout.Piece) and b.kind != "unknown"
            for b in rows
            if b.number == n
        )
    else:
        assert rows == m.pr.banks


@pytest.mark.parametrize(
    "config",
    (
        {"mask": 0, "prepared": True},
        {"mask": 31, "simulate": 0x43},
        {"mask": 0, "only09": True, "prepared": True},
        {"mask": 31, "only09": True},
        {"mask": 31, "prepared": True, "simulate": 0x0C},
    ),
)
def test_invalid_model_mix(mockset, config):
    with pytest.raises(s.Stop):
        live.plan(mockset.m, **config)


@pytest.mark.parametrize(
    "args",
    [
        ["--main", "x", "--public"],
        ["--main", "x", "--blank"],
        ["--verify", "--prepared", "x"],
        ["--authors", "--level", "off"],
        ["--lab", "--omit", "13"],
        ["--frontend", "--no-view"],
        ["--boundary", "--main", "x"],
        ["--menu", "--version"],
        ["--check", "--stage-only"],
        ["--only09", "--level", "both"],
        ["--only09", "--prepared", "x"],
        ["--only09", "--omit", "43"],
        ["--omit", "56", "--prepared", "x"],
        ["--omit", "5a", "--omit", "5A"],
        ["--omit", "09"],
        ["--simulate", "43"],
        ["--prepared", "x", "--simulate", "0c"],
        ["--lab", "--only09"],
    ],
)
def test_input_modes_are_separate(args):
    with pytest.raises(SystemExit):
        run.arguments(args)


def test_default_action_is_readonly(mockset):
    a = run.arguments(["--main", str(mockset.main)])
    state = {}
    assert (
        run.execute(a, state) == 0
        and state["can_stage"]
        and not state["process_created"]
    )
    assert not list(mockset.root.iterdir())


@pytest.mark.parametrize(
    "choice", ["public", "only09", "prepared", "13", "43", "56", "5A", "64"]
)
def test_staging_and_builder_without_starting_a_guest(mockset, choice):
    case = mockset
    args = ["--stage-only", "--main", str(case.main), "--plain"]
    if choice == "only09":
        args += ["--only09"]
    elif choice != "public":
        args += ["--prepared", str(case.original)]
        if choice != "prepared":
            args += ["--simulate", choice]
    before = {p.name: p.read_bytes() for p in case.original.iterdir()}
    state = {}
    assert run.execute(run.arguments(args), state) == 0
    assert state["stage"] == "command_validated" and not state["process_created"]
    assert not state["native_menu_confirmed"] and not state["responsive_menu_confirmed"]
    fw = case.root / "firmware"
    argv = case.stub._build_argv(case.root / "work")[0]
    assert json.loads((fw / "launch.json").read_bytes())["command"] == argv
    assert live.host.value(argv, "-kernel") == str(fw / profile.MAIN_NAME)
    assert (
        "-drive" not in argv
        and "-plugin" not in argv
        and live.host.value(argv, "-nic") == "none"
    )
    loaders = [item for item in argv if item.startswith("loader,")]
    assert len(loaders) == state["loaders_planned"] and all(
        "unknown" not in item for item in loaders
    )
    if choice in run.ITEMS:
        full = next(b for b in case.m.pr.banks if b.label == choice)
        assert not any(full.name in item for item in loaders)
        assert state["partial_groups"] == [choice]
    elif choice == "public":
        assert len(loaders) == 11 and state["default09_digest_scope"] == "content"
    elif choice == "only09":
        assert len(loaders) == 1
    else:
        assert len(loaders) == 8
    assert before == {p.name: p.read_bytes() for p in case.original.iterdir()}


@pytest.mark.parametrize("target", ("main", "09", "head", "tail", "fixed"))
def test_second_read_rejects_changed_temp_input(mockset, target):
    a = run.arguments(["--stage-only", "--main", str(mockset.main), "--plain"])
    assert run.execute(a, {}) == 0
    fw = mockset.root / "firmware"
    name = (
        profile.MAIN_NAME
        if target == "main"
        else mockset.m.pr.banks[0].name
        if target == "09"
        else next(r.name for r in mockset.m.regions if r.kind == target)
    )
    path = fw / name
    path.chmod(0o600)
    raw = path.read_bytes()
    path.write_bytes(b"!" + raw[1:])
    with pytest.raises(s.Stop):
        mockset.stub._build_argv(mockset.root / "work")


@pytest.mark.parametrize("bad", ["missing", "symlink", "wrong", "updater"])
def test_invalid_main_preempts_trial(mockset, monkeypatch, bad):
    path = mockset.original / "bad"
    if bad == "symlink":
        path.symlink_to(mockset.main)
    elif bad == "wrong":
        path.write_bytes(bytes(s.MAIN_SIZE))
    elif bad == "updater":
        path.write_bytes(b"sample package")
        monkeypatch.setattr(s, "UPDATE", s.sha(path.read_bytes()))
        monkeypatch.setattr(s, "UPDATE_SIZE", path.stat().st_size)
    status = {}
    assert run.execute(run.arguments(["--menu", "--main", str(path)]), status) == 2
    assert (
        status["main"]
        == {
            "missing": "missing",
            "symlink": "unreadable",
            "updater": "official_update",
            "wrong": "other_fingerprint",
        }[bad]
    )
    assert not status["can_stage"] and not status["process_created"]
    assert not list(mockset.root.iterdir())


@pytest.mark.parametrize("directory", [False, True])
def test_main_changed_while_checking_runtime(mockset, monkeypatch, directory):
    state = {}
    read = live.qualify.read

    def swap_input(*args, **kwargs):
        assert state["stage"] == "checking_runtime"
        assert state["main"] == "verified_main" and not state["can_stage"]
        result = read(*args, **kwargs)
        mockset.main.write_bytes(bytes(s.MAIN_SIZE))
        return result

    monkeypatch.setattr(live.qualify, "read", swap_input)
    option = (
        ["--main-dir", str(mockset.original)]
        if directory
        else ["--main", str(mockset.main)]
    )
    assert run.execute(run.arguments(["--menu", *option]), state) == 2
    assert state["stage"] == "preflight" and state["main"] == "other_fingerprint"
    assert not state["can_stage"] and not state["process_created"]
    assert not list(mockset.root.iterdir())


def test_prepared_never_falls_back_on_missing_camera_input(mockset):
    path = mockset.original / compat.NAMES[0x43][0]
    path.unlink()
    state = {}
    args = run.arguments(
        [
            "--menu",
            "--prepared",
            str(mockset.original),
            "--simulate",
            "43",
            "--main",
            str(mockset.main),
        ]
    )
    assert run.execute(args, state) == 2 and state["banks"]["43"] == "missing"
    assert not list(mockset.root.iterdir())


def test_no_unknown_or_probe_loader(mockset):
    for kind in ("unknown", "probe", "main"):
        item = layout.Piece(0x13, kind, 0, 1, b"Z")
        with pytest.raises(s.Stop):
            live.parts(mockset.root, [item])
        assert not (mockset.root / item.name).exists()


def test_split_detects_suffix_change(mockset):
    changed = [
        replace(r, suffix_digest=s.sha(b"bad")) if r.name == "resource-56.bin" else r
        for r in mockset.specs
    ]
    with pytest.raises(s.Stop):
        layout.split(mockset.m.pr, changed)


@pytest.mark.parametrize(
    "data",
    [
        b"1 0\n5 15 4 0\n",
        b"1 0\n0 0 0 4\n",
        b"1 0\n2 8 4 0\n",
    ],
)
def test_counts_unique_bytes_and_keeps_stores_independent(tmp_path, data):
    (tmp_path / "touches.txt").write_bytes(data)
    p = layout.Piece(0x43, "head", 123, 4)
    result = watch.record(tmp_path, [p])
    assert list(result) == ["43_head"] and result[p.label]["unique"] <= 4
    assert result[p.label]["stores"] == (4 if b"0 0 0 4" in data else 0)


@pytest.mark.parametrize(
    "data",
    [
        b"",
        b"1 1\n0 0 0 0\n",
        b"2 0\n0 0 0 0\n",
        b"1 0\n5 2 2 0\n",
        b"1 0\n0 0 2 0\n",
        b"1 0\n1 80 3 0\n",
        b"1 0\n2 2 0 0\n",
        b"1 0\n1 5 5 0\n",
        b"1 0\n1 4 2 -1\n",
        b"1 0\n1 1 1 18446744073709551616\n",
        b"1 0\n1 1 1 1 1\n",
        b"1 0\n1 1 1 0\n0 0 0 0\n",
    ],
)
def test_incomplete_data_must_not_become_zero(tmp_path, data):
    (tmp_path / "touches.txt").write_bytes(data)
    p = layout.Piece(0x43, "head", 123, 4)
    with pytest.raises(s.Stop):
        watch.record(tmp_path, [p])
    state = {"counter": True, "process_created": True}
    live.trace(tmp_path, SimpleNamespace(regions=[p]), state)
    assert state["counter_status"] == "incomplete" and "cpu_access" not in state


def test_changed_plugin_or_symlink_declined(tmp_path):
    path = tmp_path / "touches.so"
    path.write_bytes(b"symbolic only")
    with pytest.raises(s.Stop):
        watch.arguments((path, s.sha(b"wrong")))
    real = path.rename(tmp_path / "other")
    path.symlink_to(real)
    with pytest.raises(s.Stop):
        watch.arguments((path, s.sha(real.read_bytes())))


def test_all_cases_and_independent_coverage():
    rows = list(lab.scenarios())
    assert len(rows) == len(set(rows)) == 152
    assert len(set(boundary.cases())) == 26
    patterns = verify.patterns()
    assert (
        len(patterns) == 10
        and sum(p["unique"] for p in patterns[0].values()) == 5374232
    )
    assert sum(p["unique"] for p in patterns[-1].values()) == 40
    assert sum(p["bytes"] for p in patterns[-1].values()) == 115
    for i, stop in enumerate(verify.SKIP, 1):
        assert patterns[i][stop]["unique"] == 1
        names = list(verify.SIZES)
        assert all(
            patterns[i][name]["loads"] == 0 for name in names[names.index(stop) + 1 :]
        )


@pytest.mark.parametrize("name", sorted(verify.PREFLIGHT))
def test_blocked_run_cannot_be_upgraded_by_mutating_json(name):
    receipt = verify.expected_stop(name)
    assert not receipt["can_stage"] and not receipt["process_created"]
    for key in (
        "native_menu_confirmed",
        "responsive_menu_confirmed",
        "process_created",
        "can_stage",
        "guest",
    ):
        with pytest.raises(s.Stop):
            verify.d.exact({**receipt, key: True}, verify.expected_stop(name))


def test_receipt_and_cli_reject_errors(tmp_path, monkeypatch, capsys):
    with pytest.raises(s.Stop):
        verify.all_files(tmp_path)
    with pytest.raises(s.Stop):
        verify.authors({"firmware": True})

    def broken(a, report):
        report.update(native_menu_confirmed=True, responsive_menu_confirmed=True)
        raise OSError("sensitive location")

    monkeypatch.setattr(run, "execute", broken)
    assert run.main(["--json"]) == 1
    obj = json.loads(capsys.readouterr().out)
    assert not obj["native_menu_confirmed"] and not obj["responsive_menu_confirmed"]
    assert "sensitive" not in obj["error"]


@pytest.mark.parametrize(
    "option",
    ["--only09", "--omit 43", "--simulate 5A --prepared .", "--plain", "--menu"],
)
def test_series_rejects_mixed_modes(option):
    with pytest.raises(SystemExit):
        run.arguments(["--compare-five", *option.split()])


@pytest.mark.parametrize("prepared", [False, True])
@pytest.mark.parametrize(
    "failure",
    [
        None,
        "counter",
        "changed",
        "missing",
        "blank",
        "baseline",
        "final",
        "rows",
        "early",
        "unknown",
    ],
)
def test_series_requires_successful_baselines_and_unchanged_inputs(
    monkeypatch, prepared, failure
):
    from dev.c200.d25.navigation import LCDTimeout

    a = run.arguments(
        ["--compare-five"] + (["--prepared", "unit-test"] if prepared else [])
    )
    calls = []

    def visit(variant, result, *, same_inputs):
        i = len(calls)
        calls.append((variant.simulate, variant.omit))
        if failure == "missing":
            result.update(process_created=False)
            return 2
        same_inputs("different" if i == 2 and failure == "changed" else "symbolic set")
        result.update(
            main="verified_main",
            process_created=True,
            closed=True,
            counter_status="incomplete"
            if i == 4 and failure == "counter"
            else "completed",
            device_observation={"status": "observed"},
            board_options_checked=True,
            peripheral_log={"unknown_lines": int(i == 2 and failure == "unknown")},
            cpu_access={name + "_unknown": {"unique": i} for name in run.ITEMS},
        )
        if (
            (failure == "baseline" and not i)
            or (failure == "final" and i == 6)
            or (failure == "blank" and i == 2)
        ):
            raise LCDTimeout("unit-test")
        if failure == "early" and i == 2:
            raise s.Stop("early")
        result.update(
            stage="setup_round_trip",
            responsive_menu_confirmed=True,
            menu_samples=[
                {"row": v}
                for v in ((1, 2, 1) if failure == "rows" and i == 6 else (0, 1, 0))
            ],
        )
        return 0

    monkeypatch.setattr(live, "camera", visit)
    report = {}
    if failure is None or failure == "blank":
        assert run.execute(a, report) == 0 and len(calls) == 7
        assert report["complete"] and report["responsive_menu_confirmed"]
        assert not report["native_menu_confirmed"]
        assert report["groups"]["43"] == {
            "observed_unique_bytes": [0, 2, 6],
            "outcome": "lcd_timeout" if failure else "round_trip",
        }
        assert calls[0] == calls[-1] == (None, [])
        assert calls[1:-1] == [(v, []) if prepared else (None, [v]) for v in run.ITEMS]
    else:
        if failure == "missing":
            assert run.execute(a, report) == 2 and len(calls) == 1
        else:
            with pytest.raises(s.Stop):
                run.execute(a, report)
        assert not report["complete"] and "groups" not in report
        assert (
            not report["native_menu_confirmed"]
            and not report["responsive_menu_confirmed"]
        )


@pytest.mark.parametrize(
    "fault", [None, "closed", "not_running", "state", "fault", "qmp"]
)
def test_lcd_expiry_requires_healthy_qmp(fault):
    from dev.c200.d25 import navigation as n

    machine = SimpleNamespace(
        proc=None
        if fault == "closed"
        else SimpleNamespace(poll=lambda: 1 if fault == "not_running" else None),
        state="off" if fault == "state" else "running",
        firmware_fault=fault == "fault",
        qmp=SimpleNamespace(cmd=lambda _: {} if fault == "qmp" else n.board.READY),
    )
    with pytest.raises(s.Stop) as exc:
        n.until(machine, lambda: False, 0, lcd=True)
    assert isinstance(exc.value, n.LCDTimeout) is (fault is None)


@pytest.mark.parametrize(
    "key",
    [
        "zr-ui-english-model",
        "zr-no-standby-model",
        "zr-boot-video",
        "zr-lens-af",
        "zr-extended-shutter-model",
        "zr-lens-attached",
        "zr-pdaf-model",
        "zr-nor-lv-section-model",
    ],
)
def test_cannot_silently_enable_a_device_override(key, monkeypatch):
    q = object()
    pr = SimpleNamespace(machine="nikon-zr-lab,bootstrap-fixtures=on")
    monkeypatch.setattr(live.menu.board, "get", lambda q, name: key == name)
    with pytest.raises(s.Stop):
        live.menu.check_optional_models(q, pr)


@pytest.fixture
def gui_projection(mockset, monkeypatch):
    # Symbolic board properties. No program, no files representing a camera.
    options = [f"fixture{i}=off" for i in range(176)]
    options[61], options[62] = options[28], options[30]
    expected = "nikon-zr-lab," + ",".join(options[i] for i in compat.GUI_OPTIONS)
    monkeypatch.setattr(compat, "GUI_LIST", s.sha(",".join(options).encode()))
    monkeypatch.setattr(profile, "MACHINE_SHA", s.sha(expected.encode()))
    specs = []
    rows = []
    for i, bank in enumerate(mockset.m.pr.banks):
        parts = [
            replace(r, address=r.address + i * 600_000)
            for n in compat.NAMES[bank.number]
            for r in mockset.specs
            if r.name == n
        ]
        part = parts[0]
        if bank.number in (0x50, 0x62):
            template = b"AENDMBENDM"
            part = replace(
                part,
                template=template,
                length=len(template),
                suffix_digest=s.sha(template),
            )
            content = 5
        elif bank.number == 0x56:
            part = replace(part, length=part.body_length + 503812)
            content = part.length - 4
        else:
            content = part.body_length
        specs.extend([part, *parts[1:]])
        rows.append(
            [
                profile.UI[i],
                part.address,
                part.length + sum(r.length for r in parts[1:]),
                content,
            ]
        )
    specs.append(mockset.specs[-1])
    monkeypatch.setattr(
        compat, "BANK_LIST", s.sha(json.dumps(rows, separators=(",", ":")).encode())
    )
    return SimpleNamespace(options=options, expected=expected, specs=specs, rows=rows)


def test_gui_projection_exact(gui_projection, monkeypatch):
    fixture = gui_projection
    monkeypatch.setattr(
        profile, "read", lambda: pytest.fail("cannot read the old archive")
    )
    assert len(compat.GUI_OPTIONS) == len(set(compat.GUI_OPTIONS)) == 45
    assert 61 not in compat.GUI_OPTIONS and 62 not in compat.GUI_OPTIONS
    assert compat.project_machine(fixture.options) == fixture.expected
    target = profile.Profile(
        fixture.expected, tuple(profile.Bank(*row) for row in fixture.rows)
    )
    monkeypatch.setattr(
        profile, "BRIDGE_SHA", s.sha(target.options("bridge", True).encode())
    )
    monkeypatch.setattr(
        profile, "TIMED_SHA", s.sha(target.options("timed", True).encode())
    )
    assert (
        compat.gui_profile(
            SimpleNamespace(MACHINE=fixture.options), list(reversed(fixture.specs))
        )
        == target
    )


@pytest.mark.parametrize(
    "issue",
    [
        "duplicate",
        "changed",
        "reorder",
        "unselected",
        "empty",
        "comma",
        "select",
        "subset",
        "bridge",
        "timed",
    ],
)
def test_gui_projection_failures(gui_projection, monkeypatch, issue):
    sample = gui_projection
    options = sample.options.copy()
    target = profile.Profile(
        sample.expected, tuple(profile.Bank(*row) for row in sample.rows)
    )
    monkeypatch.setattr(
        profile, "BRIDGE_SHA", s.sha(target.options("bridge", True).encode())
    )
    monkeypatch.setattr(
        profile, "TIMED_SHA", s.sha(target.options("timed", True).encode())
    )
    if issue == "duplicate":
        options[61] = options[3] + "x"
    if issue == "changed":
        options[41] = "changed=on"
    if issue == "reorder":
        options[1], options[2] = options[2], options[1]
    if issue == "unselected":
        options[150] = "other=on"
    if issue == "empty":
        options.clear()
    if issue == "comma":
        options[25] += ",other=on"
    if issue == "select":
        monkeypatch.setattr(compat, "GUI_OPTIONS", (*compat.GUI_OPTIONS[:-1], 59))
    if issue == "subset":
        monkeypatch.setattr(compat, "GUI_OPTIONS", compat.GUI_OPTIONS[:-1])
    if issue == "bridge":
        monkeypatch.setattr(profile, "BRIDGE_SHA", "bad")
    if issue == "timed":
        monkeypatch.setattr(profile, "TIMED_SHA", "bad")
    with pytest.raises(s.Stop):
        compat.gui_profile(SimpleNamespace(MACHINE=options), sample.specs)


@pytest.mark.parametrize(
    "issue",
    [
        "missing",
        "extra",
        "length",
        "offset",
        "split",
        "marker",
        "tail",
        "padding",
        "wrong_role",
    ],
)
def test_gui_projection_banks(gui_projection, issue):
    sample = gui_projection
    specs = {r.name: r for r in sample.specs}

    def change(name, **kw):
        specs[name] = replace(specs[name], **kw)

    if issue == "missing":
        del specs["resource-0c.bin"]
    if issue == "extra":
        specs["other"] = specs["resource-09.bin"]
    if issue == "length":
        change("resource-5a.bin", length=12)
    if issue == "offset":
        change("resource-43.bin", address=0)
    if issue == "split":
        change("resource-64.bin", address=0)
    if issue == "marker":
        flat = b"AENDMB____"
        change("resource-62.bin", template=flat, suffix_digest=s.sha(flat))
    if issue == "tail":
        change("resource-50.bin", suffix_digest=s.sha(b"A"))
    if issue == "padding":
        change("resource-56.bin", body_length=64)
    if issue == "wrong_role":
        change("resource-09.bin", source="factory")
    with pytest.raises(s.Stop):
        compat.gui_profile(
            SimpleNamespace(MACHINE=sample.options), list(specs.values())
        )


def test_new_build_requests_only_gui(monkeypatch):
    from dev.c200.five import rebuild

    class Halt(Exception):
        pass

    history = []

    def fetch(root, target):
        history.append(target)
        assert not list(root.iterdir())
        (root / "zr-gui.git").mkdir()

    monkeypatch.setattr(rebuild.public, "fetch", fetch)

    def halt():
        assert not s.ROOT.exists()
        assert s.GUI.name == "zr-gui.git"
        assert s.GUI.is_dir()
        raise Halt()

    before = (s.ROOT, s.GUI, rebuild.qualify.ORDER, rebuild.build.LAB)
    monkeypatch.setattr(rebuild, "captured_compile", halt)
    monkeypatch.setattr(
        rebuild,
        "sys",
        SimpleNamespace(
            platform="darwin",
            version_info=(3, 12),
            stderr=rebuild.sys.stderr,
            flags=SimpleNamespace(isolated=True),
            dont_write_bytecode=True,
        ),
    )
    with pytest.raises(Halt):
        rebuild.run()
    assert before == (s.ROOT, s.GUI, rebuild.qualify.ORDER, rebuild.build.LAB)
    assert history == [rebuild.public.GUI_BUILD]


@pytest.mark.parametrize(
    "mode", ["verify", "authors", "public", "lab", "boundary", "frontend", "blank"]
)
def test_no_folder_for_firmware_free_runs(mode):
    with pytest.raises(SystemExit):
        run.arguments(["--" + mode, "--main-dir", "unwanted"])


def test_do_not_guess_between_two_explicit_main_inputs():
    with pytest.raises(SystemExit):
        run.arguments(["--main-dir", ".", "--main", "other"])


@pytest.mark.parametrize("choice", ["public", "only09", "prepared"])
def test_main_folder_renamed_file_passes_existing_staging_only(mockset, choice):
    from dev.c200.five import main_folder

    folder = mockset.original
    subtree = folder / "供对照"
    subtree.mkdir()
    moved = mockset.main.rename(subtree / "renamed")
    (subtree / "z_another").write_bytes(moved.read_bytes())
    (folder / "launch.json").write_text("not a command file")
    (folder / profile.MAIN_NAME).write_bytes(bytes(s.MAIN_SIZE))
    chosen, stat = main_folder.locate(folder)
    assert chosen == moved.resolve()
    assert stat["verified_main"] == 2 and stat["same_size_other"] == 1
    options = ["--stage-only", "--plain", "--main-dir", str(folder)]
    if choice == "only09":
        options += ["--only09"]
    if choice == "prepared":
        options += ["--prepared", str(folder)]
    args = run.arguments(options)
    state = {}
    assert run.execute(args, state) == 0 and args.main is None
    assert state["stage"] == "command_validated" and state["main"] == "verified_main"
    assert state["configuration"] == choice and not state["process_created"]
    assert state["directory_check"] == stat and not stat["incomplete"]
    report = json.dumps(state, ensure_ascii=False)
    assert "renamed" not in report and str(folder) not in report


@pytest.mark.parametrize(
    "mode", ["menu", "compare-five", "version", "stage-only", "check"]
)
def test_unusable_folder_never_falls_back(mockset, tmp_path, monkeypatch, mode):
    import os

    target = tmp_path / "only-package"
    target.mkdir()
    candidate = target / profile.MAIN_NAME
    candidate.write_bytes(b"symbolic package")
    monkeypatch.setattr(s, "UPDATE", s.sha(candidate.read_bytes()))
    monkeypatch.setattr(s, "UPDATE_SIZE", candidate.stat().st_size)
    (target / "small").write_bytes(b"short")
    (target / "same-size").write_bytes(bytes(s.MAIN_SIZE))
    (target / "external").symlink_to(mockset.main)
    (target / "sub").symlink_to(mockset.original, target_is_directory=True)
    (target / "launch.json").write_text(
        json.dumps({"command": ["-kernel", str(mockset.main)]})
    )
    os.mkfifo(target / "fifo")
    for label in ("node_modules", ".hidden", "test.App", "demo.photoslibrary"):
        sub = target / label
        sub.mkdir()
        (sub / "fake").write_bytes(mockset.main.read_bytes())
    monkeypatch.setattr(
        live, "camera", lambda *a, **k: pytest.fail("unexpected fallback")
    )
    state = {}
    assert (
        run.execute(run.arguments(["--" + mode, "--main-dir", str(target)]), state) == 2
    )
    scan = state["directory_check"]
    assert (
        scan["verified_main"],
        scan["official_update"],
        scan["same_size_other"],
    ) == (0, 1, 1)
    assert not scan["incomplete"] and state["process_created"] is False
    assert not state["can_stage"] and not state["native_menu_confirmed"]


@pytest.mark.parametrize("item", ["directory_link", "missing", "file"])
def test_bad_scan_root_does_not_leak_paths(item, tmp_path, mockset, capsys):
    target = tmp_path / "private test name"
    if item == "directory_link":
        target.symlink_to(mockset.original, target_is_directory=True)
    if item == "file":
        target.write_text("invalid")
    assert run.main(["--menu", "--main-dir", str(target), "--json"]) == 1
    report = capsys.readouterr().out
    assert not json.loads(report)["native_menu_confirmed"]
    assert "private test name" not in report and str(tmp_path) not in report


@pytest.mark.parametrize(
    "issue", ["offline_dir", "offline_file", "read_error", "replaced"]
)
def test_local_only_lookup_cannot_turn_an_error_into_a_negative(
    mockset, monkeypatch, issue
):
    from dev.c200.five import main_folder as folder

    path = mockset.main
    target = path.name
    if issue == "offline_dir":
        subdir = path.parent / "archive"
        subdir.mkdir()
        path.rename(subdir / path.name)
        target = subdir.name
    original = folder.os.stat
    read = folder.digest

    def info(name, *a, **k):
        result = original(name, *a, **k)
        if (
            name == target
            and k.get("dir_fd") is not None
            and issue.startswith("offline")
        ):
            return SimpleNamespace(
                st_mode=result.st_mode,
                st_size=result.st_size,
                st_dev=result.st_dev,
                st_flags=folder.DATALESS,
            )
        return result

    def check(fd, name, entry):
        if issue.startswith("offline"):
            pytest.fail("opened cloud placeholder")
        if issue == "read_error":
            raise OSError("private")
        path.rename(path.parent / "previous")
        path.write_bytes(bytes(s.MAIN_SIZE))
        return read(fd, name, entry)

    monkeypatch.setattr(folder.os, "stat", info)
    monkeypatch.setattr(folder, "digest", check)
    state = {}
    assert (
        run.execute(run.arguments(["--menu", "--main-dir", str(path.parent)]), state)
        == 1
    )
    scan = state["directory_check"]
    assert scan["incomplete"] and scan["verified_main"] == 0
    assert (
        scan["errors"] + scan["unavailable_folders"] + scan["unavailable_candidates"]
        == 1
    )
    assert "private" not in json.dumps(state)


def test_changed_file_after_initial_identification_is_rechecked(mockset, monkeypatch):
    from dev.c200.five import main_folder as folder

    read = folder.digest

    def change(fd, name, entry):
        value = read(fd, name, entry)
        mockset.main.write_bytes(bytes(s.MAIN_SIZE))
        return value

    monkeypatch.setattr(folder, "digest", change)
    with pytest.raises(s.Stop):
        folder.locate(mockset.original)


@pytest.mark.parametrize("mode", ["only09", "public", "prepared"])
def test_paused_metadata_check_sends_no_resume(mode, mockset, monkeypatch, capsys):
    from dev.c200.main_source import registration

    cmd = ["--load-only", "--main", str(mockset.main)]
    if mode == "only09":
        cmd.append("--only09")
    if mode == "prepared":
        cmd += ["--prepared", str(mockset.original)]
    calls = []

    def process(work, mod, args, sock, ppm):
        assert work == mockset.root / "prelaunch"
        assert args.count("-S") == args.count("-kernel") == 1
        assert "-drive" not in args and "-plugin" not in args
        assert (
            live.host.value(args, "-nic") == live.host.value(args, "-serial") == "none"
        )
        assert live.host.value(args, "-kernel") == str(
            mockset.root / "firmware" / profile.MAIN_NAME
        )
        calls.append("paused")
        return nullcontext(
            SimpleNamespace(cmd=lambda *a: pytest.fail("unexpected QMP request"))
        )

    def inventory(q, mapping, folder, kernel, banks, ppm):
        assert mapping == mockset.m
        assert kernel.read_bytes() == mockset.main.read_bytes()
        assert banks[0].number == 9
        assert len(banks) == {"only09": 1, "prepared": 8, "public": 11}[mode]
        calls.append("inventory")
        return {"kernel_registered_bytes": s.MAIN_SIZE, "other_files": len(banks)}

    monkeypatch.setattr(registration.board, "process", process)
    monkeypatch.setattr(registration, "inspect_paused", inventory)
    monkeypatch.setattr(
        live.host, "machine", lambda *a: pytest.fail("menu not allowed")
    )
    assert run.main(cmd + ["--json"]) == 0
    out = capsys.readouterr().out
    assert str(mockset.main) not in out
    r = json.loads(out)
    assert r["registration"]["virtual_ns"] == r["registration"]["lcd_frames"] == 0
    assert calls == ["paused", "inventory"] and r["stage"] == "paused_verified"
    assert r["process_created"] and r["load_only"] and not r["counter"]
    assert (
        not r["menu_check"]
        and not r["native_menu_confirmed"]
        and not r["responsive_menu_confirmed"]
    )


def test_paused_metadata_unavailable_is_not_success(mockset, monkeypatch):
    def wrong(*args):
        raise s.Stop("missing metadata")

    monkeypatch.setattr(live.registration, "paused", wrong)
    status = {}
    args = run.arguments(["--load-only", "--main", str(mockset.main)])
    with pytest.raises(s.Stop, match="missing metadata"):
        run.execute(args, status)
    assert "registration" not in status and status["stage"] != "paused_verified"


def test_bad_image_cannot_reach_paused_process(mockset, monkeypatch):
    monkeypatch.setattr(
        live.registration, "paused", lambda *args: pytest.fail("must stop")
    )
    mockset.main.write_bytes(bytes(s.MAIN_SIZE))
    status = {}
    args = run.arguments(["--load-only", "--main", str(mockset.main)])
    assert run.execute(args, status) == 2
    assert status["main"] == "other_fingerprint" and not status["process_created"]
