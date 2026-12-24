"""Local-only language observation checks. Synthetic rows never authorize a camera."""

import json
from types import SimpleNamespace

import pytest

from dev.c200.d25 import navigation
from dev.c200.five import run
from dev.c200.native import guide, menu, screen, vision
from dev.c200.native import source as s


@pytest.mark.parametrize("code", tuple(guide.TITLES))
def test_exact_matches_across_guide_editions(code):
    model, name, language, version = guide.TITLES[code]
    assert model in screen.LANGS[code].split("+")
    assert screen.selected(version) == "firmware"
    assert screen.version_page(version + "\nC 2.00")
    assert not screen.version_page(version + "\nC 1.11")
    assert screen.selected(version + " update") is None
    assert name and (language is None) == (code == "ja")
    if language:
        assert screen.selected(language) == "language"
        assert screen.selected(language + " reset") is None
        assert not screen.version_page(language + "\nC 2.00")
    assert run.arguments(["--languages", code]).languages == code


def word(text, y, confidence=1):
    return {"text": text, "x": 150, "y": y, "confidence": confidence}


def boxes(*items):
    return "\n".join(
        f"5\t1\t1\t1\t{i}\t1\t150\t{row['y'] - 15}\t150\t30\t{100 * row['confidence']}\t{row['text']}"
        for i, row in enumerate(items)
    )


@pytest.mark.parametrize("code", tuple(guide.TITLES))
def test_language_candidates_do_not_count_editions(code):
    name = guide.TITLES[code][1]
    alt = "de" if code == "en" else "en"
    words = [word("Language", 43), word(name, 127), word(guide.TITLES[alt][1], 222)]
    expected = sorted(["zh-cn" if code == "zh-cn-prc" else code, alt])
    assert guide.candidates(boxes(*words)) == guide.vision_candidates(words) == expected


@pytest.mark.parametrize(
    "rows",
    [
        [word("Language", 110), word("English", 180), word("Español", 300)],
        [word("Language", 45), word("English", 180), word("Español", 180)],
        [
            word("Language", 45),
            word("English", 180),
            word("Español", 180),
            word("Deutsch", 301),
        ],
        [
            word("Language", 45),
            word("English", 180),
            word("Deutsch", 270),
            word("English", 355),
        ],
        [word("Language", 42), word("English", 166), word("English", 222)],
        [word("Language", 45), word("English", 180), word("Deutsch", 300, 0.35)],
        [word("Language", 42), word("简体中文", 167), word("中文(简体)", 245)],
        [word("Language", 45), word("English", 180), word("Deutsch reset", 345)],
        [
            word("Language", 45),
            word("Language", 50),
            word("English", 145),
            word("Deutsch", 270),
        ],
        [word("English", 180), word("Deutsch", 287)],
        [word("Firmware version", 45), word("English", 180), word("Deutsch", 287)],
        [word("Language", 40), word("English", 210), word("Deutsch", 850)],
    ],
)
def test_menu_list_is_not_inferred_from_partial_or_ambiguous_text(rows):
    assert not guide.candidates(boxes(*rows))
    assert not guide.vision_candidates(rows)


def test_independent_engine_results_cannot_be_spliced(monkeypatch):
    first = [word("Language", 40), word("English", 180), word("Deutsch", 260)]
    second = [word("Language", 40), word("English", 180), word("Français", 260)]
    fake = SimpleNamespace(recognize=lambda rgb: second, lang="en")
    frame = SimpleNamespace(rgb=b"unit")
    monkeypatch.setattr(screen, "read_text", lambda *a, **k: boxes(*first))
    assert not navigation.Live.language_choices(fake, frame)
    second.pop()
    first.pop(1)
    assert not navigation.Live.language_choices(fake, frame)


def test_sparse_retry_must_read_complete_list_in_one_pass(monkeypatch):
    top = word("语言(Language)", 47)
    first = word("简体中文", 163)
    last = word("English", 270)
    sample = SimpleNamespace(rgb=b"test")
    io = SimpleNamespace(recognize=lambda rgb: [], lang="zh-cn")
    rows = {6: boxes(top, first), 11: boxes(top, last)}
    monkeypatch.setattr(screen, "read_text", lambda _, lang, mode, **kw: rows[mode])
    assert not navigation.Live.language_choices(io, sample)
    rows[11] = boxes(top, first, last)
    assert navigation.Live.language_choices(io, sample) == ["en", "zh-cn"]


