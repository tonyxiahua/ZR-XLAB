"""No source checkout, camera data, network, subprocess or simulator needed."""

import io
import json
import tarfile
from pathlib import Path
from types import SimpleNamespace

import pytest

from dev.c200.d25 import profile
from dev.c200.main_source import author as a
from dev.c200.main_source import author_accounts as accounts
from dev.c200.main_source import author_folder as folder
from dev.c200.main_source import author_host as ah
from dev.c200.main_source import author_stock as stock
from dev.c200.main_source import author_trace as trace
from dev.c200.main_source import verify_author as verify
from dev.c200.native import inputs
from dev.c200.native import source as s


@pytest.fixture
def local(tmp_path, monkeypatch):
    root = tmp_path.resolve()
    sample = b"only a unit test"
    monkeypatch.setattr(s, "MAIN_SIZE", len(sample))
    monkeypatch.setattr(s, "MAIN", s.sha(sample))
    return root, sample


def command(base, program, items):
    assert not items
    return [
        "test-only",
        "-M",
        f"nikon-zr-lab,test-option=on,statistics-raw={base}/bars.raw",
        "-kernel",
        str(program),
    ]


@pytest.fixture
def builder(monkeypatch):
    ref = SimpleNamespace(command=command)
    monkeypatch.setattr(
        folder,
        "sys",
        SimpleNamespace(flags=SimpleNamespace(isolated=True), dont_write_bytecode=True),
    )
    monkeypatch.setattr(a, "raw", lambda *args: b"mock source")
    monkeypatch.setattr(s, "inventory", lambda arg: [])
    monkeypatch.setattr(s, "load", lambda *args: ref)
    return ref


@pytest.mark.parametrize(
    "value,expected",
    [
        (None, None),
        ({}, None),
        ({"login": "KACONAH"}, True),
        ({"login": "different"}, False),
        ({"login": "kaconAh-other"}, False),
    ],
)
def test_no_assumed_identity(value, expected):
    assert accounts.same(value) is expected


def test_fork_needs_both_projects_and_same_actor():
    base = {
        "type": "ForkEvent",
        "id": "42",
        "created_at": "now",
        "actor": {"login": "kaconAh"},
        "repo": {"name": accounts.ORIGIN},
        "payload": {"forkee": {"full_name": accounts.GUI}},
    }
    noisy = [
        base | {"actor": None},
        base | {"type": "WatchEvent"},
        base | {"repo": {"name": "other"}},
        base | {"payload": {"forkee": {"full_name": "different"}}},
    ]
    assert accounts.events(noisy + [base]) == [{"id": "42", "created_at": "now"}]


def test_mismatched_pinned_source_not_imported(monkeypatch):
    monkeypatch.setattr(a, "git", lambda *args, **kw: b"not the pinned file")
    with pytest.raises(s.Stop):
        a.raw(None, a.FIRST, "zrui/server.py")


@pytest.mark.parametrize(
    "rev,name",
    [("HEAD", "zrui/server.py"), (a.FIRST, "../anything"), (a.XLAB, "zrui/server.py")],
)
def test_refuse_unpinned_source_without_git(monkeypatch, rev, name):
    monkeypatch.setattr(a, "git", lambda *args: pytest.fail("no git for this pair"))
    with pytest.raises(s.Stop):
        a.raw(None, rev, name)


def test_missing_historical_object_fails(monkeypatch):
    def missing(repo, op, *args, **kw):
        if op == "rev-list":
            return b"1\n2\n"
        return b"blob 123\nmissing missing\n"

    monkeypatch.setattr(a, "git", missing)
    with pytest.raises(s.Stop):
        a.inventory(None, [a.PARENT])


@pytest.mark.parametrize("loc", folder.SERVERS)
def test_server_is_only_metadata_even_if_same_size(local, loc, monkeypatch):
    root, sample = local
    dest = root / loc
    dest.parent.mkdir(exist_ok=True)
    dest.write_bytes(sample)
    monkeypatch.setattr(
        folder.main_folder, "digest", lambda *args: pytest.fail("private record")
    )
    report = folder.inspect(root)
    assert report["records"][loc] == {"status": "present_metadata_only"}
    assert not report["main_identity_verified"]
    assert not report["process_created"]
    assert sample.decode() not in str(report)


