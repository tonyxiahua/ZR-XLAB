"""Historical MENU timing with live-only, fail-closed LCD checks."""

import json
import re
import time

from dev.c200.native import guide, menu, screen
from dev.c200.native import source as s
from dev.c200.resources import board

from . import language_cycle, profile


def visible(rgb):
    # Same edges and levels as the old UI probe. Not sufficient on their own.
    if len(rgb) != screen.lcd.RGB_SIZE:
        return False
    width = screen.W * 100 * 3
    bright = dark = 0
    for band in (rgb[:width], rgb[-width:]):
        for r, g, b in zip(band[::3], band[1::3], band[2::3]):
            hi, lo = max(r, g, b), min(r, g, b)
            bright += lo >= 160 and hi - lo <= 24
            dark += hi <= 64
            if min(bright, dark) >= 256:
                return True
    return False


def exposure(words):
    bottom = [
        screen.normalize(w["text"])
        for w in words
        if w["confidence"] >= 0.5 and 675 <= w["y"] < 800
    ]
    marks = [
        r"1/[1-9]\d{0,4}",
        r"f(?:--|[1-9]\d?(?:\.\d)?)",
        r"iso(?:auto|\d+)?",
    ]
    return (
        sum(any(re.fullmatch(pattern, line) for line in bottom) for pattern in marks)
        >= 2
    )


def eligible(frame, reader, recognize):
    return (
        frame.focus is frame.tab is frame.row is None
        and visible(frame.rgb)
        and not reader.is_recording(frame.rgb)
        and exposure(recognize(frame.rgb))
    )


def counters(q):
    panel = json.loads(board.get(q, "zr-dsi-state"))
    mcu = json.loads(board.get(q, "zr-mcu-state"))
    scan = json.loads(board.get(q, "engine1548-scanout-state"))
    return {
        "display_on": panel["display_on"],
        "sleep_out": panel["sleep_out"],
        "mcu_tx": mcu["tx_frames"],
        "mcu_rx": mcu["rx_frames"],
        "scan_frames": scan["frames"],
        "nacks": int(board.get(q, profile.NACK + "s")),
        "virtual_ns": board.elapsed(q),
    }


def panel_on(q):
    c = counters(q)
    return (
        c["display_on"] is True
        and c["sleep_out"] is True
        and c["mcu_tx"] > 0
        and c["mcu_rx"] >= 4
        and c["scan_frames"] >= 2
    )


def initial_wait(q):
    """Report a repeated first-link state, without inferring the application's cause."""

    def link():
        row = json.loads(board.get(q, "zr-mcu-state"))
        fields = tuple(row[k] for k in ("rx_frames", "tx_frames", "state", "rx_queued"))
        if row.get("enabled") is not True or not all(type(v) is int for v in fields):
            return None
        return {(2, 0, 2, 1): "receive", (2, 0, 5, 2): "transmit"}.get(fields)

    direction = link()
    if not direction:
        return None
    start = board.elapsed(q)
    deadline = time.monotonic() + 5
    while time.monotonic() < deadline:
        elapsed = board.elapsed(q) - start
        if elapsed < 0 or q.cmd("query-status") != board.READY or link() != direction:
            return None
        if elapsed >= 250_000_000:
            return {"invitation": direction, "elapsed_ns": elapsed}
        time.sleep(0.03)
    return None


class LCDTimeout(s.Stop):
    """A healthy QMP connection reached the full display deadline."""


def until(machine, condition, limit, *, lcd=False):
    end = time.monotonic() + limit
    while not condition():
        s.need(
            machine.proc is not None
            and machine.proc.poll() is None
            and machine.state == "running"
            and machine.qmp.cmd("query-status") == board.READY
            and not machine.firmware_fault,
            "机身控制器没有按时应答。",
        )
        if time.monotonic() >= end:
            if lcd:
                raise LCDTimeout("模拟器仍在运行，等待内屏就绪已超时。")
            raise s.Stop("机身控制器没有按时应答。")
        time.sleep(0.015)


def pulse(machine, key):
    """Only on the timed peer. Require delivery in guest time and release on errors."""
    s.need(
        key in menu.KEYS
        and machine.selector57 == 0
        and not machine.held_keys
        and not machine._key_sent,
        "按键或拨杆状态异常。",
    )
    q = machine.qmp

    def status():
        return json.loads(board.get(q, "zr-mcu-state"))

    def clear():
        state = status()
        return state["rx_queued"] == 0 and state["state"] not in (2, 3, 4)

    until(machine, clear, 5)
    baseline = status()["rx_frames"]
    machine.handle_key(key, "down")
    try:
        until(
            machine,
            lambda: (
                machine._key_sent == {key}
                and status()["rx_frames"] > baseline
                and clear()
            ),
            5,
        )
        start = board.elapsed(q)
        deadline = time.monotonic() + 4
        until(
            machine,
            lambda: (
                board.elapsed(q) - start >= 350_000_000 or time.monotonic() >= deadline
            ),
            4.25,
        )
        held = board.elapsed(q) - start
        before = status()["rx_frames"]
    finally:
        machine.handle_key(key, "up")
    until(
        machine,
        lambda: not machine._key_sent and status()["rx_frames"] > before and clear(),
        5,
    )
    s.need(350_000_000 <= held < 2_000_000_000, "已松开按键，虚拟按住时间未通过核对。")
    return held


