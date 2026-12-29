"""Archive and test matrix controls. No network requests, Docker or Nikon files."""

import pytest

from dev.c200.before import board, timeline, verify
from dev.c200.native import source as s


def diagnostic():
    return {
        "board_sha256": board.EXPECTED,
        "files": 289,
        "unit_tests": 33,
        "pixel_test": True,
        "observations": {
            name: {"calls": board.fixed_example()[name], "checks": n}
            for name, n in zip(board.NAMES, (None, 108, 13, 138), strict=True)
        },
        "zr_qemu": board.REV,
        "schema": "zr-emu02-inputs/1",
        "lima_replayed": False,
        "dedup_card_replayed": False,
        "camera_application_started": False,
        "native_menu_confirmed": False,
    }


def test_public_board_has_no_camera_case():
    report = diagnostic()
    assert board.verify(report, archived=True) == {
        "processes": 14,
        "zr_processes": 6,
        "service_test_inputs": 1,
        "zero_inputs": 13,
        "camera_inputs": 0,
    }
    report["board_sha256"] = "a" * 64
    assert board.verify(report)["camera_inputs"] == 0
    with pytest.raises(ValueError):
        board.verify(report, archived=True)


@pytest.mark.parametrize(
    "change", ("guest", "menu", "guest_size", "missing", "model", "value_type", "extra")
)
def test_diagnostic_tampering(change):
    report = diagnostic()
    calls = report["observations"]["check_receiver_frames"]["calls"]
    if change == "guest":
        report["camera_application_started"] = True
    elif change == "menu":
        report["native_menu_confirmed"] = True
    elif change == "guest_size":
        calls[0][1] = s.MAIN_SIZE
    elif change == "missing":
        calls.pop()
    elif change == "model":
        calls[0][0] = "nikon-zr-lab"
    elif change == "value_type":
        calls[0][2] = 0
    else:
        report["unexpected"] = True
    with pytest.raises(ValueError):
        board.verify(report)


def test_cutoff_does_not_depend_on_commit_order_or_file_body(monkeypatch):
    early = b"100644 blob abc\tnotes/sessions/2026-11-28-first.md\n"
    other = b"100644 blob aaa\tnotes/sessions/2026-11-29-second.md\n"
    ref = b"100644 blob bbb\tdocs/2026-11-27-note.md\n"
    monkeypatch.setattr(timeline, "SESSION_TREE", s.sha(early))
    assert timeline.sessions(other + early + ref) == [("2026-11-28", "abc")]
    with pytest.raises(s.Stop):
        timeline.sessions(early.replace(b"abc", b"xyz"))


@pytest.fixture
def current_listing(monkeypatch):
    old_path = "notes/sessions/2026-11-28-example.md"
    entries = [
        {"type": "tree", "mode": "040000"},
        {
            "type": "blob",
            "mode": "100644",
            "sha": "a" * 40,
            "size": 11,
            "path": old_path,
        },
        {"type": "blob", "mode": "100644", "sha": "b" * 40, "size": 12, "path": "x"},
    ]
    a, b = "a" * 40, "b" * 40
    note = f"100644 blob {a}\t{old_path}\n"
    sized = f"100644 blob {a} 11\t{old_path}\n100644 blob {b} 12\tx\n"
    monkeypatch.setattr(timeline, "SESSION_TREE", s.sha(note.encode()))
    monkeypatch.setattr(timeline, "SIZED_FILES", s.sha(sized.encode()))
    repo = timeline.XLAB
    pages = {
        repo: {
            "id": timeline.REPO_ID,
            "full_name": repo,
            "fork": False,
            "created_at": timeline.REPO_CREATED,
        },
        f"{repo}/git/commits/{timeline.REV}": {
            "sha": timeline.REV,
            "tree": {"sha": timeline.TREE_ID},
        },
        f"{repo}/git/trees/{timeline.TREE_ID}?recursive=1": {
            "sha": timeline.TREE_ID,
            "truncated": False,
            "tree": entries,
        },
    }
    seen = []

    def get(path):
        assert path in pages, "No former parent, issue lookup or alternate URL"
        seen.append(path)
        return pages[path]

    monkeypatch.setattr(timeline, "api", get)
    return pages, entries, seen


