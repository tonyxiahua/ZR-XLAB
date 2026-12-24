"""Host-only tests. No image, firmware or live process is supplied to the observer."""

import json
from types import SimpleNamespace

import pytest

from dev.c200.d25 import language_cycle as cycle
from dev.c200.d25 import navigation
from dev.c200.five import run
from dev.c200.native import guide, menu, screen
from dev.c200.native import source as s


def line(text, y, confidence=1.0):
    return {"text": text, "x": 125, "y": y, "confidence": confidence}


def tsv(lines):
    return "\n".join(
        f"5\t1\t1\t1\t{i}\t1\t125\t{w['y'] - 10}\t112\t20\t{w['confidence'] * 100}\t{w['text']}"
        for i, w in enumerate(lines)
    )


HEADER = line("Language", 48)
CONTENT = [line("简体中文", 144), line("Deutsch", 240), line("English", 336)]


@pytest.mark.parametrize(
    "words",
    [
        [HEADER, *CONTENT],
        [*reversed(CONTENT), HEADER],
        [HEADER, dict(CONTENT[0], text="中文(简体)"), *CONTENT[1:]],
    ],
)
def test_read_physical_order_and_normalize_aliases(words):
    assert guide.grid(guide.box_rows(tsv(words))) == ("zh-cn", "de", "en")


@pytest.mark.parametrize(
    "words",
    [
        CONTENT,
        [HEADER, HEADER, *CONTENT],
        [HEADER, *CONTENT, line("?", 430)],
        [HEADER, *CONTENT, line("日本語", 430, 0.59)],
        [HEADER, *CONTENT, line("中文(简体)", 430)],
        [HEADER, *CONTENT, line("日本語", 336)],
        [HEADER, *CONTENT, line("Français", 390)],
        [HEADER, *CONTENT, line("日本語", 705)],
        [HEADER, CONTENT[0], CONTENT[2]],
        [HEADER, *CONTENT[1:]],
        [HEADER, *CONTENT, line("日本語", 799)],
    ],
)
def test_ambiguous_layout_has_no_ordered_result(words, monkeypatch):
    monkeypatch.setattr(screen, "read_text", lambda *args, **kwargs: tsv(words))
    assert not cycle.read_page(b"unit", "en", ())


def test_both_ocr_segmentations_have_to_agree(monkeypatch):
    a = [HEADER, *CONTENT]
    b = [HEADER, line("Deutsch", 144), line("简体中文", 240), CONTENT[2]]
    passes = {6: tsv(a), 11: tsv(b)}
    monkeypatch.setattr(screen, "read_text", lambda _, lang, psm, **kw: passes[psm])
    io = SimpleNamespace(available_models=(), lang="en")
    sample = SimpleNamespace(rgb=b"unit")
    assert not navigation.Live.language_choices(io, sample, ordered=True)
    passes[11] = ""
    assert not navigation.Live.language_choices(io, sample, ordered=True)
    passes[11] = tsv(a)
    assert navigation.Live.language_choices(io, sample, ordered=True) == [
        "zh-cn",
        "de",
        "en",
    ]


@pytest.mark.parametrize(
    "fault",
    [
        None,
        "wrong_model",
        "partial",
        "header",
        "conflict",
        "unread",
        "gap",
        "low",
        "single",
    ],
)
def test_mixed_script_models_cannot_fill_an_unverified_grid(monkeypatch, fault):
    page = [HEADER, CONTENT[0], line("?", 240), CONTENT[2]]
    complete = [HEADER, *CONTENT]
    recognized = []

    def read(ppm, lang, mode, *, boxes, single_model=False):
        assert ppm == b"one frame" and boxes
        if not single_model:
            if fault == "header":
                return tsv([line("Other", 48), *page[1:]])
            if fault == "single" and mode == 11:
                return tsv(complete)
            return tsv(page)
        recognized.append(lang)
        if fault == "conflict" and lang == "fr":
            return tsv([HEADER, CONTENT[0], line("Français", 240), CONTENT[2]])
        if lang == "de":
            if fault == "partial":
                return tsv(complete[:-1])
            if fault == "gap":
                return tsv([HEADER, CONTENT[0], line("Deutsch", 144), CONTENT[2]])
            if fault == "low":
                return tsv([HEADER, CONTENT[0], line("Deutsch", 240, 0.4), CONTENT[2]])
            if fault in {"unread", "single"}:
                return tsv(page)
        return tsv(complete)

    monkeypatch.setattr(screen, "read_text", read)
    models = {"fra"} if fault == "wrong_model" else {"fra", "deu"}
    got = cycle.read_page(b"one frame", "auto", models)
    assert got == ([] if fault else ["zh-cn", "de", "en"])
    if fault == "header":
        assert not recognized