class Live(menu.Live):
    def ready(self):
        until(
            self.m,
            lambda: (
                panel_on(self.m.qmp)
                and self.m.composed_frames >= 2
                and self.m.status_dict()["uptime_s"] >= 12
            ),
            130,
            lcd=True,
        )
        return self.sample()

    def press(self, key):
        if self.m.selector57 != 0:
            return super().press(key)
        pulse(self.m, key)
        time.sleep(0.6)
        state = self.m.ai.wait_stable()
        s.need(state.get("stable") and not state.get("recording"), "按键后画面不稳定。")
        return self.sample()

    def settle(self):
        start = board.elapsed(self.m.qmp)
        # _service_step(1.5) is wall time. Only the key hold uses virtual time.
        end = time.monotonic() + 1.5
        until(self.m, lambda: time.monotonic() >= end, 3)
        s.need(board.elapsed(self.m.qmp) > start, "取景画面等待期间虚拟时钟未推进。")
        return self.sample()

    def sample(self):
        frame = super().sample()
        s.need(panel_on(self.m.qmp), "尚未确认内屏开启、扫描与机身控制器双向通信。")
        return frame

    def shooting(self, frame):
        return eligible(frame, self.reader, self.recognize)

    def language_choices(self, frame, *, ordered=False):
        if ordered:
            # A long, mixed-script list has different OCR requirements from a
            # setup label. Keep it independent of the persistent Vision worker.
            return language_cycle.read_page(
                screen.PPM + frame.rgb, self.lang, self.available_models
            )
        # Treat each OCR pass as a complete list. A sparse pass can distinguish
        # mixed-script headings which block segmentation sometimes joins.
        for psm in (6, 11):
            primary = guide.candidates(
                screen.read_text(screen.PPM + frame.rgb, self.lang, psm, boxes=True)
            )
            if primary:
                break
        other = guide.vision_candidates(self.recognize(frame.rgb))
        if primary and other and primary != other:
            return []
        return primary or other


def highlight(frame):
    return frame.menu and (
        (frame.focus == "tabs" and frame.row is None) or frame.listed(frame.tab)
    )


def label_band(frame):
    """Compare the selected label and icon, excluding clocks and right-hand values."""
    s.need(
        frame.listed(menu.SETUP) and len(frame.rgb) == screen.lcd.RGB_SIZE,
        "无法确定设定菜单文字区域。",
    )
    y = 160 + 96 * frame.row
    return b"".join(
        frame.rgb[(screen.W * i + 125) * 3 : (screen.W * i + 795) * 3]
        for i in range(y - 38, y + 38)
    )


