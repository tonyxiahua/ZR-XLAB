"""Allowlisted, camera-free probes for the old and current public QEMU boards."""

import json
import re
import subprocess
import tempfile
import time
from dataclasses import replace
from pathlib import Path

from dev.c200.native import host, inputs
from dev.c200.native import source as s
from dev.c200.resources import board as b
from dev.c200.resources import lineage
from dev.c200.runtime import image

from . import build, compat, navigation
from . import profile as p

SOURCES = {
    "retry": "6a8a0a6e1132edff28df2f932fc6782ba0388aa96483d4d3828181e4635492d9",
    "receiver": "d46ac05eb14ff636f8b46fcbee9274e8dac601f37ba55c945b889bb835590914",
    "dialog": "09a6c25e046c47eb823ba1d959d334694939c25203f079ae7a67f9369bb4c4c6",
}
PROGRAMS = {
    "single": (240, "682abf4117771a2860c537204172b586485b47195cd60965e9ccea766119821e"),
    "twice": (240, "4b456dae23a80fccabbd547198ce957e165bda8bd468ecdd65feb965949dfc85"),
    "six": (240, "5e17da3e1064972d2cd8d5e72bcbe6cb98cd542b6308d9bc01f9821ffd0f3a5a"),
    "long": (240, "8be78623cadd2e21f404b3098c12a502628eaf30f9f5e0c70f6dcbf02d7b4f94"),
    "empty": (240, "3bd3c57b44102788d2f7151c91d92cf1c9163ad7118843965cc7a194a20e29c8"),
    "wrong_bank": (
        240,
        "2be6a4f0f03b7bd9dd13fd4670b92fe19bcda7880796201956e10fbba93c8733",
    ),
    "no_select": (
        232,
        "f226c882c10f70c2f051777e39730a4b7d9641686c0e89b4f217ce318304772a",
    ),
    "neighbor": (
        232,
        "5e92ebb352f991c1fcdc93676f908732dca0394301c40fbe0ff5f6ff43efac75",
    ),
    "receiver": (
        640,
        "bada149a1c91bca8de52dde449eb465cee767c7d0818d3699dff41ff5f027f10",
    ),
    "legacy": (640, "a5d93b6af7d3d1d4f08426d78cb2cb99de332e24e195a0fa63f63ddca589d278"),
    "ten": (240, "1f5d5f2ff5b9ea01d7420d7ec1f6de462981bef199632efb384edfb4b37bfd98"),
}
CONFIG = {
    "single": (0x76, 0, 1, 1),
    "twice": (0x76, 0, 1, 2),
    "six": (0x76, 0, 6, 1),
    "long": (0x76, 0, 32, 1),
    "ten": (0x76, 0, 32, 10),
    "empty": (0x76, 0, 0, 1),
    "wrong_bank": (0x76, 1, 1, 1),
    "no_select": (0x77, 0, 1, 1),
    "neighbor": (0x78, 0, 1, 1),
}

# Keep the timing control separate from the order of the two requests. Only
# the receiver's expected fields differ in the final two negative tests.
DIALOGS = {
    "mode": (1, 0, 9, 0),
    "battery": (4, 0, 9, 0),
    "both": (1, 4, 9, 0),
    "reverse": (4, 1, 9, 0),
    "historic": (1, 4, 9, 0),
    "expect_mode_8": (1, 0, 8, 0),
    "expect_other_battery": (4, 0, 9, 1),
}
EARLY = {"early": (1, 4, 9, 0), "early_reverse": (4, 1, 9, 0)}
ORDER_PROGRAMS = {
    "early": (1912, "be1e026836bca34ec96fe9bc6e20d7bea79c448333c0400e60ae10f813e6bdd1"),
    "early_reverse": (
        1912,
        "c25c01b550305d2a95804756cb5bda46fa0ad6bd759e58f75e169f1fce33d300",
    ),
}
DIALOG_PROGRAMS = {
    "mode": (1872, "0580891d6e70db401dad02199b4cc310beeb1060a5ecfc7216f3aa5f3b1361ab"),
    "battery": (
        1872,
        "46ce6289e9c021b95b51faaa52d8c5af22a1f801f4657fa801e4cb9e0b6b4142",
    ),
    "both": (1872, "32a061f2869762d7fdcac9cb44fb72d8d356ef15c268c712aeefbd4667f8fd1c"),
    "reverse": (
        1872,
        "b51cab0e276809d483226eab872eb0a97a57505314fac6c98bd5fbcb1f74a7da",
    ),
    "historic": (
        1872,
        "223115d6ac2d73e02d58409efdce1f6297da019a0a4b4a9699f91808d7fa1394",
    ),
    "expect_mode_8": (
        1872,
        "6864cff65d11b9a8e6b641080d247cda41c64005ab776b8067c9e319779071ef",
    ),
    "expect_other_battery": (
        1872,
        "2940fcc6b0b1b6bb9f7699d688baf56fb10341a4e689f61368e57e0aeb914cef",
    ),
}


