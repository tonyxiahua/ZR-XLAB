"""Offline checks for the dated claims, test-only input boundary and QMP receipts."""

import json
from pathlib import Path
from types import SimpleNamespace

import pytest

from dev.c200.d25 import profile
from dev.c200.main_source import paired
from dev.c200.main_source import receipt_history as history
from dev.c200.main_source import receipt_probe as probe
from dev.c200.main_source import receipt_run as run
from dev.c200.main_source import verify_receipts as verify
from dev.c200.native import source as s
from dev.c200.resources import board


def test_counts_do_not_turn_into_run_attribution():
    matches = {k: [] for k in history.KEYS | history.SHORT}
    matches["version_first8"] = [("note", 22), ("other", 7), ("other", 19)]
    matches["main_name"] = [("registry", 35)]
    matches["main_first8"] = [("registry", 35), ("early", 34)]
    matches["vm_label"] = [("note", 23), ("registry", 13)]
    counts = history.occurrences(matches)
    assert counts["documents"]["version_first8"] == 2
    assert counts["occurrences"]["version_first8"] == 3
    pairs = counts["documents_with_version_first8_and"]
    assert pairs["main_name"] == pairs["main_first8"] == 0 and pairs["vm_label"] == 1
    matches["main_first8"].append(("other", 8))
    assert (
        history.occurrences(matches)["documents_with_version_first8_and"]["main_first8"]
        == 1
    )


@pytest.mark.parametrize(
    "value", ["wrong-revision:file:10:abcd", "rev:missing:10:abcd", "rev:file:10:extra"]
)
def test_offline_search_needs_exact_bounds(monkeypatch, value):
    def fake(repo, *args, **flags):
        assert "--no-textconv" in args and "-o" in args and "-F" in args
        return value.encode()

    monkeypatch.setattr(history.a, "git", fake)
    with pytest.raises(s.Stop):
        history.hits(None, "rev", {"only": "abcd"}, {"file": ""})


@pytest.mark.parametrize("field", ["count", "truncated", "pagination"])
def test_visible_counts_are_not_assumed_on_error(monkeypatch, field):
    def api(path):
        if "/actions/" in path:
            if field == "truncated":
                return {}
            return {"total_count": True if field == "count" else 0}
        return [{}] * 100

    monkeypatch.setattr(history.timeline, "api", api)
    with pytest.raises((s.Stop, KeyError)):
        history.channels()


def test_public_queries_keep_only_counts(monkeypatch):
    calls = []

    def api(path):
        calls.append(path)
        return (
            {"total_count": 0, "private": "sentinel"}
            if "/actions/" in path
            else [{"private": "sentinel"}]
        )

    monkeypatch.setattr(history.timeline, "api", api)
    result = history.channels()
    assert len(set(calls)) == 15
    assert not result["logs_or_artifacts_downloaded"]
    assert all("?" in p and "/logs" not in p for p in calls)
    assert "sentinel" not in json.dumps(result)


def test_inventory_comparison_uses_actual_ranges_and_paths():
    rows = [("/r/input", probe.ENTRY, 4), ("/r/number", probe.ENTRY + 4, 4)]

    class Monitor:
        def hmp(self, cmd):
            if cmd == "info mtree -f":
                return "40000000-47ffffff (prio 0, romd): z9.main-image"
            assert cmd == "info roms"
            return "\n".join(
                f'addr={a:016x} size=0x{n:06x} mem=ram name="{name}"'
                for name, a, n in self.live
            )

    q = Monitor()

    def test(cells):
        q.live = cells
        return probe.inventory(q, rows)

    assert test(rows) == test(rows[::-1])
    for wrong in (
        rows[:1],
        [*rows, rows[1]],
        [rows[0], ("/r/different", probe.ENTRY + 4, 4)],
        [rows[0], ("/r/number", probe.ENTRY + 5, 4)],
        [rows[0], ("/r/number", probe.ENTRY + 4, 3)],
    ):
        with pytest.raises(ValueError):
            test(wrong)
    for a, n in ((probe.ENTRY + 1, 4), (probe.END, 4), (probe.ENTRY + 4, 0)):
        rows[1] = ("/r/number", a, n)
        with pytest.raises(ValueError):
            test(rows)