class Walk(menu.Walk):
    def note(self, key):
        # Anonymous, same-session observations. Never store text, PID or pixels.
        self.report.setdefault("key_trace", []).append(
            {
                "button": key,
                "tab": self.cur.tab,
                "row": self.cur.row,
                "focus": self.cur.focus,
                "scan_frames": self.cur.ticks,
                "composed_frames": self.cur.count,
            }
        )

    def press(self, key):
        super().press(key)
        self.note(key)

    def tab_direction(self, here, target):
        return "down" if here < target else "up"

    def open_menu(self):
        self.report.update(stage="opening_menu", menu_attempts=0)
        if not highlight(self.cur):
            self.take(self.io.settle())
        while not highlight(self.cur):
            s.need(time.monotonic() < self.end, "等待菜单高亮超时。")
            old = self.cur
            s.need(
                old.focus is old.tab is old.row is None and self.io.shooting(old),
                "无法确认取景画面，停止按键。",
            )
            # Recheck after OCR so that a late response cannot be toggled closed.
            self.take(self.io.sample())
            if highlight(self.cur):
                screen.continuity(old, self.cur, change=True)
                break
            s.need(self.report["menu_attempts"] < 6, "六次以内未见有效菜单高亮。")
            s.need(
                self.cur.rgb == old.rgb
                and self.cur.seq == old.seq
                and self.cur.focus is self.cur.tab is self.cur.row is None,
                "等待期间画面改变或高亮不明。",
            )
            self.steps += 1
            self.report["menu_attempts"] += 1
            nxt = self.io.press("menu")
            # A missed MENU may leave the identical LCD image in the same
            # session. The scan and composition counters must still advance.
            self.take(nxt, key="menu" if highlight(nxt) else None)
            self.note("menu")
        self.report["menu_highlight_seen"] = True

    def stable_row(self):
        """Two consecutive scans of the same highlighted row. Never log pixels."""
        prior = self.cur
        s.need(prior.listed(menu.SETUP), "未看见设定列表高亮。")
        self.take(self.io.sample())
        s.need(
            self.cur.listed(menu.SETUP)
            and self.cur.row == prior.row
            and self.cur.seq == prior.seq
            and self.cur.rgb == prior.rgb,
            "两次读取之间设定列表发生变化。",
        )
        self.report.setdefault("menu_samples", []).append(
            {
                "row": self.cur.row,
                "scans": [prior.ticks, self.cur.ticks],
                "compositions": [prior.count, self.cur.count],
            }
        )
        return self.cur

    def row_trip(self):
        """An earlier milestone than OCR of the version dialog. Do not enter any row."""
        self.setup()
        self.report["stage"] = "setup_anchor"
        start = self.stable_row()
        # Stay away from the bottom scroll boundary when the last row is selected.
        key, reverse, distance = (
            ("down", "up", 1) if start.row < 6 else ("up", "down", -1)
        )
        self.report["stage"] = "setup_neighbor"
        self.press(key)
        adjacent = self.stable_row()
        s.need(adjacent.row == start.row + distance, "高亮未移动到相邻行。")
        self.report["stage"] = "setup_return"
        self.press(reverse)
        back = self.stable_row()
        s.need(
            back.row == start.row and label_band(back) == label_band(start),
            "未能确认返回设定列表原行和原标签。",
        )
        self.report["same_return_image"] = back.rgb == start.rgb
        self.report["stage"] = "setup_round_trip"

    def survey_languages(self):
        """Use one uninterrupted LCD session for all three observations."""
        self.row_trip()
        self.version_from_setup()
        # Two mixed-script readings per highlight can take several seconds.
        # Retain the global key limit and the shorter startup/version deadline.
        s.need(time.monotonic() < self.end, "版本核对超时。")
        self.end = time.monotonic() + 600
        self.observe_languages()

    def language_view(self):
        """Read each screen twice while the same highlighted row remains live."""
        readings = []
        for _ in range(2):
            before = self.cur
            if (
                before.focus == "list"
                or type(before.row) is not int
                or not 0 <= before.row <= 6
                or not self.io.enabled(before)
            ):
                return None
            rows = self.io.language_choices(before, ordered=True)
            view = language_cycle.View(tuple(rows), before.row)
            self.take(self.io.sample())
            s.need(
                (before.seq, before.rgb, before.focus, before.tab, before.row)
                == (
                    self.cur.seq,
                    self.cur.rgb,
                    self.cur.focus,
                    self.cur.tab,
                    self.cur.row,
                ),
                "语言列表读取期间高亮或画面改变。",
            )
            if not view.valid():
                return None
            readings.append(view)
        return readings[0] if readings[0] == readings[1] else None

    def first_page(self):
        readings = []
        for _ in range(2):
            first = self.cur
            readings.append(self.io.language_choices(first))
            self.take(self.io.sample())
            s.need(
                first.seq == self.cur.seq and first.rgb == self.cur.rgb,
                "语言页读取期间发生变化。",
            )
        return readings[0] if readings[0] == readings[1] else []

    def observe_languages(self):
        """Inspect the list, without selecting or changing a value."""
        s.need(
            self.report.get("native_menu_confirmed") is True
            and self.report.get("version_c200_read_twice") is True
            and self.cur.listed(menu.SETUP),
            "缺少同一进程的版本页与返回记录。",
        )
        probe = self.report["language_probe"]
        cycle = probe.get("scan_cycle") is True
        if cycle:
            s.need(
                len(self.report.get("menu_samples", ())) == 3
                and "same_return_image" in self.report,
                "缺少设定菜单相邻行往返记录。",
            )
        probe["status"] = "searching"
        if not self.find("language", direction="up", limit=36):
            probe["status"] = "not_observed"
            return
        anchor = self.cur
        # Re-read the highlight before sending Right. rows() clears authorization.
        s.need(
            self.rows().get(anchor.row) == "language"
            and self.cur.listed(menu.SETUP)
            and self.cur.row == anchor.row,
            "未确认语言所在行。",
        )
        if not self.io.enabled(self.cur):
            probe["status"] = "disabled"
            return
        probe["status"] = "opening"
        self.authorized = "language"
        self.press("right")
        s.need(not self.cur.listed(menu.SETUP), "仍在设定列表。")
        probe["status"] = "inconclusive"
        codes = (
            language_cycle.inspect(self.language_view, lambda: self.press("down"))
            if cycle
            else self.first_page()
        )
        if not codes:
            return
        self.press("left")
        s.need(
            self.cur.listed(menu.SETUP)
            and self.cur.row == anchor.row
            and (not cycle or label_band(self.cur) == label_band(anchor))
            and self.rows().get(anchor.row) == "language",
            "未能确认返回语言行。",
        )
        if cycle:
            probe["cycle_returned"] = True
        probe.update(status="observed", candidate_codes=codes)

    def back_to(self, target, prior):
        self.report["matches_recorded_keys"] = (
            tuple(v["button"] for v in self.report.get("key_trace", []))
            == profile.TRACE
        )
        # No extra MENU in a dialog, including during the return check.
        self.press("left")
        s.need(
            self.cur.listed(menu.TARGETS[target])
            and self.cur.row == prior.row
            and self.rows().get(prior.row) == target,
            "未确认返回固件版本原行。",
        )