def test_current_listing_is_not_a_fresh_attribution(current_listing):
    pages, _, seen = current_listing
    got = timeline.current_network()
    assert seen == list(pages)
    assert got["schema"] == "zr-before-current/1"
    assert not got["parent_listed"] and not got["source_listed"] and not got["fork"]
    assert got["owner_matches_comment"] is None
    assert got["parent_notice_checked"] is False
    assert got["main_obtained"] is False
    assert got["native_menu_verified"] is False
    assert got["files"]["early_notes"] == 1 and got["files"]["total"] == 23
    seen.clear()
    with pytest.raises(s.Stop):
        timeline.network()
    assert seen == [timeline.XLAB]


@pytest.mark.parametrize(
    "change",
    [
        "id",
        "commit",
        "tree",
        "truncated",
        "reorder",
        "size-swap",
        "mode",
        "path",
        "object",
    ],
)
def test_current_listing_rejects_drift(current_listing, change):
    pages, files, _ = current_listing
    repo, commit, tree = pages.values()
    if change == "id":
        repo["id"] += 1
    elif change == "commit":
        commit["sha"] = "0" * 40
    elif change == "tree":
        commit["tree"]["sha"] = "0" * 40
    elif change == "truncated":
        tree["truncated"] = True
    elif change == "reorder":
        files.reverse()
    elif change == "size-swap":
        files[1]["size"], files[2]["size"] = files[2]["size"], files[1]["size"]
    elif change == "mode":
        files[2]["mode"] = "120000"
    elif change == "path":
        files[2]["path"] = "y"
    elif change == "object":
        files[2]["sha"] = "c" * 40
    with pytest.raises(s.Stop):
        timeline.current_network()


@pytest.mark.parametrize(
    "case", ["owner", "body", "changed_after", "other_parent", "truncated"]
)
def test_online_attribution_rejects_partial_or_different_evidence(monkeypatch, case):
    def get(path):
        if path == "tonyxiahua/ZR-XLAB":
            return {
                k: {"full_name": timeline.PARENT, "owner": {"id": 1}}
                for k in ("parent", "source")
            } | {"fork": True}
        if "issues/comments/" in path:
            return {
                "created_at": timeline.COMMENT,
                "updated_at": "later" if case == "changed_after" else timeline.COMMENT,
                "user": {"id": 2 if case == "owner" else 1},
                "body": ""
                if case == "body"
                else "I cannot contribute captures or plaintext",
            }
        if "commits?" in path:
            return [
                {
                    "sha": timeline.NOTICE,
                    "parents": [
                        {"sha": "other" if case == "other_parent" else timeline.REV}
                    ],
                }
            ]
        if path.endswith("/trees/main"):
            return {
                "sha": timeline.NOTICE,
                "truncated": case == "truncated",
                "tree": [{"path": "README.md"}],
            }
        pytest.fail("A failed attribution must stop here")

    monkeypatch.setattr(timeline, "api", get)
    with pytest.raises(s.Stop):
        timeline.network()


def test_verifier_cannot_assume_an_empty_folder_is_valid(tmp_path):
    with pytest.raises(FileNotFoundError):
        verify.verify(tmp_path)
    (tmp_path / "timeline.json").write_text("{}")
    with pytest.raises(s.Stop):
        verify.verify(tmp_path)


def test_official_report_accepts_only_the_source_archive(tmp_path, monkeypatch):
    from dev.c200 import compare_oss as oss

    target = tmp_path / "ZR_v2.00-GPL_sources.tar.xz"
    target.write_bytes(b"not an archive")
    monkeypatch.setattr(
        oss, "inventory", lambda *a: pytest.fail("unexpected archive traversal")
    )
    with pytest.raises(ValueError):
        oss.zr_only(target)
    with target.open("ab") as f:
        f.truncate(123_649_884)
    with pytest.raises(ValueError, match="changed source"):
        oss.zr_only(target)
    link = tmp_path / "other"
    link.symlink_to(target)
    with pytest.raises(ValueError, match="expected the unmodified"):
        oss.zr_only(link)


def release_rows(code):
    from dev.c200.before import update

    return "".join(
        f"<tr><th>{key}</th><td>{value}</td></tr>"
        for key, value in (
            ("name", "ZR C 2.00"),
            ("model", "ZR"),
            (update.RANGES[code], "C 1.01&ndash;1.11"),
            ("file", "ZR__0200.bin"),
        )
    )


