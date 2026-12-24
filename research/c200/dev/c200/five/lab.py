"""Isolated exercise of the public five-bank model. Self-authored ARM only."""

import json
import time
from dataclasses import replace
from itertools import groupby
from pathlib import Path

from dev.c200.d25 import controls, profile, qualify
from dev.c200.d25.run import check_optional_models
from dev.c200.native import host, inputs
from dev.c200.native import source as s
from dev.c200.resources import board
from dev.c200.runtime import image

from . import layout, watch

SCAN_PIN = "ab773dd0baad2e86d6fa068edce4c0106762e9e0f0bbc3e11bc7fa9e10976f82"
WIDTH_PIN = "01365f34572ab8d031972c2664c341bcb942f4933988543f549f5035d80bb2a1"
PDAF_STATE = "zr-pdaf-state"


def prepared_profile(mapping, pieces, local, level):
    s.need(level in layout.LEVELS, "板级组合不符。")
    opts = mapping.pr.machine
    if level in ("pdaf", "both"):
        opts += "," + layout.PDAF + "=on"
    if level in ("lv", "both"):
        opts += "," + board.LV + "=on"
    return replace(mapping.pr, local=local, tx_first=True, banks=pieces, machine=opts)


def models(q):
    state = json.loads(board.get(q, PDAF_STATE))
    s.need(state["enabled"] is board.get(q, layout.PDAF), "对焦模型设置不同。")
    return [state["nor_framed"], board.get(q, board.FRAMED)]


def runs(mapping, mask, level):
    """Expected run lengths for an empty board plus public model switches."""
    included = layout.public_parts(mapping, mask)
    for r in mapping.regions:
        if r.number == 9:
            continue
        value = None
        if r in included:
            value = r.data
        if r.number == 0x14 and level in ("pdaf", "both"):
            value = b"MIIN" if r.kind == "front" else b"ENDM"
        if r.label == "0D_copy1" and level in ("lv", "both"):
            value = bytes([1, 0, 0, 0]) + b"ENDM"
        if value is None:
            yield (r.address, r.length, 0)
        else:
            addr = r.address
            for byte, parts in groupby(value):
                length = sum(1 for _ in parts)
                yield (addr, length, byte)
                addr += length
            s.need(addr == r.address + r.length, "测试预期与范围不符。")


def scan(root, mapping, mask, level, source, *, width=False):
    expected = () if width else runs(mapping, mask, level)
    return assemble(root, source, expected, spans=mapping.regions if width else ())


def assemble(root, source, expected, *, spans=()):
    width = bool(spans)
    data = s.read(watch.HERE / ("width.S" if width else "scan.S"), limit=4096)
    s.need(s.sha(data) == (WIDTH_PIN if width else SCAN_PIN), "自写比较程序已变化。")
    if width:
        table = "".join(
            f".quad {(r.address - 1) & ~7}\n"
            for r in spans
            if r.label
            in ("13_unknown", "43_unknown", "56_unknown", "5A_tail", "64_unknown")
        )
    else:
        table = "".join(
            f".quad {start}\n.long {length}, {byte}\n"
            for start, length, byte in expected
        )
    inputs.private_file(root / "scan.S", data)
    inputs.private_file(root / ("spans.inc" if width else "runs.inc"), table.encode())
    board.check_program(source / "pose.img", "pose")
    inputs.private_file(root / "pose.img", s.read(source / "pose.img", length=128))
    watch.tool(
        [image.CLANG, "--target=aarch64-none-elf", "-c", "scan.S", "-o", "scan.o"], root
    )
    watch.tool(
        [
            Path(image.CLANG).with_name("llvm-objcopy"),
            "--only-section=.text",
            "-O",
            "binary",
            "scan.o",
            "scan.img",
        ],
        root,
    )
    return root / "scan.img"