def program(root, name):
    path = root / (name + ".img")
    n, sha = (PROGRAMS | DIALOG_PROGRAMS | ORDER_PROGRAMS | b.IMAGES)[name]
    s.need(s.digest(path, length=n) == sha, "仅限本机自写的固定 ARM 程序。")
    return path


def compile_all(root, *, dialog=False, order=False):
    b.compile_programs(root)
    src = lineage.pinned(lineage.BOARD)

    def base(marker):
        i = src.index(marker)
        return int(re.search(r"addr < (0x[0-9a-f]+)", src[i : i + 700])[1], 0)

    bus = base("static int i2c_channel(") + 3 * 0x400
    port = base("static uint32_t *serial11_config(") + 0x100
    link = int(
        re.search(
            r"addr == (0x[0-9a-f]+)",
            src[src.index("if (s->zr_mcu_peer_model && s->zr_mcu_input_hold) {") :],
        )[1],
        0,
    )
    for name, pin in SOURCES.items():
        path = build.HERE / (name + ".S")
        data = s.read(path, limit=8192)
        s.need(s.sha(data) == pin, "ARM 测试源码已变化。")
        inputs.private_file(root / path.name, data)
    scenarios = (DIALOGS | EARLY) if order else DIALOGS if dialog else {}
    for name in (*PROGRAMS, *scenarios):
        if name in ("receiver", "legacy") or name in scenarios:
            source = "receiver.S"
            state = int(name not in ("legacy", "historic") and name not in EARLY)
            options = [
                "-DVIRTUAL_PIO=" + hex(port),
                "-DVIRTUAL_LINK=" + hex(link),
                f"-DRTC_FLAG={state}",
                f"-DSELECTOR={2 * state}",
            ]
            if name in EARLY:
                options.append("-DEARLY")
            if name in scenarios:
                a, c, mode, battery = scenarios[name]
                options.extend(
                    [
                        "-DDIALOG",
                        f"-DFIRST_QUERY={a}",
                        f"-DSECOND_QUERY={c}",
                        f"-DEXPECT_MODE={mode}",
                        f"-DEXPECT_BATTERY={battery}",
                    ]
                )
        else:
            source = "retry.S"
            options = [
                f"-D{k}={v}"
                for k, v in zip(
                    ("FIRST", "BANK", "REQUEST", "TRIES"), CONFIG[name], strict=True
                )
            ]
        obj = name + ".o"
        binary = name + ".img"
        for args in (
            [
                image.CLANG,
                "--target=aarch64-none-elf",
                "-DVIRTUAL_SENSOR=" + hex(bus),
                *options,
                "-c",
                source,
                "-o",
                obj,
            ],
            [
                Path(image.CLANG).with_name("llvm-objcopy"),
                "--only-section=.text",
                "-O",
                "binary",
                obj,
                binary,
            ],
        ):
            subprocess.run(
                args,
                cwd=root,
                env=s.CLEAN,
                check=True,
                timeout=14,
                stdin=subprocess.DEVNULL,
                capture_output=True,
            )
        program(root, name).chmod(0o400)