def test_arabic_row_retains_reading_order():
    text = "نسخة البرنامج الثابت"
    row = "\n".join(
        f"5\t1\t1\t1\t1\t{i}\t{650 - 190 * i}\t145\t160\t30\t95\t{t}"
        for i, t in enumerate(text.split())
    )
    assert screen.row_labels(row) == {0: "firmware"}


def test_arabic_setup_label_is_right_aligned_before_the_icon():
    row = "5\t1\t4\t1\t1\t1\t674\t311\t216\t54\t92.4\t(Language)\n"
    tail = "5\t1\t4\t1\t1\t2\t904\t316\t74\t38\t92.9\tاللغة\u200e"
    assert screen.row_labels(row + tail) == {2: "language"}
    assert screen.row_labels(row) == {}
    assert screen.row_labels(row + tail.replace("904", "1001")) == {}
    assert screen.row_labels(tail.replace("اللغة", "Language")) == {}
    assert (
        screen.row_labels(row.replace("674", "300") + tail.replace("اللغة", "محو"))
        == {}
    )
    label = dict(word("اللغة (Language)", 339), x=674)
    assert screen.recognized_rows([label]) == {2: "language"}
    assert not screen.recognized_rows([dict(label, x=1001)])
    assert not screen.recognized_rows([dict(label, text="Language")])


class ProbeIO:
    def __init__(self, fault):
        self.fault = fault
        self.count = 0
        self.seq = 0
        self.at = "row"
        self.keys = []
        self.labels_read = 0
        self.dialog_reads = 0

    def sample(self):
        self.count += 1
        setup = self.at == "row" or self.fault == "no_transition"
        cross = self.fault == "new_pid" and self.dialog_reads
        return screen.Frame(
            "local",
            2 if cross else 1,
            self.seq,
            self.count,
            self.count,
            30 + self.count,
            "list" if setup else None,
            menu.SETUP if setup else None,
            3 if setup else None,
            self.at.encode(),
        )

    def labels(self, frame):
        self.labels_read += 1
        if self.fault == "label_changed" and self.labels_read > 1:
            return {3: "firmware"}
        if self.fault == "wrong_return" and self.dialog_reads:
            return {3: "firmware"}
        return {3: "language"}

    def enabled(self, frame):
        return self.fault != "disabled"

    def press(self, key):
        self.keys.append(key)
        assert key in ("right", "left")
        self.at = "row" if key == "left" else "dialog"
        self.seq += 1
        return self.sample()

    def language_choices(self, frame):
        self.dialog_reads += 1
        if self.fault == "empty":
            return []
        if self.fault == "changed" and self.dialog_reads > 1:
            return ["en", "fr"]
        if self.fault == "unstable":
            self.seq += 1
        return ["de", "en"]


@pytest.mark.parametrize(
    "fault,expected",
    [
        (None, "observed"),
        ("disabled", "disabled"),
        ("changed", "inconclusive"),
        ("empty", "inconclusive"),
        ("label_changed", "stop"),
        ("wrong_return", "stop"),
        ("new_pid", "stop"),
        ("unstable", "stop"),
        ("no_transition", "stop"),
        ("missing_version", "stop"),
    ],
)
def test_language_dialog_requires_a_verified_session_and_a_return(fault, expected):
    io = ProbeIO(fault)
    report = {
        "native_menu_confirmed": True,
        "version_c200_read_twice": fault != "missing_version",
        "language_probe": {"candidate_codes": []},
    }
    walk = navigation.Walk(io, report)
    walk.take(io.sample())
    if expected == "stop":
        with pytest.raises(s.Stop):
            walk.observe_languages()
    else:
        walk.observe_languages()
        assert report["language_probe"]["status"] == expected
    assert report["language_probe"]["candidate_codes"] == (
        ["de", "en"] if expected == "observed" else []
    )
    if not fault:
        assert io.keys == ["right", "left"] and io.dialog_reads == 2
    if fault in ("label_changed", "disabled", "missing_version"):
        assert not io.keys
    if fault in ("empty", "changed", "no_transition", "new_pid", "unstable"):
        assert io.keys == ["right"]


