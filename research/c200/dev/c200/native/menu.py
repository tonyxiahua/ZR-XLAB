"""Conservative, closed-loop menu observation. No selectors, setters, OK, REC or shutter."""

import sys
import time

from . import screen
from . import source as s

SETUP, VIDEO = 4, 1
KEYS = frozenset(("menu", "left", "up", "down", "right"))
TARGETS = {
    "firmware": SETUP,
    "language": SETUP,
    "file_type": VIDEO,
    "frame_size": VIDEO,
}


class Live:
    def __init__(self, machine, lang, recognize):
        self.m = machine
        self.lang = lang
        self.recognize = recognize
        self.reader = sys.modules["ai_control"]

    def ready(self):
        self.m.ai.ready(timeout=100)
        # ready() only waits 12 s, while the stock real-time profile can
        # take ~24 s. Do not try a key during the startup transition.
        while self.m.status_dict()["uptime_s"] < 30:
            s.need(
                self.m.proc
                and self.m.proc.poll() is None
                and self.m.state == "running"
                and not self.m.firmware_fault,
                "相机进程在等待期间停止。",
            )
            time.sleep(0.2)
        return self.sample()

    def sample(self):
        return screen.sample(self.m, self.reader)

    def press(self, key):
        s.need(key in KEYS, "按键不在允许范围。")
        response = self.m.ai.press(key)
        s.need(
            response.get("stable") and not response.get("recording"),
            "按键后菜单未稳定。",
        )
        return self.sample()

    def labels(self, frame):
        return screen.labels(frame.rgb, self.lang, self.recognize(frame.rgb))

    def page(self, frame):
        return screen.page(frame.rgb, self.lang, self.recognize(frame.rgb))

    def file_choice(self, frame):
        return screen.h265_option(self.recognize(frame.rgb))

    def enabled(self, frame):
        if type(frame.row) is not int or not 0 <= frame.row <= 6:
            return False
        y = 144 + 96 * frame.row
        return (
            sum(
                c[0] > 220 and self.reader._menu_like(c)
                for c in (
                    self.reader._px(frame.rgb, x, y) for x in range(1170, 1190, 2)
                )
            )
            >= 8
        )