def initial(q, kind, enabled):
    s.need(
        q.cmd("query-status") == {"status": "prelaunch", "running": False}
        and b.elapsed(q) == 0
        and len(q.cmd("query-cpus-fast")) == 4
        and q.cmd("query-block") == []
        and b.read_sensor(q)["enabled"] is True,
        "初始板级状态不符。",
    )
    if kind != "stock":
        s.need(
            b.get(q, p.NACK) is enabled and b.get(q, p.NACK + "s") == "0",
            "姿态开关初值不符。",
        )
    if kind == "timed":
        s.need(b.get(q, p.TIMING) is True, "未启用旧版时序。")
    if kind in ("bridge", "timed"):
        s.need(
            b.get(q, b.NONSTOP) is False
            and b.get(q, "zr-mcu-peer-model") is True
            and b.get(q, "zr-serial-autoclock-model") is True,
            "兼容机型的控制器或严格模式未启用。",
        )


def inventory(q, folder, kernel, banks, *, markers=True):
    # Both are fixed metadata queries, never an address or guest data request.
    def info(what):
        return q.cmd("human-monitor-command", {"command-line": "info " + what})

    mem = info("mtree -f")
    spans = re.findall(
        r"([0-9a-f]+)-([0-9a-f]+) \(prio 0, romd\): z9\.main-image\b", mem
    )
    s.need(len(spans) == 1, "主存储区缺失。")
    lo, hi = (int(v, 16) for v in spans[0])
    s.need(
        hi - lo + 1 == 128 * 1024**2
        and all(lo <= r.address and r.address + r.length - 1 <= hi for r in banks),
        "资源超出映射范围。",
    )
    rows = info("roms")
    entries = re.findall(
        r'addr=(?:0x)?([0-9a-f]+)\s+size=(?:0x)?([0-9a-f]+)\s+mem=ram\s+name="([^"]+)"',
        rows,
    )
    s.need(
        len(entries) == len(rows.splitlines()) == len(banks) + 1
        and len({row[-1] for row in entries}) == len(entries),
        "测试登记项数量不匹配。",
    )
    seen = {path: (int(addr, 16), int(size, 16)) for addr, size, path in entries}
    s.need(
        str(kernel) in seen and seen.pop(str(kernel))[1] == 8, "空闲程序登记不匹配。"
    )
    s.need(
        seen
        == {
            str(folder / r.name): (r.address, 15 if markers else r.length)
            for r in banks
        },
        "文件登记不符。",
    )
    names = host.registered_loaders(q, folder, banks)
    s.need(len(names) == (8 if markers else 2), "登记数量不符。")
    return len(names)


def constants(root, module, profile, specs, kind):
    """Two complete public constants. No content generated for other banks."""
    folder = root / ("public-" + kind)
    folder.mkdir()
    groups = compat.groups(profile, specs)
    banks = tuple(r for r in profile.banks if r.number in (0x50, 0x62))
    for bank in banks:
        parts = groups[bank]
        data = compat.combine(
            bank, parts, {r.name: inputs.public_template(r) for r in parts}
        )
        inputs.private_file(folder / bank.name, data)
    tail = profile.banks[-1]
    body, suffix = groups[tail]
    s.need(
        tail.number == 0x64
        and body.length == tail.content
        and inputs.public_template(suffix)
        == b"\xff" * (tail.length - tail.content - 4) + b"ENDM",
        "相邻的 64 区尾部与公开格式不符。",
    )
    kernel = program(root, "idle")
    args, sock, _, ppm = p.argv(
        profile, kind, True, folder, kernel, folder, banks, paused=True
    )
    with b.process(root, module, args, sock, ppm) as q:
        initial(q, kind, True)
        count = inventory(q, folder, kernel, banks, markers=False)
        initial(q, kind, True)
    return {
        "board": kind,
        "public_banks": [b.label for b in banks],
        "registered": count,
        "bytes": sum(b.length for b in banks),
        "virtual_ns": 0,
        "tail_64_matched": True,
        "body_64_loaded": False,
    }


