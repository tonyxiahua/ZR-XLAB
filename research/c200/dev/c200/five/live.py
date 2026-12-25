"""A separate, opt-in cardless experiment with an authenticated, local C 2.00 MAIN.

No camera access or persistence. No actual MAIN is read by the self tests.
This does not change any requirements of the existing eight-bank entry point.
"""

import json
import os
from dataclasses import replace
from itertools import pairwise
from pathlib import Path

from dev.c200.d25 import archive, compat, profile, qualify, stage
from dev.c200.d25 import run as menu
from dev.c200.main_source import cold, registration
from dev.c200.native import host, inputs
from dev.c200.native import source as s

from . import lab, layout, watch


def plan(mapping, mask, *, prepared=False, simulate=None, only09=False):
    """Either public-only, a full baseline, or replace one prepared group at a time."""
    public = layout.public_parts(mapping, mask)
    first = mapping.pr.banks[0]
    if only09:
        s.need(
            mask == 0 and not prepared and simulate is None and first.number == 9,
            "早期输入对照只允许 MAIN 默认项。",
        )
        return (first,)
    if prepared:
        s.need(
            mask == 31 and (simulate is None or simulate in layout.FIVE),
            "同机对照仅允许替换单项。",
        )
        chosen = tuple(
            r
            for b in mapping.pr.banks
            for r in (
                (b,)
                if b.number != simulate
                else tuple(p for p in public if p.number == simulate)
            )
        )
    else:
        s.need(simulate is None, "单项对照需要整套已准备的输入。")
        chosen = (first, *public)
    s.need(
        chosen[0] == first
        and 3 <= len(chosen) <= 11
        and all(a.address + a.length <= b.address for a, b in pairwise(chosen))
        and {9, 0x50, 0x62} <= {p.number for p in chosen} <= set(profile.UI)
        and all(r.data is not None for r in chosen if isinstance(r, layout.Piece)),
        "加载项目含空洞、重复或未登记内容。",
    )
    return chosen


def private_main(root, mapping, prepare, specs, selected):
    """Stage the known program and internal LCD default only."""
    fw = root / "firmware"
    fw.mkdir(mode=0o700)
    data = s.read(selected, length=s.MAIN_SIZE)
    s.need(s.sha(data) == s.MAIN, "独立主程序与公开版本不符。")
    kernel = fw / profile.MAIN_NAME
    inputs.private_file(kernel, data)
    first = mapping.pr.banks[0]
    default, scope = archive.default(mapping.pr, prepare, specs, fw, kernel)
    inputs.private_file(fw / first.name, default)
    return {first: s.sha(default)}, scope


def parts(fw, fragments):
    for item in fragments:
        if isinstance(item, layout.Piece):
            s.need(
                item.data is not None and item.kind in ("head", "fixed", "tail"),
                "只加载公开固定字节。",
            )
            inputs.private_file(fw / item.name, item.data)


def checked(fw, fragments, chosen):
    s.need(
        inputs.classify(fw / profile.MAIN_NAME) == "verified_main",
        "主程序在准备后变化。",
    )
    for item in fragments:
        data = s.read(fw / item.name, length=item.length)
        if isinstance(item, profile.Bank):
            s.need(
                s.sha(data) == chosen[item] and stage.layout(data, item) == "matched",
                "核对过的机身输入或内屏项发生变化。",
            )
        else:
            s.need(
                isinstance(item, layout.Piece) and data == item.data,
                "公开内容发生变化。",
            )


def command(pr, work, kernel, fw, plugin, *, hold=False):
    argv, sock, serial, ppm = profile.argv(
        pr, "timed", True, work, kernel, fw, pr.banks, paused=False
    )
    # Retain the live serial sink and the complete live device plan.
    if hold:
        argv.append("-S")
    if plugin:
        argv += watch.arguments(plugin)
    s.need(
        host.value(argv, "-accel") == "tcg,thread=single"
        and argv.count("-S") == int(hold)
        and host.value(argv, "-icount") == host.CLOCK
        and host.value(argv, "-nic") == "none"
        and host.value(argv, "-kernel") == str(kernel)
        and argv.count("-device") == len(pr.banks)
        and not any(
            x.startswith(("-drive", "-gdb", "-bios", "-qtest", "-semihosting"))
            for x in argv
        ),
        "仅允许隔离的单线程、四核无卡实验。",
    )
    return argv, sock, serial, ppm


def bind(machine, fw, builder):
    args = builder(machine.runs_root)[0]
    inputs.private_file(
        fw / "launch.json", json.dumps({"command": args, "profile": "five"}).encode()
    )
    machine.binary = args[0]
    machine._build_argv = builder


def select(prepare, specs, explicit):
    main = stage.selected_main(stage.DEFAULT, explicit)
    if explicit is None and inputs.classify(main) != "verified_main":
        standard = compat.relocated_main(prepare, specs, inputs.DEFAULT)
        if standard is not None:
            return standard
    return main


