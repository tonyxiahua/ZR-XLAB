"""Small host-only tests. No upstream checkout, Docker, network or payload."""

import json
from copy import deepcopy
from pathlib import Path
from types import SimpleNamespace

import pytest

from dev.c200.main_source import upstream as run
from dev.c200.main_source import upstream_history as hist
from dev.c200.main_source import upstream_host as host
from dev.c200.main_source import upstream_peer as peer
from dev.c200.main_source import verify_upstream as verify
from dev.c200.native import source as s


def sample():
    return {
        "mode_keys": ",".join(["menu"] * 25 + ["half"]),
        "mode_continuous_shutter": True,
        "mode_post_capture_ready": False,
        "mode_liveview_timeout_seconds": 10,
        "mode_focus_after_state": ",".join(
            f"{v}:3" for v in [*range(2, 25, 2), 58, 62, 66, 76, 80]
        ),
        "mode_tab_after_state": "28:0",
        "mode_ready_ppm_sha256": "c" * 64,
    }


def pack(args):
    return (json.dumps({"arguments": args}, indent=2) + "\n").encode()


@pytest.mark.parametrize("stage", [0, 1, 2, 3])
def test_temporary_preview_retains_screen_checks(monkeypatch, stage):
    data = sample()
    raw = pack(data)
    monkeypatch.setattr(host, "PREVIEW_PIN", host.digest(raw))
    desired = dict(data)
    if stage:
        desired["mode_continuous_shutter"] = False
    if stage >= 2:
        desired["mode_liveview_timeout_seconds"] = None
    if stage == 3:
        desired["mode_focus_after_state"] = ",".join(f"{v}:3" for v in range(2, 25, 2))
    monkeypatch.setattr(host, "FIXED_PIN", host.digest(pack(desired)))
    assert host.preview(raw, stage) == pack(desired)
    assert raw == pack(data)


@pytest.mark.parametrize(
    "delta",
    [
        {"mode_keys": "half,full,half"},
        {"mode_keys": ",".join(["full"] + ["menu"] * 24 + ["half"])},
        {"mode_post_capture_ready": True},
        {"mode_liveview_timeout_seconds": 7},
        {"mode_video_ready_after_state": 0},
        {"mode_continuous_shutter": False},
        {"mode_focus_after_state": "2:0,4:0"},
    ],
)
def test_preview_rejects_other_shutter_semantics(monkeypatch, delta):
    raw = pack(sample() | delta)
    monkeypatch.setattr(host, "PREVIEW_PIN", host.digest(raw))
    with pytest.raises(ValueError):
        host.preview(raw, 3)


@pytest.mark.parametrize("stage", [-1, False, 4, "1"])
def test_preview_checks_stage_type(monkeypatch, stage):
    raw = pack(sample())
    monkeypatch.setattr(host, "PREVIEW_PIN", host.digest(raw))
    with pytest.raises(ValueError):
        host.preview(raw, stage)


def test_preview_unknown_input():
    with pytest.raises(ValueError):
        host.preview(b"{}", 0)


def test_existing_file_is_never_overwritten(tmp_path):
    p = tmp_path / host.ENTRY
    p.write_text("reserved")
    with pytest.raises(ValueError):
        host.attempt(tmp_path, tmp_path, "photo", "empty", 0, "identity")
    assert p.read_text() == "reserved"


def test_dangling_link_is_not_an_empty_slot(tmp_path):
    path = tmp_path / host.ALIAS
    path.symlink_to(tmp_path / "missing")
    with pytest.raises(ValueError):
        host.attempt(tmp_path, tmp_path, "main10", "zeros_alias", 0, "identity")
    assert path.is_symlink() and not path.exists()