def mapping(root, module, profile, kind):
    folder = root / ("map-" + kind)
    folder.mkdir()
    # Fifteen bytes of ASCII per location, smaller than even the smallest
    # resource. Only in this paused experiment. Never start this CPU.
    for bank in profile.banks:
        marker = ("loader test " + bank.label + "\n").encode("ascii")
        s.need(len(marker) == 15 < bank.length, "标记长度不符。")
        inputs.private_file(folder / bank.name, marker)
    kernel = program(root, "idle")
    args, sock, _, ppm = p.argv(
        profile,
        kind,
        kind != "stock",
        folder,
        kernel,
        folder,
        profile.banks,
        paused=True,
    )
    empty = args.copy()
    pos = empty.index("-kernel")
    del empty[pos : pos + 2]
    missing = b.missing_application(root, empty, ppm)
    with b.process(root, module, args, sock, ppm) as q:
        initial(q, kind, kind != "stock")
        count = inventory(q, folder, kernel, profile.banks)
        initial(q, kind, kind != "stock")
    return {
        "board": kind,
        "kernel_absent": missing,
        "paused_markers": count,
        "marker_bytes_each": 15,
        "virtual_ns": 0,
    }


def wait(check, seconds):
    end = time.monotonic() + seconds
    while not check():
        s.need(time.monotonic() < end, "模拟外设等待超时。")
        time.sleep(0.012)


def cases():
    for kind in build.TESTED:
        for name in ("pose", "pointer", "single"):
            yield kind, False, name, None
        if kind == "stock":
            continue
        for name in ("pose", "pointer", *CONFIG):
            yield kind, True, name, None
        for i in range(6):
            yield kind, True, "twice", i


def sensor(root, module, profile, index, case):
    kind, enabled, name, flip = case
    folder = root / f"test-{index}"
    folder.mkdir()
    args, sock, _, ppm = p.argv(
        profile, kind, enabled, folder, program(root, name), folder, (), paused=True
    )
    with tempfile.TemporaryFile(dir=folder) as err:
        with b.process(root, module, args, sock, ppm, log=err) as q:
            initial(q, kind, enabled)
            q.cmd(
                "qom-set",
                {"path": "/machine", "property": b.POSE, "value": b.stimulus(flip)},
            )
            q.cmd("cont")
            wait(lambda: b.read_sensor(q)["writes"] > 0, 3)
            time.sleep(0.025)
            state = q.cmd("query-status")
            if state["running"]:
                q.cmd("stop")
            before = b.elapsed(q)
            data = b.read_sensor(q)
            s.need(
                before > 0
                and state["status"] in ("running", "debug")
                and not q.cmd("query-block")
                and not host.registered_loaders(q, folder, ()),
                "测试板运行状态异常。",
            )
            nacks = int(b.get(q, p.NACK + "s")) if kind != "stock" else 0
        err.seek(0)
        unknown = sum(line.startswith(b"Z9_UNKNOWN ") for line in err)
    return {
        "board": kind,
        "enabled": enabled,
        "program": name,
        "flip": flip,
        "status": state["status"],
        "virtual_ns": before,
        "unknown_lines": unknown,
        "nacks": nacks,
        **{k: data[k] for k in ("reads", "writes", "samples")},
    }


