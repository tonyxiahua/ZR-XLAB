"""Full-length file test using only a fixed local test program and a counter.

The program first checks every word and the last five bytes of the generated
pattern. It signals completion on a virtual peripheral. The second input is
deliberately wrong in the last byte only. No camera input path is accepted.
"""

import json
import sys
import time
from array import array
from pathlib import Path

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from dev.c200.d25 import profile, qualify
from dev.c200.five import lab, layout, watch
from dev.c200.main_source import registration
from dev.c200.native import host, inputs
from dev.c200.native import source as s
from dev.c200.resources import board
from dev.c200.runtime import image

SOURCE = "99fdb02d4cafda9c62ad983af8dd4618820b0c43b5321247748a7c4e7ce297de"
PAIR_SOURCE = "68eec80da677a4a0bc4932098d4548f2b1dc972452ff9ad4f4303616fb9754cd"
HEAD = 256
SEED = 0x6CB95D21A15D0011
CHUNK = 131072
WORDS, TAIL = divmod(s.MAIN_SIZE - HEAD, 8)
IMAGE_PINS = (
    "a400053c311dade8648e204796a965c7299876a407e3d09885af649aa96f6234",
    "c183768b5a4bb8a61314f351e8edb71458a4d16cc1335aed58fbb452045e579c",
)


def header(root, *, slot_offset=None, upstream_board=None):
    """Build one of the two pinned, camera-free fixtures only."""
    defines = []
    source = Path(__file__).with_name("span.S" if slot_offset is None else "paired.S")
    expected = SOURCE
    if slot_offset is not None:
        s.need(
            type(slot_offset) is int
            and s.MAIN_SIZE < slot_offset <= 128 * 1024**2 - 131072
            and slot_offset % 65536 == 0,
            "第二个计数区域的位置不适用。",
        )
        defines.append(f"-DSLOT_HI={slot_offset // 65536}")
        expected = PAIR_SOURCE
    data = s.read(source, limit=2048)
    s.need(
        s.sha(data) == expected and TAIL == 5 and sys.byteorder == "little",
        "自测源码、尾段长度或字节序不符。",
    )
    board.compile_programs(root, upstream_board=upstream_board)
    board.check_program(root / "pose.img", "pose")
    inputs.private_file(root / "span.S", data)
    watch.tool(
        [
            image.CLANG,
            "--target=aarch64-none-elf",
            f"-DWORDS={WORDS}",
            f"-DSEED={SEED}",
            *defines,
            "-c",
            "span.S",
            "-o",
            "span.o",
        ],
        root,
    )
    watch.tool(
        [
            Path(image.CLANG).with_name("llvm-objcopy"),
            "--only-section=.text",
            "-O",
            "binary",
            "span.o",
            "span.head",
        ],
        root,
    )
    return s.read(root / "span.head", length=HEAD)


def pattern(path, code, bad_tail):
    s.need(len(code) == HEAD and type(bad_tail) is bool, "测试输入异常。")
    with path.open("xb") as output:
        path.chmod(0o600)
        output.write(code)
        for start in range(SEED, SEED + WORDS, CHUNK):
            output.write(array("Q", range(start, min(start + CHUNK, SEED + WORDS))))
        end = bytearray((SEED + WORDS).to_bytes(8, "little")[:TAIL])
        end[-1] ^= int(bad_tail)
        output.write(end)
    path.chmod(0o400)
    return s.digest(path, length=s.MAIN_SIZE)


