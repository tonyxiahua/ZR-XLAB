"""No camera data or emulator required. All input tokens are local test text."""

import json
from copy import deepcopy

import pytest

from dev.c200.five import live, run
from dev.c200.main_source import menu_reports as reports
from dev.c200.main_source import paired, span, verify_input
from dev.c200.native import source as s


@pytest.mark.parametrize(
    "mode",
    [
        "--check",
        "--menu",
        "--stage-only",
        "--load-only",
        "--version",
        "--survey-languages",
        "--compare-five",
    ],
)
def test_explicit_wrong_main_before_runtime(tmp_path, monkeypatch, capsys, mode):
    path = tmp_path / "eg2210_0200i0.b"
    path.write_bytes(b"wrong material")
    monkeypatch.setattr(s, "MAIN_SIZE", path.stat().st_size)
    monkeypatch.setattr(
        live, "camera", lambda *a, **kw: pytest.fail("no runtime lookup")
    )
    assert run.main([mode, "--main", str(path), "--json"]) == 2
    out = capsys.readouterr().out
    assert str(tmp_path) not in out
    record = json.loads(out)
    assert record["stage"] == "main_identity" and record["main"] == "other_fingerprint"
    assert "board_sha256" not in record and "binary_verified" not in record
    assert not record["can_stage"] and not record["process_created"]
    assert (
        not record["native_menu_confirmed"] and not record["responsive_menu_confirmed"]
    )
    if mode == "--survey-languages":
        assert record["language_probe"]["status"] == "not_started"


@pytest.mark.parametrize(
    "kind,expected",
    [
        ("missing", "缺少独立"),
        ("not_regular", "无法核对"),
        ("wrong_size", "长度与已登记"),
        ("same_size", "长度相符"),
        ("updater", "机身更新件"),
    ],
)
def test_human_report_explains_input_without_build(
    kind, expected, tmp_path, monkeypatch, capsys
):
    file = tmp_path / "private-filename"
    if kind == "not_regular":
        file.symlink_to(tmp_path / "absent")
    elif kind != "missing":
        file.write_bytes(b"only text")
        if kind == "same_size":
            monkeypatch.setattr(s, "MAIN_SIZE", file.stat().st_size)
        if kind == "updater":
            monkeypatch.setattr(s, "UPDATE_SIZE", file.stat().st_size)
            monkeypatch.setattr(s, "UPDATE", s.sha(file.read_bytes()))
    monkeypatch.setattr(
        live.qualify, "read", lambda *a, **k: pytest.fail("no build lookup")
    )
    assert run.main(["--check", "--main", str(file)]) == 2
    output = capsys.readouterr().out
    assert "private-filename" not in output and expected in output
    assert "尚未检查模拟器" in output and "未进入原生菜单" in output


@pytest.mark.parametrize("directory", [False, True])
def test_known_identity_cannot_hide_a_missing_runtime(
    tmp_path, monkeypatch, capsys, directory
):
    token = tmp_path / "symbolic"
    token.write_bytes(b"a short host-only token")
    monkeypatch.setattr(s, "MAIN_SIZE", token.stat().st_size)
    monkeypatch.setattr(s, "MAIN", s.sha(token.read_bytes()))

    def unavailable(*args, **kwargs):
        raise FileNotFoundError("private-path")

    monkeypatch.setattr(live.qualify, "read", unavailable)
    choice = ["--main-dir", str(tmp_path)] if directory else ["--main", str(token)]
    assert run.main(["--check", *choice, "--json"]) == 1
    text = capsys.readouterr().out
    assert "private-path" not in text and str(tmp_path) not in text
    value = json.loads(text)
    assert value["main"] == "verified_main" and value["stage"] == "checking_runtime"
    assert not value["process_created"] and not value["can_stage"]
    assert run.main(["--check", *choice]) == 1
    assert "本机模拟器检查未完成" in capsys.readouterr().out


def batch(index):
    suffix = "" if index else ".png"
    columns = "screens" if index else "menu_screens"
    rows = []
    for name in ("stock", "prores", "precapture", "combined"):
        rows.append(
            {
                "case": name,
                "status": reports.STATUS[index],
                "main_sha256": reports.Z8_MAIN
                if name == "stock"
                else s.sha(f"{index}{name}".encode()),
                "package_sha256": s.sha(
                    b"stock update"
                    if name == "stock"
                    else f"package-{index}-{name}".encode()
                ),
                columns: {k + suffix: s.sha(k.encode()) for k in reports.PHASES},
            }
        )
    return {
        "tools_commit": "same",
        "board_commit": str(index),
        "board_binary_sha256": str(index),
        "cases": rows,
    }


def test_do_not_count_copied_reports_as_fresh_menu_experiments():
    group = batch(1)
    extra = deepcopy(group)
    extra["cases"].reverse()
    summary = reports.compare(([batch(0)], [group, extra]))
    assert summary["summary_copies"] == [1, 2]
    assert summary["distinct_main_identities"] == 7
    assert summary["distinct_package_identities"] == 7
    assert summary["distinct_package_main_pairs"] == 7
    assert summary["only_stock_pair_shared"]
    assert summary["only_stock_main_shared"]
    assert summary["case_rows_after_deduplication"] == 8
    assert summary["three_distinct_images_per_case"]
    assert all(x == 1 for x in summary["distinct_image_identities_per_phase"].values())
    extra["cases"][0]["screens"]["menu-down"] = s.sha(b"different")
    with pytest.raises(s.Stop):
        reports.compare(([batch(0)], [group, extra]))


