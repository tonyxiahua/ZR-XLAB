# SPDX-License-Identifier: GPL-2.0-or-later
"""Read-only diagnostics for a manual ZR menu button comparison.

The server calls observe after a key state change. Clock samples follow the
existing QMP commands, so a delta estimates simulator time between reports.
There are no extra commands, delays, guest reads, filenames or event logs.
"""

from typing import NamedTuple

_KEYS = frozenset({"i", "menu"})


class _Sample(NamedTuple):
    route: str
    state: str
    start_ns: int | None
    end_ns: int | None
    mixed: bool


def _time(value: object) -> int | None:
    return value if type(value) is int and 0 <= value < 1 << 64 else None


class MenuAccess:
    """One writer in the key worker, immutable snapshots for status readers."""

    def __init__(self) -> None:
        self._last: _Sample | None = None

    def observe(self, sent: frozenset[str], target: frozenset[str],
                clock: int | None, delivered: bool) -> None:
        before = sent & _KEYS
        after = target & _KEYS
        if before == after:
            return
        old = self._last
        keys = before | after
        if len(keys) != 1:
            self._last = _Sample("both", "uncertain", None, None, True)
            return
        key = next(iter(keys))
        mixed = old is not None and (old.mixed or old.route != key)
        time = _time(clock)
        if not delivered:
            self._last = _Sample(key, "uncertain", None, None, mixed)
        elif after:
            self._last = _Sample(key, "held", time, None, mixed)
        elif old and old.route == key and old.state == "held":
            self._last = _Sample(key, "released", old.start_ns, time, mixed)
        else:
            self._last = _Sample(key, "uncertain", None, None, mixed)

    def status(self, timer: object) -> dict | None:
        s = self._last
        return self._view(s, timer) if s is not None else None

    @staticmethod
    def _view(s: _Sample, timer: object) -> dict:
        end = _time(timer) if s.state == "held" else s.end_ns
        ms = None
        if s.start_ns is not None and end is not None and end >= s.start_ns:
            ms = (end - s.start_ns) // 1_000_000
        return {"route": s.route, "state": s.state, "guest_ms": ms, "mixed": s.mixed}

    @staticmethod
    def checkpoint(machine) -> tuple["MenuAccess", object] | None:
        """Take a token without waiting for a key change or reading the guest."""
        if not machine._key_cv.acquire(blocking=False):
            return None
        try:
            tracker = getattr(machine, "_menu_access", None)
            if (not isinstance(tracker, MenuAccess) or machine._key_active
                    or machine._key_queue or machine._key_error):
                return None
            return tracker, tracker._last
        finally:
            machine._key_cv.release()

    @staticmethod
    def receipt(machine, start: tuple["MenuAccess", object] | None) -> dict:
        """Only report the prior contact if it spans both display reads.

        Retain the old sample itself, not its id. Identical timing values
        from a subsequent press must never compare as the same transition.
        """
        end = MenuAccess.checkpoint(machine)
        if (start is None or end is None or start[0] is not end[0]
                or start[1] is not end[1]):
            return {"stable": False, "last": None}
        last = start[1]
        if not isinstance(last, _Sample):
            return {"stable": True, "last": None}
        # No elapsed estimate for a held key in a private frame receipt.
        return {"stable": True, "last": MenuAccess._view(last, None)}
