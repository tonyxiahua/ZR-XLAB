"""Exercise the real zr-gui process lifecycle with a pinned, non-Nikon test program."""

import time

from dev.c200.d25 import navigation, profile, qualify
from dev.c200.d25 import run as menu
from dev.c200.native import host, inputs
from dev.c200.native import source as s
from dev.c200.resources import board

from . import lab, layout, live, watch

PINS = {
    (None, "off"): "65a1bf9fa0fb32b40a3fee3427126eae06f6786680bd9c28447994a61d440d28",
    (0, "off"): "8730b144c7e0b13b06dcc006d98362c0fede34ad87456bd04850977faae910a9",
    (31, "both"): "193093a5facd5e81de2d4529dcae2e71e54b7ce9dc92bef1f336c80bc7f8122f",
}
MARKER = b"loader test 09\n"


def check_machine(machine, fw, pr, report, *, verify_registration=None, start=None):
    notes = host.PeripheralNotices(machine.stderr_log)
    try:
        machine.start()
        report["process_created"] = True
        machine.selector57 = 0
        deadline = time.monotonic() + 18
        while machine.state == "starting" and time.monotonic() < deadline:
            time.sleep(0.03)
        q = machine.qmp
        s.need(
            machine.state == "running" and q and machine.proc.poll() is None,
            "前端未连接。",
        )
        if start is not None:
            menu.check_optional_models(q, pr)
            start.release(machine, report)
        wait_ns = 110_000_000 if verify_registration or start else 70_000_000
        navigation.until(machine, lambda: board.elapsed(q) >= wait_ns, 12)
        s.need(
            len(q.cmd("query-cpus-fast")) == 4
            and q.cmd("query-block") == []
            and board.get(q, profile.TX_FIRST)
            and board.get(q, profile.TIMING)
            and board.get(q, profile.NACK)
            and not board.get(q, board.NONSTOP)
            and not navigation.panel_on(q)
            and not machine.composed_frames,
            "控制器、存储或空屏对照不符。",
        )
        menu.check_optional_models(q, pr)
        if verify_registration is not None:
            report["registration"] = verify_registration(q)
        if start is not None:
            start.confirm(machine, report)
        report["board_options_checked"] = True
        report["panel"] = navigation.counters(q)
        report["device_observation"] = host.session_summary(machine, fw, pr.banks)
        report["peripheral_log"] = notes.result()
    finally:
        host.stop(machine)
        report["closed"] = True


def trial(mask, level, local, header_data, *, negative=False):
    pin = PINS[(mask, level)]
    report = {
        "counter": header_data is not None,
        "menu_check": True,
        "process_created": False,
        "native_menu_confirmed": False,
        "responsive_menu_confirmed": False,
    }
    with s.dependencies() as (root, prepare, specs), host.isolated(root):
        mapping = layout.read(specs, prepare=prepare)
        mod = s.load(root / "zrui/server.py", "zr_five_self")
        machine = host.machine(mod, root / "work")
        board.compile_programs(root)
        fw = root / "firmware"
        fw.mkdir(mode=0o700)
        if mask is None:
            steps = ((r.address, r.length, 0) for r in mapping.regions if r.number != 9)
            program = lab.assemble(fw, root, steps)
            selected = ()
        else:
            program = lab.scan(fw, mapping, mask, level, root)
            selected = layout.public_parts(mapping, mask)
        probe = layout.Piece(9, "probe", mapping.pr.banks[0].address, len(MARKER))
        inputs.private_file(fw / probe.name, MARKER)
        live.parts(fw, selected)
        pr = lab.prepared_profile(mapping, (probe, *selected), local, level)
        plugin = (
            watch.compile_counter(root, mapping, header_data)
            if header_data is not None
            else None
        )

        def builder(work):
            s.need(
                s.digest(program, limit=4096) == pin
                and s.read(fw / probe.name, limit=15) == MARKER
                and all(
                    s.read(fw / r.name, length=r.length) == r.data for r in selected
                ),
                "仅允许固定测试程序及公开片段。",
            )
            return live.command(pr, work, program, fw, plugin)

        live.bind(machine, fw, builder)
        if negative:
            # No shortening of the normal readiness timeout. There is no display,
            # so the full menu / version / language path must stop before a key.
            report.update(
                menu_check=False,
                language_probe={
                    "ocr": "auto",
                    "scan_cycle": True,
                    "status": "not_started",
                },
            )
            started = time.monotonic()
            try:
                menu.observe(
                    machine, root, pr, "timed", report, True, fragments=pr.banks
                )
            except navigation.LCDTimeout:
                s.need(
                    report.get("stage") == "waiting_for_lcd"
                    and time.monotonic() - started >= 130
                    and report["language_probe"]["status"] == "not_started"
                    and not report.get("version_c200_read_twice")
                    and not report.get("live_lcd")
                    and not report.get("key_trace"),
                    "空屏没有在等待界面时停止。",
                )
            else:
                raise s.Stop("空屏被误记为菜单。")
        else:
            check_machine(machine, fw, pr, report)
        live.trace(root, mapping, report)
        obs = report["device_observation"]
        panel = report["panel"]
        s.need(
            report["closed"]
            and report.get("board_options_checked") is True
            and report["process_created"]
            and not report["peripheral_log"]["unknown_lines"]
            and not report["native_menu_confirmed"]
            and not report["responsive_menu_confirmed"]
            and not panel["display_on"]
            and panel["scan_frames"] == 0
            and panel["virtual_ns"] >= 65_000_000
            and obs["status"] == "observed"
            and obs["loaders_confirmed"] == sorted(b.name for b in pr.banks)
            and obs["lv_framed"] is (level == "both"),
            "前端测试的加载、计时、关闭或空屏记录不符。",
        )
        if plugin:
            s.need(
                report.get("counter_status") == "completed"
                and all(
                    report["cpu_access"][r.label]
                    == {"loads": n, "bytes": n, "unique": n, "stores": 0}
                    for r in mapping.regions
                    for n in [0 if r.number == 9 else r.length]
                ),
                "前端启停后未收到完整的读取统计。",
            )
        return {
            "mask": mask,
            "level": level,
            "test_marker_bytes": len(MARKER),
            "loaders": len(pr.banks),
            "counter": report["counter"],
            "program_sha256": pin,
            "cardless": True,
            "closed": True,
            "frames": panel["scan_frames"],
            "virtual_pose": obs["orientation"],
            "normal_blank_timeout": negative,
            "cpu_unique": sum(
                x["unique"] for x in report.get("cpu_access", {}).values()
            )
            if plugin
            else None,
            "keys": 0,
            "camera_application_started": False,
            "native_menu_confirmed": False,
        }


def run(*, negative=False, header_data=None):
    local = qualify.read(qualify.ORDER, order=True)
    if header_data is None:
        header_data = watch.header()
    if negative:
        rows = [trial(31, "both", local, header_data, negative=True)]
    else:
        rows = [
            trial(mask, level, local, data)
            for mask, level in PINS
            for data in (None, header_data)
        ]
    return {
        "schema": "zr-five-frontend/1",
        "board_sha256": local[1]["timed"],
        "guest": "own_arm_only",
        "cases": rows,
    }