@pytest.mark.parametrize("path", ["server.json", "runs", "firmware", "launch.json"])
def test_ignores_untrusted_links(local, path):
    root, sample = local
    dest = root / "store"
    dest.mkdir()
    link = dest / path
    if path in ("runs", "firmware"):
        link.symlink_to(root, target_is_directory=True)
        path += "/server.json" if path == "runs" else "/launch.json"
    else:
        (root / "outside").write_bytes(sample)
        link.symlink_to(root / "outside")
    report = folder.inspect(dest)
    assert report["records"][path] == {"status": "unavailable"}
    assert not report["main_identity_verified"]


def test_oversize_record_and_fifo(local):
    root, _ = local
    (root / "launch.json").write_bytes(b"z" * (inputs.MAX_JSON + 1))
    folder.os.mkfifo(root / "server.json")
    rows = folder.inspect(root)["records"]
    assert rows["launch.json"] == rows["server.json"] == {"status": "unavailable"}


def test_reference_unavailable_and_fixture(local, monkeypatch):
    root, _ = local
    (root / "launch.json").write_text("{}")
    assert (
        folder.inspect(root)["records"]["launch.json"]["status"]
        == "unchecked_without_reference"
    )
    monkeypatch.setitem(s.FILES, "tests/launch-fixture.json", s.sha(b"{}"))
    assert folder.inspect(root)["records"]["launch.json"]["status"] == "test_only"


@pytest.mark.parametrize("placement", ["standard", "relocated"])
@pytest.mark.parametrize("name", [profile.MAIN_NAME, "main-c200.bin", "unusual-name"])
def test_name_not_used_as_proof(local, builder, placement, name):
    root, sample = local
    fw = root / "firmware"
    fw.mkdir()
    original = fw if placement == "standard" else root / "no-longer-there"
    doc = fw / "launch.json"
    raw = json.dumps({"command": command(original, original / name, [])})
    doc.write_text(raw)
    row = folder.inspect(root, root)["records"]["firmware/launch.json"]
    assert row["status"] == placement
    assert row["path_matches_first_verified_main"] is None
    (fw / name).write_bytes(sample)
    report = folder.inspect(root, root)
    row = report["records"]["firmware/launch.json"]
    assert row["name_matches_first_verified_main"]
    assert row["path_matches_first_verified_main"] is (placement == "standard")
    assert report["main_identity_verified"]
    assert not report["record_commands_executed"]
    assert not report["camera_resources_checked"]
    assert str(root) not in str(report)
    assert doc.read_text() == raw


def test_record_cannot_select_external_match(local, builder):
    root, sample = local
    scope = root / "scope"
    scope.mkdir()
    outside = root / "outside"
    outside.write_bytes(sample)
    raw = json.dumps({"command": command(scope, outside, [])})
    (scope / "launch.json").write_text(raw)
    report = folder.inspect(scope, root)
    assert report["records"]["launch.json"]["status"] == "standard"
    assert not report["main_identity_verified"]
    assert "outside" not in str(report)


@pytest.mark.parametrize(
    "bad", ["extra", "repeated", "no_program", "not_json", "relative"]
)
def test_damaged_records(local, builder, bad):
    root, _ = local
    args = command(root, root / "anything", [])
    payload = {
        "extra": json.dumps({"command": args + ["extra"]}),
        "repeated": '{"command":[],"command":' + json.dumps(args) + "}",
        "no_program": json.dumps({"command": args[:-1]}),
        "not_json": "[",
        "relative": json.dumps({"command": args[:-1] + ["../private"]}),
    }
    (root / "launch.json").write_text(payload[bad])
    report = folder.inspect(root, root)
    assert report["records"]["launch.json"] == {"status": "invalid"}
    assert not report["main_identity_verified"]