@pytest.mark.parametrize(
    "problem",
    [
        "status",
        "duplicate",
        "short_id",
        "stock_changed",
        "missing",
        "same_digest",
        "duplicate_package",
    ],
)
def test_record_integrity(problem):
    doc = batch(1)
    rows = doc["cases"]
    if problem == "missing":
        rows.pop()
    elif problem == "duplicate":
        rows[2]["case"] = "stock"
    elif problem == "status":
        rows[-1]["status"] = "not run"
    elif problem == "stock_changed":
        rows[0]["main_sha256"] = s.sha(b"other input")
    elif problem == "same_digest":
        rows[0]["package_sha256"] = rows[1]["main_sha256"]
    elif problem == "duplicate_package":
        rows[0]["package_sha256"] = rows[1]["package_sha256"]
    else:
        rows[0]["screens"]["menu-ready"] = "unknown"
    with pytest.raises(s.Stop):
        reports.observations(doc, 1)


def test_summary_ids_and_bytes_are_checked_before_decoding(tmp_path):
    with pytest.raises(s.Stop):
        reports.read_summary("../untrusted", "not-a-hash", None)
    rev = "a" * 40
    file = tmp_path / (rev + ".json")
    file.write_bytes(b'{"x":1}')
    pin = s.sha(file.read_bytes())
    assert reports.read_summary(rev, pin, tmp_path) == {"x": 1}
    file.write_bytes(b'{"x":2}')
    with pytest.raises(s.Stop):
        reports.read_summary(rev, pin, tmp_path)
    with pytest.raises(s.Stop):
        reports.read_index(file)
    file.write_bytes(b'{"x":1,"x":2}')
    with pytest.raises(s.Stop):
        reports.read_summary(rev, s.sha(file.read_bytes()), tmp_path)


@pytest.mark.parametrize("key", ["board_binary_sha256", "board_commit", "tools_commit"])
def test_copies_with_different_board_or_tools_are_not_merged(key):
    first, other = batch(1), batch(1)
    other[key] = "other"
    with pytest.raises(s.Stop):
        reports.compare(([batch(0)], [first, other]))


def test_same_main_and_screens_do_not_prove_same_update():
    a, b = batch(0), batch(1)
    b["cases"][0]["package_sha256"] = s.sha(b"another update")
    stats = reports.compare(([a], [b]))
    assert stats["only_stock_main_shared"] and not stats["only_stock_pair_shared"]
    assert stats["distinct_package_main_pairs"] == 8


@pytest.mark.parametrize(
    "offset", [True, -1, 0, 65536, s.MAIN_SIZE, s.MAIN_SIZE + 1, 128 * 1024**2]
)
def test_slot_outside_allowed_test_window_never_compiles(tmp_path, offset):
    with pytest.raises(s.Stop):
        span.header(tmp_path, slot_offset=offset)
    assert not list(tmp_path.iterdir())


def test_slot_fixture_is_independent_of_camera_inputs():
    base = paired.pattern("unchanged")
    assert base == paired.pattern("program_last")
    assert len(base) == 131072 and int.from_bytes(base[:8], "little") == 16384
    assert int.from_bytes(base[-8:], "little") == 1
    head, tail = paired.pattern("slot_first"), paired.pattern("slot_last")
    assert head[0] ^ base[0] == 1 and head[1:] == base[1:]
    assert tail[-1] ^ base[-1] == 1 and tail[:-1] == base[:-1]
    with pytest.raises(s.Stop):
        paired.pattern("arbitrary")


def test_fresh_run_can_change_only_the_simulator_identity():
    host = s.sha(b"test host")
    run_a = {"board_sha256": s.sha(b"first"), "cases": [{"completion_samples": 1}]}
    run_b = dict(run_a, board_sha256=host)
    digest = verify_input.run_digest(run_a, host)
    assert digest == s.sha(
        (json.dumps(run_b, sort_keys=True, indent=2) + "\n").encode()
    )
    assert run_a["board_sha256"] != host
    broken = dict(run_b, cases=[{"completion_samples": 0}])
    assert verify_input.run_digest(broken, host) != digest
    with pytest.raises(s.Stop):
        verify_input.run_digest(run_a, "not a digest")


@pytest.mark.parametrize(
    "case,n,completions",
    [
        ("unchanged", 131072, 1),
        ("program_last", 0, 0),
        ("slot_first", 8, 0),
        ("slot_last", 131072, 0),
    ],
)
def test_slot_read_counts_and_completion_are_both_required(case, n, completions):
    observed = {"loads": n // 8, "bytes": n, "unique": n, "stores": 0}
    access = {"09_main": observed, "13_head": dict.fromkeys(observed, 0)}
    pose = dict.fromkeys(("reads", "writes", "samples"), completions)
    assert paired.observations(case, access, pose) == observed
    with pytest.raises(s.Stop):
        paired.observations(case, access, dict.fromkeys(pose, 1 - completions))
    for column in observed:
        for label in access:
            wrong = deepcopy(access)
            wrong[label][column] += 1
            with pytest.raises(s.Stop):
                paired.observations(case, wrong, pose)