def sample(root, module, mapping, plugin, local, case):
    mask, level, kind, flip = case
    s.need(kind in ("scan", "idle", "pose", "omission", "width"), "不支持的程序。")
    work = root / f"{kind}-{mask}-{level}-{flip}"
    work.mkdir(mode=0o700)
    selected = layout.public_parts(mapping, mask)
    for r in selected:
        inputs.private_file(work / r.name, r.data)
    if kind in ("scan", "omission", "width"):
        expected = (31, "both") if kind == "omission" else (mask, level)
        kernel = scan(work, mapping, *expected, root, width=kind == "width")
    else:
        kernel = root / (kind + ".img")
        board.check_program(kernel, kind)
    pr = prepared_profile(mapping, selected, local, level)
    state = exercise(module, mapping, plugin, pr, work, kernel, flip)
    return {"mask": mask, "level": level, "kind": kind, "flip": flip, **state}


def exercise(module, mapping, plugin, pr, work, kernel, flip):
    selected = pr.banks
    args, sock, _, ppm = profile.argv(
        pr, "timed", True, work, kernel, work, selected, paused=True
    )
    args.extend(watch.arguments(plugin))
    result = {"program_sha256": s.digest(kernel, limit=4096)}
    with board.process(work, module, args, sock, ppm) as q:
        controls.initial(q, "timed", True)
        check_optional_models(q, pr)
        s.need(
            board.get(q, profile.TX_FIRST) is True and models(q) == [False, False],
            "时序或模型未复位。",
        )
        result["loaders"] = len(host.registered_loaders(q, work, selected))
        value = board.stimulus(flip)
        q.cmd("qom-set", {"path": "/machine", "property": board.POSE, "value": value})
        s.need(board.get(q, board.POSE) == value, "虚拟姿态未更新。")
        q.cmd("cont")
        deadline = time.monotonic() + 10
        while (
            board.elapsed(q) < 65_000_000
            and time.monotonic() < deadline
            and q.cmd("query-status") == board.READY
        ):
            time.sleep(0.008)
        s.need(q.cmd("query-status") == board.READY, "虚拟机未保持运行。")
        q.cmd("stop")
        s.need(
            q.cmd("query-status") == board.STOPPED
            and not q.cmd("query-block")
            and board.elapsed(q) >= 65_000_000
            and len(q.cmd("query-cpus-fast")) == 4,
            "四核、无卡或运行时间不符。",
        )
        result["models"] = models(q)
        sensor = board.read_sensor(q)
        result["pose"] = [sensor[k] for k in ("reads", "writes", "samples")]
        result["frames"] = json.loads(board.get(q, "engine1548-scanout-state"))[
            "frames"
        ]
    result["coverage"] = watch.record(work, mapping.regions)
    return result


def scenarios():
    for mask in range(32):
        for level in layout.LEVELS:
            yield mask, level, "scan", None
    # Same guest as the complete set. Omit one family or board timer.
    for i in range(5):
        yield 31 ^ (1 << i), "both", "omission", None
    for level in ("lv", "pdaf"):
        yield 31, level, "omission", None
    for mask in (29, 31):
        for flip in (None, *range(6)):
            yield mask, "both", "pose", flip
    yield 31, "both", "idle", None
    for mask, level in ((0, "off"), (31, "both")):
        yield mask, level, "width", None


def run(*, progress=None, header_data=None):
    local = qualify.read(qualify.ORDER, order=True)
    if header_data is None:
        header_data = watch.header()
    with s.dependencies() as (root, prepare, specs), host.isolated(root):
        mod = s.load(root / "zrui/server.py", "zr_model_test")
        mapping = layout.read(specs, prepare=prepare)
        board.compile_programs(root)
        plugin = watch.compile_counter(root, mapping, header_data)
        patterns = []
        receipts = []
        for i, case in enumerate(scenarios(), 1):
            entry = sample(root, mod, mapping, plugin, local, case)
            cov = entry.pop("coverage")
            if cov not in patterns:
                patterns.append(cov)
            entry["pattern"] = patterns.index(cov)
            receipts.append(entry)
            if progress and i % 10 == 0:
                progress(i)
    return {
        "schema": "zr-five-virtual/1",
        "board_sha256": local[1]["timed"],
        "counter_source": watch.PLUGIN_PIN,
        "target": "zrlab-d25-tx-first",
        "guest": "own_arm_only",
        "records": receipts,
        "patterns": patterns,
        "camera_files_opened": 0,
        "camera_application_started": False,
        "native_menu_confirmed": False,
        "frames": sum(x["frames"] for x in receipts),
    }