@pytest.mark.parametrize(
    "error", ["input", "observer", "unexpected", "out", "other", "exit", "ok"]
)
def test_disambiguate_invalid_name_and_fingerprint(tmp_path, monkeypatch, error):
    def invoke(args, cwd, env):
        assert Path(env["ZR_TEST_PATH"]) == tmp_path / host.ENTRY
        assert Path(env["ZR_TEST_PATH"]).read_bytes() == b""
        lines = [
            "[observer-installed]",
            "[python-child]",
            "[observer-installed]",
            "[test-input-open]",
        ]
        if error == "input":
            lines.pop()
        if error == "observer":
            lines.pop(0)
        if error == "unexpected":
            lines.append("[unexpected-child]")
        if error == "out":
            Path(args[args.index("--output") + 1]).mkdir()
        lines.append(host.ERRORS["identity"][1] if error != "other" else "wrong")
        return SimpleNamespace(
            returncode=0 if error == "exit" else 1, stderr="\n".join(lines).encode()
        )

    monkeypatch.setattr(host, "invoke", invoke)
    args = (tmp_path, tmp_path, "photo", "empty", 0, "identity")
    if error == "ok":
        assert host.attempt(*args) == {"exit": 1, "stop": "identity", "input_opens": 1}
    else:
        with pytest.raises(ValueError):
            host.attempt(*args)
    assert not (tmp_path / host.ENTRY).exists()


@pytest.mark.parametrize("mode", peer.MODES)
def test_peer_list_is_requested_not_proof_of_loaded_files(mode):
    receipt = {
        "mode": mode,
        "schema": peer.MODES[mode],
        "patched": False,
        "rom_profile": "ui",
        "rom_ids": peer.REQUESTED,
        "passed": False,
    }
    absent = "/private-test/app"
    rom = "/private-test/rom"
    msg = f"qemu-system-aarch64: Could not open '{absent}': No such file or directory\n"

    def classify(note, log=None, missing=False):
        return peer.classify(receipt | {"error": note}, log, mode, absent, rom, missing)

    assert (
        classify(repr(FileNotFoundError(2, "No such file or directory")), missing=True)
        == "missing_manifest"
    )
    assert (
        classify(repr(FileNotFoundError(f"Missing ROM file: {rom}")))
        == "missing_listed_file"
    )
    no_socket = repr(RuntimeError("QEMU failed to open control sockets"))
    assert classify(no_socket, msg) == "missing_main"
    for wrong in (
        None,
        "",
        msg.replace(absent, rom),
        msg + "different error",
        msg.replace("No such file", "Permission denied"),
    ):
        with pytest.raises(s.Stop):
            classify(no_socket, wrong)
    for delta in (
        {"passed": True},
        {"patched": True},
        {"rom_ids": []},
        {"delivered_keys": ["menu"]},
        {"nav_trace": [1]},
    ):
        with pytest.raises(s.Stop):
            peer.classify(
                receipt | delta | {"error": no_socket}, msg, mode, absent, rom, False
            )


def test_branch_compare_detects_a_launcher_change(monkeypatch):
    original = {
        k: "a"
        for k in (*hist.CHAIN, *hist.TOUCHED, "qemu/file")
        if hist.TOUCHED.get(k) != "A"
    }
    commit = {**original, **dict.fromkeys(hist.TOUCHED, "b")}
    monkeypatch.setattr(
        hist.a, "git", lambda *args: f"{hist.a.PARENT} 1795847135".encode()
    )
    monkeypatch.setattr(hist, "tree", lambda *args: commit)
    result = hist.proposal(None, original)
    assert result["preflight_identical"] and result["unchanged_qemu_tree"]
    commit["tools/run_zr.py"] = "different"
    with pytest.raises(s.Stop):
        hist.proposal(None, original)


@pytest.mark.parametrize("match", ["other.md:12:needle", "a.md:12:public input line"])
def test_sightings_never_accept_context_or_other_documents(monkeypatch, match):
    monkeypatch.setattr(
        hist.a, "git", lambda *args, **kwargs: f"{hist.a.XLAB}:{match}".encode()
    )
    with pytest.raises(s.Stop):
        hist.sightings(None, ["a.md"], ["needle"])