@pytest.mark.parametrize(
    "override",
    [
        {"url": "http://localhost:12121"},
        {"url": "http://127.0.0.1:0"},
        {"url": "http://127.0.0.1:65536"},
        {"url": "http://127.0.0.1:1/more"},
        {"pid": 13},
        {"pid": True},
        {"record": "outside"},
        {},
    ],
)
def test_loopback_record_must_match_caller(local, override):
    root, _ = local
    runs = root / "runs"
    runs.mkdir()
    valid = {
        "url": "http://127.0.0.1:12121",
        "pid": 1,
        "record": str(root / "firmware/launch.json"),
    }
    (runs / "server.json").write_text(json.dumps(valid | override))
    if override:
        with pytest.raises(s.Stop):
            ah.server_metadata(runs, 1)
    else:
        assert ah.server_metadata(runs, 1) == 12121


def test_diagnostics_are_specific_and_do_not_publish_paths():
    path = Path("/fictional/secret/old-name")
    line = f"Could not open '{path}': No such file or directory"
    assert trace.diagnostic([line], path) == "missing_main"
    with pytest.raises(s.Stop) as err:
        trace.diagnostic([line], Path("/different"))
    assert "secret" not in str(err.value)


def test_in_place_server_record_requires_two_stable_observations(local, monkeypatch):
    root, _ = local
    runs = root / "runs"
    runs.mkdir()
    path = runs / "server.json"
    rec = {
        "url": "http://127.0.0.1:2020",
        "pid": 2,
        "record": str(root / "firmware/launch.json"),
    }
    proc = SimpleNamespace(pid=2, poll=lambda: None)
    writes = iter(["", "{", json.dumps(rec), None])
    calls = []

    def step(delay):
        change = next(writes)
        calls.append(delay)
        if change is not None:
            path.write_text(change)

    monkeypatch.setattr(ah, "time", SimpleNamespace(monotonic=lambda: 0, sleep=step))
    assert ah.wait_port(proc, runs) == 2020
    assert len(calls) == 4


def test_source_verification_failure_never_installs(local, monkeypatch):
    root, sample = local
    item = root / "test"
    item.write_bytes(sample)
    monkeypatch.setattr(
        stock,
        "signature",
        lambda *_a, **_kw: SimpleNamespace(returncode=1, stderr=b"bad signature"),
    )
    with pytest.raises(s.Stop):
        stock.installed(item, root, s.sha(sample))
    assert not (root / "installed").exists()


def test_install_requires_valid_strict_result(local, monkeypatch):
    root, sample = local
    item = root / "test"
    item.write_bytes(sample)

    def simulated(path, *, strict):
        return SimpleNamespace(returncode=int(path != item and strict), stderr=b"")

    monkeypatch.setattr(stock, "signature", simulated)
    with pytest.raises(s.Stop):
        stock.installed(item, root, s.sha(sample))
    assert item.read_bytes() == sample


def example():
    trials = []
    errors = ["pcie", "statistics", "missing_main", "missing_main"]
    for i, (name, fix, pattern, old) in enumerate(trace.CASES):
        trials.append(
            {
                "case": name,
                "standard_record": True,
                "http": 200,
                "diagnostic": errors[i],
                "server_sha256": s.FIXED_SERVER if fix else s.FILES["zrui/server.py"],
                "test_pattern": pattern,
                "xlab_name_selected": old,
                "first_observed_no_pid_ms": 300,
                "observed_stopped_ms": 500,
                "starting_without_pid_observed": True,
                "final_state": "stopped",
                "frames": 0,
                "final_pid": None,
                "server_exit": 0,
            }
        )
    return {
        "schema": "zr-gui-to-qemu/1",
        "source": a.FIRST,
        "board_sha256": "a" * 64,
        "paused_start_requested": True,
        "camera_files_supplied": False,
        "native_menu_confirmed": False,
        "trials": trials,
    }


@pytest.mark.parametrize(
    "change",
    [
        {"frames": True},
        {"frames": 1},
        {"final_pid": 1},
        {"diagnostic": "missing_main"},
        {"http": 201},
        {"final_state": "running"},
        {"observed_stopped_ms": 100},
        {"first_observed_no_pid_ms": True},
        {"starting_without_pid_observed": False},
        {"extra": True},
        {"test_pattern": True},
        {"xlab_name_selected": True},
    ],
)
def test_reject_false_boot_control(change):
    report = example()
    verify.control(report)
    report["trials"][0].update(change)
    with pytest.raises(s.Stop):
        verify.control(report)