def receiver(root, module, profile, wrong, *, kind="bridge", cross=False, dialog=None):
    # This private record is recreated for each test. Never load a camera file.
    fw = root / "firmware"
    fw.mkdir(exist_ok=True)
    s.need(not list(fw.iterdir()), "按键实验不能使用任何相机输入。")
    folder = root / f"keys-{kind}-{cross}-{wrong}-{dialog}-{profile.tx_first}"
    use_legacy = kind == "timed"
    ordered = profile.local is not None and set(profile.local[1]) == {"timed"}
    available = DIALOGS | EARLY if ordered else DIALOGS
    s.need(
        not ordered or (use_legacy and (dialog == "historic" or dialog in EARLY)),
        "需要固定的发送顺序对照。",
    )
    s.need(
        dialog is None
        or (
            dialog in available
            and not cross
            and wrong is None
            and use_legacy == (dialog == "historic" or dialog in EARLY)
        ),
        "双向对照参数不符。",
    )
    reject = dialog in ("expect_mode_8", "expect_other_battery")
    count = sum(1 for k in available[dialog][:2] if k) if dialog else 0
    stalled = ordered and profile.tx_first != (dialog in EARLY)
    start = 4 + count
    machine = host.machine(module, folder)

    def draft(work):
        return p.argv(
            profile,
            kind,
            True,
            work,
            program(root, dialog or ("legacy" if use_legacy or cross else "receiver")),
            fw,
            (),
            paused=False,
        )

    args = draft(folder)[0]
    machine.binary = args[0]
    machine._build_argv = draft
    record = fw / "launch.json"
    inputs.private_file(
        record, json.dumps({"command": args, "control": "receiver"}).encode()
    )
    notices = host.PeripheralNotices(machine.stderr_log)
    try:
        started = time.monotonic()
        machine.start()
        if use_legacy:
            machine.selector57 = 0
        wait(lambda: machine.state == "running", 10)
        q = machine.qmp

        if ordered:
            s.need(
                b.get(q, p.TX_FIRST) is profile.tx_first, "先发后收选项与启动配置不符。"
            )

        def panel():
            return json.loads(b.get(q, "zr-mcu-state"))

        def acks():
            return b.read_sensor(q)["samples"]

        wait(lambda: acks() >= 1, 40 if use_legacy else 10)
        first = time.monotonic() - started
        delay = None
        if use_legacy:
            s.need(
                acks() == 1 and b.get(q, p.TIMING) is True, "第一帧或旧时序开关不符。"
            )
            wait(lambda: acks() >= 2, 10)
            delay = round(time.monotonic() - started - first, 3)
        order_state = {}
        if ordered:
            order_state["tx_first"] = profile.tx_first
        if stalled:
            # Opposite sides are waiting for a transfer in opposite directions.
            # Check the state twice with observable virtual-clock progress.
            expect = 5 if profile.tx_first else 2
            wait(lambda: panel()["state"] == expect, 5)
            first_state = panel()
            observation = navigation.initial_wait(q)
            s.need(
                observation is not None
                and observation["invitation"]
                == ("transmit" if profile.tx_first else "receive")
                and first_state == panel()
                and first_state["state"] == expect
                and acks() == first_state["rx_frames"] == 2
                and first_state["tx_frames"] == 0
                and first_state["rx_queued"] == (2 if profile.tx_first else 1),
                "方向不一致时的等待状态未复现。",
            )
            order_state.update(
                stalled_ns=observation["elapsed_ns"],
                waiting_state=expect,
                queued=first_state["rx_queued"],
            )
        elif cross:
            wait(lambda: panel()["rx_frames"] >= 3, 6)
            time.sleep(0.15)
            s.need(
                acks() == 2 and panel()["rx_frames"] == 3,
                "时钟标志反例没有停在第三帧。",
            )
        elif reject:
            wait(lambda: panel()["rx_frames"] >= start, 6)
            target = b.elapsed(q) + 100_000_000
            wait(lambda: b.elapsed(q) >= target, 5)
            s.need(
                acks() == 4 and panel()["tx_frames"] == 1, "错误应答预期未阻止按键。"
            )
        else:
            wait(lambda: acks() >= start, 10)
            s.need(
                panel()["rx_frames"] == acks() == start
                and panel()["tx_frames"] == count,
                "初始化与双向应答不符。",
            )
        holds = []
        keys = []
        steps = []
        for index, key in enumerate(() if cross or reject or stalled else p.TRACE):
            if index == wrong:
                key = "up" if key != "up" else "down"
            if use_legacy:
                holds.append(navigation.pulse(machine, key))
            else:
                machine.handle_key(key, "tap")
            keys.append(key)
            if index == wrong:
                wait(
                    lambda i=index: (
                        panel()["rx_frames"] >= 5 + 2 * i and not machine._key_sent
                    ),
                    6,
                )
                target = b.elapsed(q) + 90_000_000
                wait(lambda t=target: b.elapsed(q) >= t, 4)
                steps.append(acks())
                break
            wait(lambda i=index: acks() >= start + 2 + 2 * i, 8)
            steps.append(acks())
        c = navigation.counters(q)
        s.need(
            q.cmd("query-status") == b.READY
            and q.cmd("query-block") == []
            and len(q.cmd("query-cpus-fast")) == 4
            and not host.registered_loaders(q, fw, ())
            and not machine.held_keys
            and not machine._key_sent
            and not machine.firmware_fault
            and b.get(q, b.NONSTOP) is False,
            "按键接收端运行状态异常。",
        )
        result = {
            "board": kind,
            **({"dialog": dialog} if dialog else {}),
            **order_state,
            "cross": cross,
            "power_wall_s": round(first, 3),
            "battery_gap_s": delay,
            "held_ns": holds,
            "wrong_index": wrong,
            "sent": keys,
            "ack_totals": steps,
            "composed": machine.composed_frames,
            "orientation_counts_are_test_signals": True,
            "samples": acks(),
            **c,
        }
    finally:
        host.stop(machine)
        record.unlink()
    return {**result, **notices.result()}


