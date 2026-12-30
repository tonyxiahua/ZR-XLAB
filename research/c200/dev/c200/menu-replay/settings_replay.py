# SPDX-License-Identifier: GPL-2.0-or-later
"""Private observations of the host settings replay, independent of menu text.

No reads of firmware, body resources or guest memory. Inspect the emulator's
local append-only journal at launch. The stderr thread only compares one line
under a short lock. It never waits for the disk or sends a guest command.
"""
import hashlib
import os
import re
import stat
import struct
import threading
import time
from pathlib import Path
from typing import NamedTuple

PREFIX = "Z9_NOR persist "
_HEADER = struct.Struct("<4sIII")


class Journal(NamedTuple):
    digest: str | None
    size: int
    records: int


EMPTY = Journal(None, 0, 0)


def _stamp(s: os.stat_result) -> tuple[int, ...]:
    return s.st_dev, s.st_ino, s.st_size, s.st_mtime_ns, s.st_ctime_ns


def _open(path: str, flags: int) -> int:
    return os.open(path, flags | os.O_NOFOLLOW | os.O_NONBLOCK)


def inventory(path: Path, previous: Journal = EMPTY) -> tuple[Journal, bool]:
    """Count complete operations and compare the preceding boot's input prefix."""
    try:
        before = path.lstat()
    except FileNotFoundError:
        return EMPTY, previous == EMPTY
    if not stat.S_ISREG(before.st_mode) or not before.st_size:
        raise ValueError("Need an absent or complete regular settings journal")
    digest = hashlib.sha256()
    total = operations = 0
    extends = previous == EMPTY
    with open(path, "rb", opener=_open) as stream:
        if _stamp(os.fstat(stream.fileno())) != _stamp(before):
            raise ValueError("Settings changed before inspection")
        while total < before.st_size:
            header = stream.read(_HEADER.size)
            if len(header) != _HEADER.size:
                raise ValueError("Incomplete settings header")
            tag, kind, offset, size = _HEADER.unpack(header)
            if (tag != b"ZNOR" or kind not in (0, 1) or not size or offset + size > 128 << 20
                    or (kind == 0 and (size not in (4096, 32768, 65536) or offset % size))
                    or (kind == 1 and (offset % 4 or size % 4 or offset % 256 + size > 256))):
                raise ValueError("Settings operation disagrees with the save format")
            payload = stream.read(size) if kind else b""
            if kind and len(payload) != size:
                raise ValueError("Incomplete settings data")
            digest.update(header)
            digest.update(payload)
            total += len(header) + len(payload)
            operations += 1
            if total == previous.size and operations == previous.records:
                extends = digest.hexdigest() == previous.digest
        if (total != before.st_size or stream.read(1) or _stamp(os.fstat(stream.fileno())) != _stamp(before)
                or _stamp(path.lstat()) != _stamp(before)):
            raise ValueError("Settings changed during inspection")
    return Journal(digest.hexdigest(), total, operations), extends


class Replay:
    def __init__(self, folder: Path, path: Path, previous: "Replay | None") -> None:
        if "\n" in str(path) or "\r" in str(path):
            raise ValueError("Use a single-line private run path")
        self.folder = folder
        # Keep one immutable summary, never a chain of prior observer objects.
        self.parent = previous.folder.name if previous else None
        self.prior = previous.input if previous else EMPTY
        self.input, self.continues = inventory(path, self.prior)
        if previous is None and self.input != EMPTY:
            raise ValueError("An empty menu root cannot have an initial settings journal")
        self._prefix = f"{PREFIX}{path}: "
        self._reported: int | None = None
        self._lock = threading.Lock()
        self._received = 0
        self._bad = False

    def observe(self, folder: Path, text: str) -> None:
        """Called only for a replay line from the active child process."""
        if folder != self.folder:
            return
        now = time.monotonic_ns()
        reported = None
        if text.startswith(self._prefix):
            body = text[len(self._prefix):]
            if body == "no log, nothing replayed":
                reported = 0
            elif m := re.fullmatch(r"replayed ([1-9][0-9]{0,18}) records", body):
                reported = int(m[1])
        with self._lock:
            if self._received or reported != self.input.records:
                self._bad = True
            else:
                self._reported = reported
                self._received = now

    def receipt(self, folder: Path) -> dict:
        with self._lock:
            if self._bad or folder != self.folder:
                raise RuntimeError("Unexpected or duplicate settings replay notice")
            if not self._received or self._reported is None:
                raise RuntimeError("No settings replay notice from this launch yet")
            return {"state": "replayed" if self.input.records else "absent",
                    "input_bytes": self.input.size, "input_records": self.input.records,
                    "reported_records": self._reported, "received_ns": str(self._received)}

    def link(self, save: dict, saved: Path) -> dict:
        """Require the completed save and the whole next input, not just its tail."""
        written = save.get("nor_bytes_written")
        sections = save.get("nor_sections")
        if (not self.continues or save.get("run_id") != self.parent or not self.parent
                or save.get("restarted_run_id") != self.folder.name or self.parent == self.folder.name
                or save.get("restart") is not True or save.get("format") != "NOR"
                or save.get("state") != "done" or save.get("ok") is not True
                or self.input.records <= self.prior.records or not isinstance(sections, dict)
                or type(written) is not int or written % 4 or not 20 <= written <= self.input.size - self.prior.size
                or save.get("nor_bytes") != self.input.size or inventory(saved)[0] != self.input):
            raise RuntimeError("Save, predecessor and replayed journal do not agree")
        return {"from_run_id": self.parent, "settings_match": True,
                "prior_input_sha256": self.prior.digest, "prior_bytes": self.prior.size,
                "prior_records": self.prior.records, "written_bytes": written,
                # Do not publish section names, offsets or generations.
                "closed_sections": len(sections)}