@pytest.mark.parametrize(
    "key", ["camera_files_supplied", "native_menu_confirmed", "paused_start_requested"]
)
def test_negative_evidence_only(key):
    record = example()
    record[key] = not record[key]
    with pytest.raises(s.Stop):
        verify.control(record)


@pytest.mark.parametrize("variant", ["repeated", "symlink", "different", "absent"])
def test_unexpected_archive_never_materialized(local, monkeypatch, variant):
    root, _ = local
    buf = io.BytesIO()
    with tarfile.open(mode="w", fileobj=buf) as out:
        if variant != "absent":
            entry = tarfile.TarInfo("marker")
            if variant == "symlink":
                entry.type = tarfile.SYMTYPE
                entry.linkname = "../other"
            out.addfile(entry)
            if variant == "repeated":
                out.addfile(entry)
    monkeypatch.setattr(a, "git", lambda *args: buf.getvalue())
    with pytest.raises(s.Stop):
        stock.sources(None, a.FIRST, root)
    assert not list(root.iterdir())


def test_unrelated_archive_rejected_before_export(local, monkeypatch):
    root, data = local
    candidate = root / "source"
    candidate.write_bytes(data)
    monkeypatch.setattr(a, "git", lambda *args: pytest.fail("unexpected export"))
    with pytest.raises(s.Stop):
        stock.compile_board(None, candidate, root)
    assert list(root.iterdir()) == [candidate]


@pytest.mark.parametrize(
    "field",
    [
        "binary_sha256",
        "source_files",
        "sources_unchanged",
        "compiled_inventory_sha256",
        "source_inventory_sha256",
        "qemu_archive_sha256",
        "compiled_board_sha256",
        "revisions",
    ],
)
def test_pristine_build_must_match_the_tested_executable_and_sources(field):
    obj = pristine_example()
    verify.original(obj)
    obj["build"][field] = "unverified"
    with pytest.raises(s.Stop):
        verify.original(obj)


def pristine_example():
    trial = example()
    original = {
        "revisions": list(a.VERSIONS),
        "source_files": 97,
        "sources_unchanged": True,
        "source_inventory_sha256": stock.PIN,
        "qemu_archive_sha256": stock.build.TAR_SHA,
        "compiled_board_sha256": stock.build.GUI_SOURCE,
        "compiled_inventory_sha256": stock.COMPILED,
        "binary_sha256": trial["board_sha256"],
    }
    media = example()
    media["schema"] = "zr-gui-cf-file/1"
    media["trials"] = [
        row
        | {
            "case": case[0],
            "server_sha256": s.FILES["zrui/server.py"],
            "empty_cf_bytes_unchanged": 134217728,
        }
        for row, case in zip(media["trials"][2:], trace.CARD_CASES, strict=True)
    ]
    return {
        "schema": "zr-gui-pristine/1",
        "native_menu_confirmed": False,
        "trace": trial,
        "virtual_cf": media,
        "installation": {
            "original_verification_exit": 0,
            "original_strict_exit": 1,
            "original_resource_diagnostic": True,
            "installed_strict_exit": 0,
            "installed_bytes_identical": True,
        },
        "build": original,
    }


@pytest.mark.parametrize(
    "field,bad",
    [
        ("original_strict_exit", 0),
        ("original_resource_diagnostic", False),
        ("original_verification_exit", 1),
        ("installed_strict_exit", 1),
        ("installed_bytes_identical", False),
    ],
)
def test_bad_install_receipt_is_rejected(field, bad):
    obj = pristine_example()
    obj["installation"][field] = bad
    with pytest.raises(s.Stop):
        verify.original(obj)


@pytest.mark.parametrize(
    "field,bad",
    [
        ("server_sha256", s.FIXED_SERVER),
        ("empty_cf_bytes_unchanged", 0),
        ("frames", 1),
        ("test_pattern", False),
        ("diagnostic", "pcie"),
        ("xlab_name_selected", True),
    ],
)
def test_card_pair_needs_unmodified_service_and_missing_file(field, bad):
    obj = pristine_example()
    obj["virtual_cf"]["trials"][0][field] = bad
    with pytest.raises(s.Stop):
        verify.original(obj)