def run_views(views):
    steps = []
    result = cycle.inspect(iter(views).__next__, lambda: steps.append("down"))
    return result, len(steps)


def test_every_menu_length_starting_item_and_window_position():
    # An arbitrary host vocabulary exercises limits. It says nothing about the
    # number of real options, their ordering, or their reachability on a camera.
    for length in range(2, len(cycle.KNOWN) + 1):
        choices = sorted(cycle.KNOWN)[:length]
        size = min(7, length)
        for initial in range(length):
            for top in range(
                max(0, initial - size + 1), min(initial, length - size) + 1
            ):
                views = []
                for move in range(length + 1):
                    index = (initial + move) % length
                    if index == 0:
                        top = 0
                    top = max(top, index + 1 - size)
                    views.append(
                        cycle.View(tuple(choices[top : top + size]), index - top)
                    )
                assert run_views(views) == (choices, length)


A = ("de", "fr", "en")
B = ("fr", "en", "ko")
V = cycle.View


@pytest.mark.parametrize(
    "views",
    [
        [None],
        [V(A, False)],
        [V(A, 3)],
        [V(("en",), 0)],
        [V(("en", "en"), 0)],
        [V(("en", "xx"), 0)],
        [V(A, 0), None],
        [V(A, 0), V(A, 0)],
        [V(A, 0), V(A, 2)],
        [V(A, 1), V(A, 0)],
        [V(A, 1), V(A, 1)],
        [V(A, 1), V(B, 2)],
        [V(A, 0), V(A[:2], 1)],
        [V(A, 0), V(A, 1), V(A, 2), V(A, 2)],
        [V(A, 0), V(A, 1), V(A, 2), V(("de", "fr", "ko"), 0)],
        [V(A, 0), V(A, 1), V(A, 2), V(B, 2), V(B, 0)],
        [V(A, 2), V(("en", "es", "it"), 0)],
        [V(A, 1), V(("fr", "ko", "zh-tw"), 1)],
    ],
)
def test_invalid_views_stop_without_an_extra_key(views):
    assert run_views(views) == ([], len(views) - 1)


class Session:
    def __init__(self, fault):
        self.fault = fault
        self.keys = []
        self.state = "tab"
        self.samples = self.starts = self.reads = self.versions = 0
        self.script = iter(
            [
                ("right", "start"),
                ("down", "neighbor"),
                ("up", "start"),
                ("right", "version"),
                ("left", "start"),
                ("up", "anchor"),
                ("right", "choices1"),
                ("down", "choices2"),
                ("down", "choices0"),
                ("down", "choices1"),
                ("left", "anchor"),
            ]
        )

    def ready(self):
        self.starts += 1
        return self.sample()

    def sample(self):
        self.samples += 1
        pid = 34 if self.fault == "cross" and self.reads else 33
        seq = len(self.keys)
        focus, tab, row = {
            "tab": ("tabs", menu.SETUP, None),
            "start": ("list", menu.SETUP, 2),
            "neighbor": ("list", menu.SETUP, 3),
            "version": (None, None, None),
            "anchor": ("list", menu.SETUP, 1),
            "choices0": (None, None, 0),
            "choices1": ("tabs", 1, 1),
            "choices2": (None, None, 2),
        }[self.state]
        if self.reads and self.fault == "drift":
            seq += 1
        if self.fault == "lost" and self.state == "choices2":
            row = None
        if self.fault == "wrong_tab" and self.state == "choices1":
            focus, tab = "list", menu.VIDEO
        rgb = bytes([ord(self.state[-1])])
        if focus == "list":
            if self.fault == "return_pixels" and self.reads:
                rgb = b"?"
            rgb *= screen.lcd.RGB_SIZE
        return screen.Frame(
            "test",
            pid,
            seq,
            self.samples,
            self.samples,
            90 + self.samples,
            focus,
            tab,
            row,
            rgb,
        )

    def labels(self, frame):
        if self.fault == "return_text" and self.reads:
            return {1: "firmware"}
        return {2: "firmware", 1: "language"}

    def enabled(self, frame):
        return not (self.fault == "disabled" and self.state == "choices1")

    def page(self, frame):
        self.versions += 1
        return self.fault != "version" or self.versions == 1, []

    def language_choices(self, frame, *, ordered):
        assert ordered and self.versions == 2
        self.reads += 1
        return list(B if self.fault == "disagree" and self.reads == 2 else A)

    def press(self, key):
        expected, self.state = next(self.script)
        assert expected == key and key in menu.KEYS
        self.keys.append(key)
        return self.sample()


