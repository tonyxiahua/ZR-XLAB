"""Keep the verified registration and the subsequent LCD in one QEMU process.

zr-gui reports a connected frontend as 'running' even when guest time has not
started. This guard checks QMP separately. It never reads guest memory.
"""

from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path

from dev.c200.main_source import registration
from dev.c200.native import host, probe
from dev.c200.native import source as s
from dev.c200.resources import board


@dataclass
class Start:
    mapping: object
    folder: Path
    kernel: Path
    banks: tuple
    recheck: Callable[[], None]
    _proc: object = field(init=False, default=None)
    _qmp: object = field(init=False, default=None)
    _entries: dict | None = field(init=False, default=None)
    _running: bool = field(init=False, default=False)

    def _same(self, m, expected):
        s.need(
            m.proc is self._proc
            and m.qmp is self._qmp
            and m.proc is not None
            and m.qmp is not None
            and m.proc.poll() is None
            and m.state == "running"
            and not m.firmware_fault
            and m.qmp.cmd("query-status") == expected,
            "模拟器进程、连接或客体状态发生变化。",
        )

    def release(self, m, report):
        s.need(self._proc is None and m.proc is not None, "启动记录不可重用。")
        self._proc, self._qmp = m.proc, m.qmp
        report["stage"] = "checking_parked_guest"
        status = report["cold_start"] = {
            "paused_verified": False,
            "staged_files_rechecked": False,
            "resume_requested": False,
            "running_confirmed": False,
            "same_process_at_end": False,
        }
        args = m.cmdline
        s.need(
            args.count("-S") == 1
            and host.value(args, "-kernel") == str(self.kernel)
            and host.value(args, "-nic") == "none"
            and "-drive" not in args
            and not m.persist_settings,
            "需要独立、无卡、无网络、暂停的启动配置。",
        )
        self._same(m, probe.PAUSED)
        ppm = m.run_dir / "scanout.ppm"
        self._entries = registration.inspect_paused(
            m.qmp, self.mapping, self.folder, self.kernel, self.banks, ppm
        )
        report["registration"] = self._entries.copy()
        status.update(paused_verified=True, initial_virtual_ns=0, initial_lcd_frames=0)
        report["stage"] = "rechecking_staged_files"
        # File registration proves names and ranges, not their byte content.
        self.recheck()
        status["staged_files_rechecked"] = True
        self._same(m, probe.PAUSED)
        s.need(
            board.elapsed(m.qmp) == m.composed_frames == 0 and not ppm.exists(),
            "暂停期间出现虚拟计时或画面。",
        )
        report["stage"] = "resuming_verified_guest"
        status["resume_requested"] = True
        m.qmp.cmd("cont")
        self._same(m, board.READY)
        self._running = True
        status["running_confirmed"] = True

    def confirm(self, m, report):
        """Require the same connection, process and inventory after observation."""
        s.need(self._running, "未确认执行状态。")
        self._same(m, board.READY)
        s.need(
            registration.inventory(
                m.qmp, self.mapping, self.folder, self.kernel, self.banks
            )
            == self._entries
            == report["registration"]
            and board.elapsed(m.qmp) > 0,
            "观测后的加载清单或计时不符。",
        )
        self._same(m, board.READY)
        self._running = False
        report["cold_start"]["same_process_at_end"] = True
