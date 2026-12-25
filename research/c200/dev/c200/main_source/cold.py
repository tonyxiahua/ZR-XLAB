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
    _report: dict | None = field(init=False, default=None, repr=False)
    _status: dict | None = field(init=False, default=None, repr=False)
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
        self._proc, self._qmp, self._report = m.proc, m.qmp, report
        report["final_inputs_rechecked"] = False
        report["stage"] = "checking_parked_guest"
        status = self._status = report["cold_start"] = {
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
        """Bind the final observation to the same report, process and staged bytes."""
        s.need(self._running, "未确认执行状态。")
        self._running = False
        original = self._report
        accepted = False
        try:
            s.need(
                report is original and report.get("cold_start") is self._status,
                "观测回执不属于本次启动。",
            )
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
            # The monitor does not report file digests. Repeat the staging check
            # on disk while this very process and connection are still live.
            self.recheck()
            self._same(m, board.READY)
            report["final_inputs_rechecked"] = True
            self._status["same_process_at_end"] = True
            accepted = True
        finally:
            if not accepted:
                self._status["same_process_at_end"] = False
                original.update(
                    native_menu_confirmed=False,
                    responsive_menu_confirmed=False,
                    final_inputs_rechecked=False,
                )
                for key in (
                    "version_c200_read_twice",
                    "matches_prior_note",
                    "version_observations",
                ):
                    original.pop(key, None)
                probe_state = original.get("language_probe")
                if probe_state and probe_state.get("status") == "observed":
                    probe_state.update(status="inconclusive", candidate_codes=[])
                    if probe_state.get("scan_cycle"):
                        probe_state["cycle_returned"] = False