@pytest.mark.parametrize("code", ("zh-cn", "zh-tw", "ko", "en", "ja"))
def test_compatible_range_requires_unanimous_version_tables(code):
    from dev.c200.before import update

    rows = release_rows(code)
    assert update.published(code, (rows + rows).encode()) == ["1.01", "1.11"]
    for old, wrong in [
        ("ZR C", "ZR8 C"),
        ("2.00", "2.01"),
        ("1.01", "1.02"),
        ("1.11", "1.12"),
        ("&ndash;", " and "),
        ("ZR__0200.bin", "ZR__0201.bin"),
    ]:
        test = rows.replace(old, wrong)
        with pytest.raises(s.Stop):
            update.published(code, (rows + test).encode())
    with pytest.raises(s.Stop):
        update.published(code, b"")


@pytest.mark.parametrize(
    "installed,result",
    [
        ("1.00", "outside_published_range"),
        ("1.01", "within_published_range_only"),
        ("1.11", "within_published_range_only"),
        ("1.12", "outside_published_range"),
        ("2.00", "target_already_installed"),
        ("2.01", "outside_published_range"),
    ],
)
def test_published_range_is_not_an_install_or_reinstall_test(installed, result):
    from dev.c200.before import update

    assert update.version_result(installed) == result
    for invalid in ("2", "1.1", "1.01.00", "C 2.00", "2.00 "):
        with pytest.raises(s.Stop):
            update.version_result(invalid)


def test_local_reference_is_not_a_signature_or_install_check(monkeypatch, tmp_path):
    from dev.c200.before import update

    payload = b"local test"
    monkeypatch.setattr(s, "UPDATE_SIZE", len(payload))
    monkeypatch.setattr(s, "UPDATE", s.sha(payload))
    monkeypatch.setattr(update.sources, "valid", lambda *args: True)
    pages = tmp_path / "downloadcenter"
    pages.mkdir()
    for code in update.RANGES:
        (pages / (code + ".html")).write_text(release_rows(code))
    source = tmp_path / update.NAME
    source.write_bytes(payload)
    result = update.review(tmp_path, "2.00", source)
    assert result["local_reference_match"] and result["file_name_matches"]
    assert result["version_result"] == "target_already_installed"
    assert not any(
        result[k]
        for k in (
            "flash_confirmed",
            "signature_verified",
            "custom_package_verified",
            "camera_connected",
            "camera_version_read",
        )
    )
    assert not update.review(tmp_path, "2.00")["file_checked"]
    assert source.read_bytes() == payload
    link = tmp_path / "link"
    link.symlink_to(source)
    with pytest.raises(s.Stop):
        update.review(tmp_path, "2.00", link)
    source.write_bytes(b"X" + payload[1:])
    with pytest.raises(s.Stop):
        update.review(tmp_path, "2.00", source)


def iso_record(a, b, *, kind=7, count=14, expansion=0):
    import struct

    return struct.pack(">IHHB3xHB3xH2x", 0x2000025, kind, count, a, expansion, b, 0)


@pytest.mark.parametrize(
    "one,two,iso_a,iso_b",
    [(96, 96, 800, 800), (132, 132, 6400, 6400), (96, 132, 800, 6400)],
)
def test_iso_headers_are_independent_tags_only(one, two, iso_a, iso_b):
    from dev.c200.before import iso

    assert iso.iso_info(iso_record(one, two)) == {"ISO": iso_a, "ISO2": iso_b}


@pytest.mark.parametrize(
    "invalid",
    [
        b"",
        iso_record(96, 96)[:-1],
        iso_record(96, 96) * 2,
        iso_record(96, 96, kind=1),
        iso_record(96, 96, count=13)[:-1],
        iso_record(96, 96, expansion=2),
    ],
)
def test_incomplete_or_unsupported_iso_evidence(invalid):
    from dev.c200.before import iso

    with pytest.raises(ValueError):
        iso.iso_info(invalid)


def test_zr_iso_comparison_does_not_change_the_original_seven_samples():
    from dev.c200.before import iso

    assert len(iso.media.DIGESTS) == 7 and len(iso.media.ARCHIVES) == 3
    assert len(iso.NAMES) == 5 and len(iso.media.ISO_DIGESTS) == 2
    assert not set(iso.media.ISO_ARCHIVES).intersection(iso.media.ARCHIVES)
    assert all(name.endswith(".R3D") for name in iso.NAMES)
    assert len(set(iso.NAMES) & set(iso.media.DIGESTS)) == 3