def test_session_model_rejects_an_unpinned_file(monkeypatch):
    monkeypatch.setattr(hist.a, "git", lambda *args: b"not a pinned source")
    with pytest.raises(s.Stop):
        peer.model(None)
    with pytest.raises(s.Stop):
        peer.source(None, "other.py")


@pytest.mark.parametrize("legacy", [True, False])
def test_docker_isolation(monkeypatch, legacy):
    def runner(args, **kwargs):
        if "inspect" in args:
            assert args[-1] == (run.board.TAG if legacy else run.NEW_TAG)
            return json.dumps(
                [
                    {
                        "Architecture": "arm64",
                        "Id": "id",
                        "Config": {
                            "Labels": {
                                "org.opencontainers.image.revision": hist.a.PARENT
                            }
                        },
                    }
                ]
            )
        assert args[args.index("--network") + 1] == "none"
        assert {
            "--read-only",
            "--pull=never",
            "--rm",
            "--cap-drop=ALL",
            "--security-opt=no-new-privileges",
        } <= set(args)
        assert not {"-v", "--volume", "--mount", "--privileged"}.intersection(args)
        assert args[args.index("--user") + 1] == "1000:1000"
        assert kwargs["input"] == Path(host.__file__).read_bytes()
        return json.dumps({"manifest_path_live": not legacy})

    monkeypatch.setattr(run.board, "run", runner)
    monkeypatch.setattr(peer, "model", lambda _: "fixed")
    assert run.linux(None, legacy=legacy)["manifest_path_live"] is not legacy


def inputs():
    def row(stop):
        return {
            "input_opens": int(stop == "identity"),
            "exit": host.ERRORS[stop][0],
            "stop": stop,
        }

    def cases(reason):
        return {key: row(reason if key != "missing" else "path") for key in host.CASES}

    return {
        "board": {"selected": 45, "selected_missing": 0, "resources_supplied": 0},
        "guest_program_started": False,
        "native_menu_confirmed": False,
        "native_menu_frames": 0,
        "system": "linux",
        "binary_sha256": "1" * 64,
        "controls": {
            key: cases("identity") for key in ("photo", "main10", "r3d", "preview_3")
        }
        | {
            "preview": cases("continuous"),
            "preview_1": {"empty": row("timeout")},
            "preview_2": {"empty": row("focus")},
        },
    }


@pytest.mark.parametrize(
    "change",
    [
        {"guest_program_started": True},
        {"native_menu_frames": 1},
        {"native_menu_confirmed": True},
        {"board": {"selected": 45, "selected_missing": 1, "resources_supplied": 0}},
    ],
)
def test_negative_controls_never_confer_acceptance(change):
    doc = inputs()
    assert verify.validation_counts(doc)["identity"] == 20
    with pytest.raises(s.Stop):
        verify.validation_counts(doc | change)


@pytest.mark.parametrize(
    "mutation", [{"exit": 0}, {"stop": "path"}, {"input_opens": False}]
)
def test_missing_open_or_unexpected_exit_invalidates_result(mutation):
    doc = inputs()
    doc["controls"]["r3d"]["empty"].update(mutation)
    with pytest.raises(s.Stop):
        verify.validation_counts(doc)


def test_additional_platform_receipt_compares_everything_except_binary():
    baseline = inputs()
    report = deepcopy(baseline)
    report["binary_sha256"] = "a" * 64
    assert verify.compare({"linux": baseline}, report) == "linux"
    for extra in (
        {"binary_sha256": "invalid"},
        {"extra": False},
        {"system": "other"},
        {"native_menu_confirmed": True},
    ):
        with pytest.raises(s.Stop):
            verify.compare({"linux": baseline}, report | extra)
    report["controls"]["photo"]["zeros_c200"]["input_opens"] = 0
    with pytest.raises(s.Stop):
        verify.compare({"linux": baseline}, report)


def test_optional_model_hash_never_executes_with_user_flags(tmp_path):
    with pytest.raises(ValueError):
        host.paused(tmp_path / "unused", "nikon-zr-lab", tmp_path)