@pytest.mark.parametrize(
    "fault,outcome,last_key",
    [
        (None, "observed", "left"),
        ("version", "stop", "right"),
        ("lost", "inconclusive", "down"),
        ("disabled", "inconclusive", "right"),
        ("disagree", "inconclusive", "right"),
        ("wrong_tab", "inconclusive", "right"),
        ("drift", "stop", "right"),
        ("cross", "stop", "right"),
        ("return_pixels", "stop", "left"),
        ("return_text", "stop", "left"),
    ],
)
def test_closed_loop_needs_one_live_session_and_actual_return(fault, outcome, last_key):
    io = Session(fault)
    probe = {"scan_cycle": True, "candidate_codes": [], "cycle_returned": False}
    report = {"language_probe": probe}
    walk = navigation.Walk(io, report)
    if outcome == "stop":
        with pytest.raises(s.Stop):
            walk.survey_languages()
    else:
        walk.survey_languages()
        assert probe["status"] == outcome
    assert io.starts == 1 and io.keys[-1] == last_key
    assert [x["row"] for x in report["menu_samples"]] == [2, 3, 2]
    assert probe["cycle_returned"] is (not fault)
    assert probe["candidate_codes"] == ([] if fault else list(A))
    if not fault:
        assert io.reads == 8 and io.versions == 2 and not list(io.script)
        assert report["version_c200_read_twice"] and report["native_menu_confirmed"]
        assert all(key in {"up", "down", "right", "left"} for key in io.keys)
    if fault == "version":
        assert not io.reads and len(io.keys) == 4


def test_missing_application_never_opens_a_survey(tmp_path, capsys):
    argv = ["--survey-languages", "--main-dir", str(tmp_path), "--json"]
    assert run.main(argv) == 2
    report = json.loads(capsys.readouterr().out)
    assert not report["process_created"] and not report["native_menu_confirmed"]
    assert report["language_probe"] == {
        "ocr": "auto",
        "status": "not_started",
        "candidate_codes": [],
        "change_requested": False,
        "persistence_verified": False,
        "complete_inventory_confirmed": False,
        "scan_cycle": True,
        "cycle_returned": False,
    }


@pytest.mark.parametrize(
    "other", ["--languages", "--compare-five", "--menu", "--lab", "--check"]
)
def test_survey_is_a_separate_mode(other):
    with pytest.raises(SystemExit):
        run.arguments(["--survey-languages", "zh-cn", other])


def test_teardown_error_withdraws_candidates(monkeypatch, capsys):
    def late_failure(args, report):
        report["language_probe"].update(
            status="observed", candidate_codes=["en", "de"], cycle_returned=True
        )
        raise s.Stop("test")

    monkeypatch.setattr(run.live, "camera", late_failure)
    assert run.main(["--survey-languages", "de", "--json"]) == 1
    report = json.loads(capsys.readouterr().out)
    assert not report["native_menu_confirmed"]
    probe = report["language_probe"]
    assert probe["status"] == "inconclusive" and not probe["candidate_codes"]
    assert not probe["cycle_returned"]


@pytest.mark.parametrize(
    "edition,cells,expected",
    [
        ("tr", ["[ Saat dilimi ve tarih ]", "[ Dil ]"], 102),
        ("ja", ["［ユーザーセッティングの管理］", "［タイムゾーンと日時］"], None),
        ("en", ["[Language]", "[ Language ]"], "stop"),
        ("ja", ["[言語]"], "stop"),
        ("de", ["[Language]"], "stop"),
        ("zh-cn", ["[ 语言 (Language) ]"], 101),
        ("ar", ["[ \u202bاللغة (Language)\u202c ]"], 101),
    ],
)
def test_save_table_uses_exact_localized_cells(edition, cells, expected):
    from dev.c200.before import locales

    body = "<tr><td>option</td></tr>" * 100
    body += "".join(f"<tr><td>{cell}</td></tr>" for cell in cells)
    doc = f"<main><table><tbody>{body}</tbody></table></main>"
    if expected == "stop":
        with pytest.raises(s.Stop):
            locales.saved_rows(doc, edition)
    else:
        assert locales.saved_rows(doc, edition) == (100 + len(cells), expected)


def test_optional_guide_fetch_is_strictly_scoped():
    from dev import zr_guide_sources as guides

    route = "zr/tr/09-06-33.html"
    assert route not in guides.sources()
    assert guides.url(route) == guides.BASE + route
    assert len(guides.SAVE_PAGES) == len(guide.TITLES)
    for key in ("zr/../09-06-33.html", "zr/en/09-06-00.html", route + "?test"):
        with pytest.raises(ValueError):
            guides.url(key)