def test_worker_has_no_external_image_option(tmp_path):
    packet = {"session": "test", "header": bytes(256).hex(), "banks": []}
    for extra in (
        {},
        {"firmware": "sample"},
        {"flags": ["-drive"]},
        {"manifest": "unused"},
    ):
        with pytest.raises(ValueError):
            probe.inputs({**packet, **extra})
    with pytest.raises(s.Stop):
        board.compile_programs(tmp_path, upstream_board=b"unrecognized")
    assert not list(tmp_path.iterdir())


def test_fixed_programs_match_independent_source_and_slots():
    assert probe.PROGRAMS == paired.KERNEL and s.MAIN not in probe.PROGRAMS
    assert probe.UI == profile.UI
    rows = [[i, 0, 64] for i in profile.UI]
    assert probe.slots("empty", rows) == []
    assert probe.slots("only09", rows) == rows[:1]
    assert probe.slots("all_and_0c", rows) == probe.slots("all", rows) == rows
    for n in probe.UI:
        assert [x[0] for x in probe.slots(f"omit_{n:02X}", rows)] == [
            k for k in probe.UI if k != n
        ]
    with pytest.raises(ValueError):
        probe.slots("other", rows)
    for case in paired.CASES:
        assert probe.marker(9, paired.SLOT, case) == paired.pattern(case)


def test_linux_does_not_mount_working_directory(monkeypatch):
    image = "sha256:" + "3" * 64

    def invoke(args, **options):
        if "inspect" in args:
            return json.dumps(
                [
                    {
                        "Id": image,
                        "Architecture": "arm64",
                        "Config": {
                            "Labels": {
                                "org.opencontainers.image.revision": run.a.PARENT
                            }
                        },
                    }
                ]
            )
        assert args[:2] == ["docker", "run"]
        assert {"--read-only", "--pull=never", "--cap-drop=ALL"} <= set(args)
        assert args[args.index("--network") + 1] == "none"
        assert args[args.index("--user") + 1] == "1000:1000"
        assert not set(args).intersection({"--privileged", "-v", "--mount", "--volume"})
        assert image in args
        assert args[-1] == Path(probe.__file__).read_text()
        assert json.loads(options["input"]) == {"test": True}
        return json.dumps({"system": "linux", "binary_sha256": probe.LINUX})

    monkeypatch.setattr(run.board, "run", invoke)
    assert run.linux({"test": True})["system"] == "linux"


@pytest.mark.parametrize(
    "bad",
    [
        s.MAIN,
        s.UPDATE,
        verify.upstream_history.HISTORICAL_QEMU,
        *paired.KERNEL,
        "0",
        None,
    ],
)
def test_wrong_build_roles_rejected(bad):
    with pytest.raises(s.Stop):
        verify.build_id(bad)


def test_blank_screendump_does_not_mean_guest_output(tmp_path):
    class Monitor:
        def query_status(self):
            return {"status": "prelaunch", "running": False}

        def command(self, cmd):
            return [] if cmd == "query-block" else [{}] * 4

        def qom_get_json(self, path, key):
            if key == "zr-orientation-state":
                return {"reads": 0, "writes": 0, "samples": 0}
            return {
                "period_ns": 33333333,
                "active": False,
                "ticks": 0,
                "frames": self.frames,
            }

        def hmp(self, cmd):
            if cmd == "info mtree -f":
                return "40000000-47ffffff (prio 0, romd): z9.main-image"
            assert cmd == "info roms"
            return f'addr={probe.ENTRY:x} size=0x04 mem=ram name="/r/input"'

        def screendump(self, f):
            f.write_bytes(self.ppm)

    q = Monitor()
    trial = SimpleNamespace(qmp=q, work_dir=tmp_path, virtual_ns=lambda: 0)
    files = [("/r/input", probe.ENTRY, 4)]
    q.frames, q.ppm = 0, probe.BLANK
    assert probe.observe(trial, files, True)[2] == s.sha(probe.BLANK)
    for q.frames, q.ppm in ((1, probe.BLANK), (0, probe.BLANK + b"unexpected")):
        with pytest.raises(ValueError):
            probe.observe(trial, files, True)


def test_foreign_reports_never_vouch_for_guest_success():
    for value in ("original", "zr-prepared-session/1", "d2-5-update-page/1"):
        with pytest.raises(s.Stop):
            verify.compare({}, {"schema": value, "native_menu_confirmed": True})