ORDER_CASES = (
    (True, "early"),
    (False, "early"),
    (True, "historic"),
    (False, "historic"),
    (True, "early_reverse"),
)


def order_checks(local):
    before = time.monotonic()
    with s.dependencies() as (root, prepare, specs), host.isolated(root):
        profile = replace(compat.gui_profile(prepare, specs), local=local)
        compile_all(root, order=True)
        module = s.load(root / "zrui/server.py", "zr_d25_order")
        cases = [
            receiver(
                root,
                module,
                replace(profile, tx_first=first),
                None,
                kind="timed",
                dialog=name,
            )
            for first, name in ORDER_CASES
        ]
    return {
        "schema": "zr-d25-order/1",
        "binary_sha256": local[1],
        "cases": cases,
        "processes": len(cases),
        "elapsed_s": round(time.monotonic() - before, 3),
        "camera_files_opened": 0,
        "camera_application_started": False,
        "native_menu_confirmed": False,
        "recovered_historical_exchange": False,
    }


def dialogue(replay=False, *, local=None):
    """Probe the two request classes reported for D2.4 on an empty board."""
    profile = replace(p.read(), replay=replay, local=local)
    before = time.monotonic()
    with s.dependencies() as (root, _, _), host.isolated(root):
        compile_all(root, dialog=True)
        module = s.load(root / "zrui/server.py", "zr_d25_dialog")
        cases = [receiver(root, module, profile, None)]
        for name in DIALOGS:
            cases.append(
                receiver(
                    root,
                    module,
                    profile,
                    None,
                    dialog=name,
                    kind="timed" if name == "historic" else "bridge",
                )
            )
    return {
        "schema": "zr-d25-dialog/1",
        "rebuild": replay,
        "binary_sha256": local[1]
        if local
        else build.REBUILT
        if replay
        else build.TESTED,
        "cases": cases,
        "processes": len(cases),
        "elapsed_s": round(time.monotonic() - before, 3),
        "camera_files_opened": 0,
        "camera_application_started": False,
        "native_menu_confirmed": False,
        "recovered_historical_exchange": False,
    }


def run(replay=False, *, local=None):
    profile = replace(p.read(), replay=replay, local=local)
    before = time.monotonic()
    with s.dependencies() as (root, _, specs), host.isolated(root):
        compile_all(root)
        module = s.load(root / "zrui/server.py", "zr_d25_controls")
        registrations = [mapping(root, module, profile, k) for k in build.TESTED]
        public = [constants(root, module, profile, specs, k) for k in ("nack", "timed")]
        records = [
            sensor(root, module, profile, i, case) for i, case in enumerate(cases())
        ]
        signals = [receiver(root, module, profile, i) for i in (None, 0, 4, 9, 11)]
        signals.append(receiver(root, module, profile, None, cross=True))
        signals.append(receiver(root, module, profile, None, kind="timed"))
    return {
        "schema": "zr-d25-laboratory/2",
        "rebuild": replay,
        "public_checks": public,
        "binary_sha256": local[1]
        if local
        else build.REBUILT
        if replay
        else build.TESTED,
        "profile": [r.label for r in profile.banks],
        "loader_checks": registrations,
        "orientation": records,
        "key_transport": signals,
        "processes": 2 * len(registrations) + len(records) + len(signals) + len(public),
        "elapsed_s": round(time.monotonic() - before, 3),
        "camera_files_opened": 0,
        "camera_application_started": False,
        "native_menu_confirmed": False,
        "camera_features_verified": [],
    }