@pytest.mark.parametrize(
    "option",
    ["--public", "--stage-only", "--menu", "--version", "--lab", "--compare-five"],
)
def test_language_check_is_an_explicit_mode(option):
    with pytest.raises(SystemExit):
        run.arguments(["--languages", "de", option])


def test_unavailable_application_cannot_be_reported_as_language_support(
    tmp_path, capsys
):
    assert run.main(["--languages", "ko", "--main-dir", str(tmp_path), "--json"]) == 2
    r = json.loads(capsys.readouterr().out)
    assert not r["process_created"] and not r["native_menu_confirmed"]
    assert r["language_probe"] == {
        "ocr": "ko",
        "status": "not_started",
        "candidate_codes": [],
        "complete_inventory_confirmed": False,
        "persistence_verified": False,
        "change_requested": False,
    }


def test_no_arbitrary_ocr_arguments(tmp_path):
    with pytest.raises(SystemExit):
        run.arguments(["--languages", "unknown"])
    with pytest.raises(s.Stop), vision.worker(tmp_path, language="unknown"):
        pytest.fail("an invalid model was used")


def test_illustration_reuse_and_unsuitable_language_pages(monkeypatch):
    from dev.c200.before import illustrations as art

    assert set(art.atlas.EDITS) == set(guide.TITLES)
    assert (
        len(
            {
                art.panel_id(k, phase)
                for k in guide.TITLES
                for phase in ["initial", "setup"]
            }
        )
        == 13
    )
    assert (
        sum(art.panel_id(k, "initial") == art.INITIAL["en"] for k in guide.TITLES) == 31
    )
    assert sum(art.panel_id(k, "setup") == art.SETUP["en"] for k in guide.TITLES) == 23
    monkeypatch.setattr(screen, "labels", lambda *args: {2: "language"})
    monkeypatch.setattr(navigation.Live, "language_choices", lambda *args: [])
    assert art.measure(b"", "en", lambda _: [])
    monkeypatch.setattr(screen, "labels", lambda *args: {1: "language"})
    with pytest.raises(s.Stop):
        art.measure(b"", "en", lambda _: [])
    monkeypatch.setattr(screen, "labels", lambda *args: {})
    monkeypatch.setattr(navigation.Live, "language_choices", lambda *args: ["de", "en"])
    with pytest.raises(s.Stop):
        art.measure(b"", "en", lambda _: [])


@pytest.mark.parametrize("fault", ("closed", "twice", "bad_label", "timeout"))
def test_fresh_offline_process_only_after_early_eof(tmp_path, monkeypatch, fault):
    import contextlib

    from dev.c200.before import locales

    calls = []

    @contextlib.contextmanager
    def fake(root, *, language):
        assert root.is_dir() and language == "ko" and root not in calls
        calls.append(root)
        yield len(calls)

    def example(i):
        if fault == "bad_label":
            raise s.Stop("wrong")
        if fault == "timeout":
            raise TimeoutError()
        if fault == "twice" or i == 1:
            raise vision.WorkerClosed()
        return i

    monkeypatch.setattr(vision, "worker", fake)
    if fault == "closed":
        assert locales.offline_vision(tmp_path, "ko", example) == 2
    else:
        with pytest.raises(TimeoutError if fault == "timeout" else s.Stop):
            locales.offline_vision(tmp_path, "ko", example)
    assert len(calls) == (2 if fault in ("closed", "twice") else 1)


def test_vision_eof_does_not_complete_a_sample(monkeypatch):
    import os
    import select

    proc = SimpleNamespace(
        stdin=SimpleNamespace(fileno=lambda: 3),
        stdout=SimpleNamespace(fileno=lambda: 4),
    )
    proc.wait = lambda **kwargs: 3
    monkeypatch.setattr(select, "select", lambda *a: ([4], [], []))
    monkeypatch.setattr(os, "read", lambda *a: b"")
    with pytest.raises(vision.WorkerClosed):
        vision.Reader(proc)(bytes(vision.SIZE))
    proc.wait = lambda **kwargs: 4
    with pytest.raises(s.Stop, match="数字预检") as error:
        vision.Reader(proc)(bytes(vision.SIZE))
    assert not isinstance(error.value, vision.WorkerClosed)