class Walk:
    def __init__(self, io, report):
        self.io, self.report = io, report
        self.end = time.monotonic() + 360
        self.cur = None
        self.steps = 0
        self.authorized = None

    def take(self, nxt, *, key=None):
        if self.cur:
            screen.continuity(self.cur, nxt, change=key is not None)
        self.cur = nxt
        self.authorized = None
        self.report["navigation_steps"] = self.steps

    def press(self, key):
        s.need(
            key in KEYS and self.steps < 110 and time.monotonic() < self.end,
            "导航达到限制，停止操作。",
        )
        if key == "right":
            if self.authorized == "enter_tab":
                s.need(
                    self.cur.menu
                    and self.cur.focus == "tabs"
                    and self.cur.tab in (VIDEO, SETUP)
                    and self.cur.row is None,
                    "不是目标菜单标签。",
                )
            else:
                if self.authorized != "h265_10":
                    s.need(
                        self.authorized in TARGETS
                        and self.cur.listed(TARGETS[self.authorized]),
                        "未在高亮行确认菜单名称。",
                    )
                s.need(self.io.enabled(self.cur), "该菜单项不可用或未高亮。")
        self.steps += 1
        self.take(self.io.press(key), key=key)

    def rows(self):
        first = self.cur
        labels = self.io.labels(first)
        self.take(self.io.sample())
        s.need(
            first.seq == self.cur.seq and first.rgb == self.cur.rgb,
            "文字识别期间菜单改变。",
        )
        return labels

    def tab_direction(self, here, target):
        return "down" if (target - here) % 7 <= 3 else "up"

    def select_tab(self, target):
        s.need(target in (SETUP, VIDEO) and self.cur.menu, "没有稳定的原生菜单。")
        if self.cur.focus == "list":
            self.press("left")
        for _ in range(7):
            here = self.cur
            s.need(
                here.menu and here.focus == "tabs" and here.row is None,
                "无法确认焦点位于菜单标签。",
            )
            if here.tab == target:
                self.authorized = "enter_tab"
                self.press("right")
                s.need(self.cur.listed(target), "未进入指定菜单列表。")
                return
            self.press(self.tab_direction(here.tab, target))
        raise s.Stop("未找到目标菜单标签。")

    def find(self, target, *, direction="up", limit=8):
        tab = TARGETS[target]
        for step in range(limit + 1):
            s.need(self.cur.listed(tab), "离开目标菜单，停止寻找。")
            labels = self.rows()
            hits = [i for i, v in labels.items() if v == target]
            s.need(len(hits) <= 1, "菜单文字存在歧义。")
            if hits == [self.cur.row]:
                self.authorized = target
                return True
            if step == limit:
                return False
            move = (
                direction if not hits else ("down" if hits[0] > self.cur.row else "up")
            )
            self.press(move)
        return False

    def back_to(self, target, prior):
        self.press("left")
        if not self.cur.menu:
            # Some dialogs dismiss to live view. A single MENU is safe, never OK.
            self.press("menu")
        s.need(
            self.cur.listed(TARGETS[target])
            and self.cur.row == prior.row
            and self.rows().get(prior.row) == target,
            "未能回到此前的菜单行。",
        )

    def open_menu(self):
        if not self.cur.menu:
            self.press("menu")

    def setup(self):
        self.report["stage"] = "waiting_for_lcd"
        self.take(self.io.ready())
        self.report["guest_started"] = True
        self.report["live_lcd"] = True
        self.open_menu()
        self.report["stage"] = "setup"
        self.select_tab(SETUP)
        self.report["menu_responded"] = True

    def version(self):
        self.setup()
        self.version_from_setup()

    def version_from_setup(self):
        s.need(self.cur is not None and self.cur.listed(SETUP), "尚未进入设定列表。")
        self.report["stage"] = "firmware_row"
        s.need(self.find("firmware"), "未读到高亮的固件版本行。")
        anchor = self.cur
        self.press("right")
        self.report["stage"] = "version_page"
        observations = []
        for _ in range(2):
            s.need(not self.cur.listed(SETUP), "仍处于设定列表。")
            frame = self.cur
            ok, _ = self.io.page(frame)
            s.need(ok, "同一画面未确认版本标题和 C 2.00。")
            self.take(self.io.sample())
            s.need(
                frame.rgb == self.cur.rgb and frame.seq == self.cur.seq,
                "版本页在读取期间变化。",
            )
            # Frame.ticks is the scanout frame counter returned by camera_clock.
            # Keep no screenshot, OCR text, PID, path or device identifier.
            observations.append(
                {
                    "scan_frames": [frame.ticks, self.cur.ticks],
                    "composed_frames": [frame.count, self.cur.count],
                    "heading_and_c200": True,
                }
            )
        self.report["version_c200_read_twice"] = True
        self.report["matches_prior_note"] = (
            s.sha(screen.PPM + self.cur.rgb) == screen.PRIOR
        )
        self.report["stage"] = "return"
        self.back_to("firmware", anchor)
        self.report["version_observations"] = observations
        self.report["native_menu_confirmed"] = True
        self.report["stage"] = "native_menu"

    def file_choice(self):
        frame = self.cur
        status = self.io.file_choice(frame)
        self.take(self.io.sample())
        s.need(
            frame.seq == self.cur.seq and frame.rgb == self.cur.rgb,
            "读取时文件类型列表已变化。",
        )
        return status

    def inspect_page(self):
        frame = self.cur
        _, hints = self.io.page(frame)
        self.take(self.io.sample())
        s.need(
            frame.seq == self.cur.seq and frame.rgb == self.cur.rgb,
            "读取子菜单时页面发生变化。",
        )
        return hints

    def tone(self):
        # Highlight, then right as documented for H.265 10-bit. Never
        # commit a file type or tone, and never treat H.265 8-bit as 10-bit.
        for _ in range(8):
            valid, index = self.file_choice()
            row = self.cur.row
            if not valid or type(row) is not int or not 0 <= row <= 6:
                return {"status": "list_not_identified"}
            if index is None or index != row:
                self.press("up" if index is not None and index < row else "down")
                continue
            if not self.io.enabled(self.cur):
                return {"status": "not_selectable"}
            self.authorized = "h265_10"
            self.press("right")
            hints = self.inspect_page()
            self.press("left")
            valid, index = self.file_choice()
            s.need(
                valid and index is not None and self.cur.row == index,
                "未返回 H.265 10 位所在行。",
            )
            return {"status": "page_candidate", "hints": hints}
        return {"status": "not_observed"}

    def survey(self):
        s.need(self.report.get("native_menu_confirmed"), "尚未完成原生菜单验收。")
        self.report["stage"] = "survey"
        candidates = self.report["candidate_labels"] = {}
        for name in ("language", "file_type", "frame_size"):
            if name == "file_type":
                self.select_tab(VIDEO)
            if not self.find(name, direction="down", limit=12):
                candidates[name] = {"status": "not_observed"}
                continue
            if not self.io.enabled(self.cur):
                candidates[name] = {"status": "not_selectable"}
                continue
            anchor = self.cur
            self.press("right")
            s.need(not self.cur.listed(TARGETS[name]), "未确认子菜单，停止操作。")
            hints = self.inspect_page()
            candidates[name] = {"status": "page_candidate", "hints": hints}
            if name == "file_type":
                candidates["h265_10_tone"] = self.tone()
            self.back_to(name, anchor)
        self.report["stage"] = "survey_complete"