def trace(root, mapping, report):
    if report["counter"] and report["process_created"]:
        try:
            report["cpu_access"] = watch.record(root, mapping.regions)
        except (OSError, s.Stop, ValueError):
            report["counter_status"] = "incomplete"
            return
        report["counter_status"] = "completed"
        # The standard D2.5 summary describes only QOM. Keep its scope explicit.
        if "device_observation" in report:
            report["device_observation"]["firmware_resource_reads"] = (
                "see_cpu_access_only"
            )


def camera(a, report, *, same_inputs=None):
    explicit = Path(os.path.abspath(a.main.expanduser())) if a.main else None
    folder = Path(os.path.abspath(a.prepared.expanduser())) if a.prepared else None
    excluded = set(layout.FIVE) if a.only09 else {int(n, 16) for n in a.omit}
    mask = sum(1 << i for i, n in enumerate(layout.FIVE) if n not in excluded)
    sim = int(a.simulate, 16) if a.simulate else None
    local = qualify.read(qualify.ORDER, order=True)
    configuration = "only09" if a.only09 else "public"
    if folder is not None:
        configuration = "replace_one" if sim else "prepared"
    report.update(
        schema="zr-five-preflight/1",
        stage="preflight",
        configuration=configuration,
        simulated=a.simulate,
        omitted=[f"{n:02X}" for n in sorted(excluded)],
        level=a.level,
        counter=not (a.plain or a.load_only),
        board_sha256=local[1]["timed"],
        tx_first=True,
        menu_check=not (a.version or a.languages or a.load_only),
        responsive_menu_confirmed=False,
        process_created=False,
        native_menu_confirmed=False,
        download=inputs.classify(stage.UPDATE),
        can_stage=False,
    )
    if a.load_only:
        report["load_only"] = True
    with s.dependencies() as (root, prepare, specs):
        mapping = layout.read(specs, prepare=prepare)
        fragments = plan(
            mapping, mask, prepared=folder is not None, simulate=sim, only09=a.only09
        )
        pr = lab.prepared_profile(mapping, fragments, local, a.level)
        report.update(
            binary_verified=os.access(pr.binary("timed"), os.X_OK),
            loaders_planned=len(fragments),
            partial_groups=[
                f"{n:02X}"
                for n in layout.FIVE
                if not any(
                    isinstance(b, profile.Bank) and b.number == n for b in fragments
                )
            ],
        )
        if folder is None:
            selected = select(prepare, specs, explicit)
            report["main"] = inputs.classify(selected)
            report["can_stage"] = (
                report["binary_verified"] and report["main"] == "verified_main"
            )
        else:
            status, selected, chosen = compat.inspect(
                replace(mapping.pr, local=local, tx_first=True),
                prepare,
                specs,
                folder,
                explicit,
                "timed",
            )
            report.update({k: status[k] for k in ("main", "banks", "can_stage")})
        if not report["can_stage"]:
            return 2
        if not (a.menu or a.version or a.languages or a.stage_only or a.load_only):
            return 0
        report["stage"] = "staging"
        fw = root / "firmware"
        if folder is None:
            chosen, scope = private_main(root, mapping, prepare, specs, selected)
            report["default09_digest_scope"] = scope
        else:
            compat.stage_copy(
                mapping.pr, prepare, specs, root, folder, selected, chosen
            )
            # Each reference file is retained only in the temporary directory.
            # A simulated group has NO loader for the real file.
        if same_inputs is not None:
            # Never serialize camera-specific hashes. A comparison is meaningful
            # only if every cold start uses the same staged inputs and build.
            same_inputs((local[1]["timed"], s.MAIN, a.level, tuple(chosen.items())))
        parts(fw, fragments)
        plugin = (
            watch.compile_counter(root, mapping, watch.header())
            if report["counter"]
            else None
        )
        with host.isolated(root):
            mod = s.load(root / "zrui/server.py", "zr_five_camera")
            if a.load_only:
                checked(fw, fragments, chosen)
                report["stage"] = "paused_loading"
                report["registration"] = registration.paused(
                    mod, root, pr, mapping, fw, fw / profile.MAIN_NAME, report
                )
                report["stage"] = "paused_verified"
                return 0
            machine = host.machine(mod, root / "work")

            kernel = fw / profile.MAIN_NAME

            def recheck():
                checked(fw, fragments, chosen)

            def builder(work):
                recheck()
                return command(pr, work, kernel, fw, plugin, hold=True)

            bind(machine, fw, builder)
            report["stage"] = "command_validated"
            if a.stage_only:
                return 0

            try:
                menu.observe(
                    machine,
                    root,
                    pr,
                    "timed",
                    report,
                    a.no_view,
                    fragments=fragments,
                    start=cold.Start(mapping, fw, kernel, fragments, recheck),
                )
            finally:
                trace(root, mapping, report)
            s.need(
                report.get("final_inputs_rechecked") is True
                and report["cold_start"]["same_process_at_end"] is True,
                "结束时未能将观测结果与本次输入对应。",
            )
            # checked() just confirmed this public reference again. No private
            # file paths, camera-specific digests or screen contents are logged.
            report["verified_main_sha256"] = s.MAIN
            if a.languages and report["language_probe"]["status"] != "observed":
                return 3
    return 0