def execute(root, mod, mapping, local, code, *, bad_tail, fragments):
    work = root / f"test-{int(bad_tail)}-{int(fragments)}"
    work.mkdir(mode=0o700)
    kernel = work / "counter-test.img"
    marker = pattern(kernel, code, bad_tail)
    s.need(
        marker == IMAGE_PINS[bad_tail] and marker != s.MAIN, "仅允许运行固定计数自测。"
    )
    pieces = layout.public_parts(mapping, 31) if fragments else ()
    for part in pieces:
        inputs.private_file(work / part.name, part.data)
    pr = lab.prepared_profile(mapping, pieces, local, "off")
    args, sock, _, ppm = profile.argv(
        pr, "timed", True, work, kernel, work, pieces, paused=True
    )
    s.need(
        host.value(args, "-kernel") == str(kernel)
        and host.value(args, "-nic") == "none"
        and "-S" in args
        and s.digest(kernel, length=s.MAIN_SIZE) == marker,
        "测试命令或程序已变化。",
    )
    with board.process(work, mod, args, sock, ppm) as q:
        result = registration.inspect_paused(q, mapping, work, kernel, pieces, ppm)
        q.cmd(
            "qom-set",
            {"path": "/machine", "property": board.POSE, "value": board.stimulus(None)},
        )
        q.cmd("cont")
        s.need(
            q.cmd("query-status") == board.READY
            and registration.inventory(q, mapping, work, kernel, pieces) == result,
            "运行中未核实相同的登记范围。",
        )
        until = time.monotonic() + 10
        while board.elapsed(q) < 110_000_000 and time.monotonic() < until:
            time.sleep(0.01)
        q.cmd("stop")
        s.need(
            q.cmd("query-status") == board.STOPPED
            and board.elapsed(q) >= 110_000_000
            and q.cmd("query-block") == []
            and len(q.cmd("query-cpus-fast")) == 4
            and registration.inventory(q, mapping, work, kernel, pieces) == result,
            "检查窗口中模拟器状态、文件登记或时间不符。",
        )
        sensor = board.read_sensor(q)
        pose = [sensor[k] for k in ("reads", "writes", "samples")]
        frames = json.loads(board.get(q, "engine1548-scanout-state"))["frames"]
    kernel.unlink()
    s.need(
        pose == ([0, 0, 0] if bad_tail else [2, 2, 2]) and frames == 0,
        "计数检查未按预期区分末字节，或出现了意外显示。",
    )
    return {
        **result,
        "same_registration_prelaunch_running_stopped": True,
        "counter_sha256": marker,
        "last_byte_changed": bad_tail,
        "pose_counts": pose,
        "counter_complete": not bad_tail,
        "lcd_frames": frames,
    }


def front_end(local, code, bad_tail):
    """Exercise the same isolated process, timebase and registration check as --menu."""
    from dev.c200.five import frontend, live

    with s.dependencies() as (root, prepare, specs), host.isolated(root):
        mapping = layout.read(specs, prepare=prepare)
        mod = s.load(root / "zrui/server.py", "zr_span_frontend")
        machine = host.machine(mod, root / "work")
        fw = root / "firmware"
        fw.mkdir(mode=0o700)
        kernel = fw / "counter-test.img"
        pin = pattern(kernel, code, bad_tail)
        s.need(pin == IMAGE_PINS[bad_tail] and pin != s.MAIN, "只接受自写图案。")
        pieces = layout.public_parts(mapping, 31)
        live.parts(fw, pieces)
        pr = lab.prepared_profile(mapping, pieces, local, "off")

        def build(work):
            s.need(
                s.digest(kernel, length=s.MAIN_SIZE) == pin
                and all(
                    s.read(fw / item.name, length=item.length) == item.data
                    for item in pieces
                ),
                "前端自测内容发生变化。",
            )
            return live.command(pr, work, kernel, fw, None)

        def verify(q):
            return registration.inventory(q, mapping, fw, kernel, pieces)

        live.bind(machine, fw, build)
        record = {}
        frontend.check_machine(machine, fw, pr, record, verify_registration=verify)
        device = record["device_observation"]
        # Unlike the direct QMP checks, the GUI keeps the default pose.
        # The first transaction signals the end of the input pattern. The
        # second is only emitted if we inject the matching test pose.
        s.need(
            record["closed"]
            and record["process_created"]
            and record["board_options_checked"]
            and not record["peripheral_log"]["unknown_lines"]
            and record["panel"]["scan_frames"] == 0
            and device["status"] == "observed"
            and device["orientation"]
            == dict.fromkeys(("reads", "writes", "samples"), int(not bad_tail))
            and device["loaders_confirmed"] == sorted(p.name for p in pieces),
            "前端自测没有完整结束。",
        )
        return {
            **record["registration"],
            "closed": True,
            "counter_sha256": pin,
            "last_byte_changed": bad_tail,
            "lcd_frames": 0,
            "orientation": device["orientation"],
        }


def run():
    local = qualify.read(qualify.ORDER, order=True)
    with s.dependencies() as (root, prepare, specs), host.isolated(root):
        mapping = layout.read(specs, prepare=prepare)
        mod = s.load(root / "zrui/server.py", "zr_span_check")
        code = header(root)
        cases = [
            execute(root, mod, mapping, local, code, bad_tail=bad, fragments=parts)
            for parts in (False, True)
            for bad in (False, True)
        ]
    frontend_cases = [front_end(local, code, bad) for bad in (False, True)]
    return {
        "schema": "zr-loader-span/1",
        "front_end": frontend_cases,
        "board_sha256": local[1]["timed"],
        "self_test_header_bytes": HEAD,
        "counter_bytes": s.MAIN_SIZE - HEAD,
        "camera_inputs": 0,
        "native_menu_confirmed": False,
        "camera_program_started": False,
        "cases": cases,
    }


if __name__ == "__main__":
    if len(sys.argv) != 1:
        raise SystemExit("自测不接收路径或其他参数。")
    print(json.dumps(run(), indent=2, sort_keys=True))
