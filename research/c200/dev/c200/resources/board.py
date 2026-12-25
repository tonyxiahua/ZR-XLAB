"""Only fixed, self-contained ARM programs may run here. No guest data access."""

import contextlib
import json
import re
import struct
import subprocess
import tempfile
import time
from pathlib import Path

from dev.c200.native import host, inputs, probe
from dev.c200.native import source as s
from dev.c200.resources import lineage
from dev.c200.runtime import image

HERE = Path(__file__).resolve().parent
SOURCE = {
    "idle": "b74608950939530407d6bd59925ae9b12ddfd1c756f273706ffe145a39639abd",
    "pose": "756386a56703caa3579c6680602f5667661575a67c23d8bae9d26300c57bea66",
    "pointer": "fa6f286f9e0658ebcc8482d3a6b8189fd4d3670d0aa4bc1ab6559e28083f2e26",
}
IMAGES = {
    "idle": (8, "96071cfaa6697bd2bad4c87ec8f2a376a506f3e7352dfb2f11968de78242644f"),
    "pose": (128, "3dfa537e055cede58196ee1a7fa97a243841a62369e175896b05be6111d8a3d2"),
    "pointer": (72, "553dadb58a0bf84b3265366a298aaa0187c7203e2f22f0f8dd3c4277704a5b0c"),
}
MIN_NS = 2_000_000
LV = "zr-nor-lv-section-model"
POSE = "zr-orientation-input"
FRAMED = "zr-nor-lv-section-framed"
NONSTOP = "zr-nonstop-unknown"
READY = {"status": "running", "running": True}
STOPPED = {"status": "paused", "running": False}


def check_program(path, kind):
    length, digest = IMAGES[kind]
    s.need(s.digest(path, length=length) == digest, "仅能使用固定的自写 ARM 程序。")


def compile_programs(root, *, upstream_board=None):
    # The simulator's public virtual I2C model is the sole source of this address.
    if upstream_board is None:
        source = lineage.pinned(lineage.BOARD)
    else:
        from dev.c200.d25 import build

        s.need(
            type(upstream_board) is bytes and s.sha(upstream_board) == build.ORIGINAL,
            "上游模拟器板级源码与固定版本不符。",
        )
        source = upstream_board.decode()
    block = source[
        source.index("static int i2c_channel(") : source.index(
            "static void i2c_update_irq("
        )
    ]
    bus = int(re.search(r"addr < (0x[0-9a-f]+)", block)[1], 0) + 3 * 0x400
    for kind, pin in SOURCE.items():
        name = kind + ".S"
        raw = s.read(HERE / name, limit=4096)
        s.need(s.sha(raw) == pin, "自测程序源码版本不匹配。")
        inputs.private_file(root / name, raw)
        obj = kind + ".o"
        test = kind + ".img"
        for cmd in [
            [
                image.CLANG,
                "--target=aarch64-none-elf",
                "-DVIRTUAL_SENSOR=" + hex(bus),
                "-c",
                name,
                "-o",
                obj,
            ],
            [
                Path(image.CLANG).with_name("llvm-objcopy"),
                "--only-section=.text",
                "-O",
                "binary",
                obj,
                test,
            ],
        ]:
            subprocess.run(
                cmd,
                cwd=root,
                env=s.CLEAN,
                stdin=subprocess.DEVNULL,
                check=True,
                timeout=12,
                capture_output=True,
            )
        (root / test).chmod(0o400)
        check_program(root / test, kind)


def input_files(root, prepare, specs):
    fw = root / "firmware"
    fw.mkdir(mode=0o700)
    config = inputs.canonical(prepare, specs, fw, fw / "main.bin")
    inputs.private_file(fw / "launch.json", json.dumps({"command": config}).encode())
    bars = prepare.color_bars()
    s.need(s.sha(bars) == s.BARS, "上游色条输入改变。")
    inputs.private_file(fw / "bars.raw", bars)
    for spec in specs:
        if spec.source == "generated":
            inputs.private_file(fw / spec.name, inputs.public_template(spec))
    return config


def arguments(root, module, config, specs, index, kind, live, public):
    folder = root / "firmware"
    expected = {"launch.json", "bars.raw"} | {
        r.name for r in specs if r.source == "generated"
    }
    s.need(
        {p.name for p in folder.iterdir()} == expected and len(expected) == 5,
        "隔离测试目录含额外资源。",
    )
    work = root / f"trial-{index}"
    machine = host.machine(module, work)
    raw, sock, _, ppm = machine._build_argv(work)
    props = host.validate(raw, config, root, work)
    s.need(props.get(LV) == "on" and s.binary_ok(), "板型及实时取景配置不符。")
    argv = raw[: raw.index("-icount") + 2]
    i = argv.index("-kernel")
    if kind is None:
        del argv[i : i + 2]
    else:
        kernel = root / (kind + ".img")
        check_program(kernel, kind)
        argv[i + 1] = str(kernel)
    if not live:
        m = argv.index("-M") + 1
        s.need(argv[m].count(LV + "=on") == 1, "实时取景开关不唯一。")
        argv[m] = argv[m].replace(LV + "=on", LV + "=off")
    argv += ["-S", *host.EXTRA]
    if public:
        argv.extend(probe.public_options(root, raw, specs))
    s.need(
        argv.count("-device") == int(public) * 3
        and not any(
            x.startswith(("-drive", "-semihosting", "-qtest", "-gdb", "-bios"))
            for x in argv
        )
        and not sock.exists()
        and not ppm.exists(),
        "自测程序不接收外部输入。",
    )
    return argv, sock, ppm


def missing_application(root, argv, ppm):
    s.need("-kernel" not in argv and "-S" in argv, "空启动对照条件不符。")
    proc = subprocess.run(
        argv,
        cwd=root,
        env=probe.environment(root, ppm),
        capture_output=True,
        stdin=subprocess.DEVNULL,
        timeout=10,
        check=False,
    )
    s.need(
        proc.returncode == 1
        and b"nikon-z9-lab requires the verified eg1990 payload via -kernel"
        in proc.stderr
        and not ppm.exists(),
        "无应用对照与共享板型的报错不符。",
    )
    return {
        "loaders": argv.count("-device"),
        "exit": proc.returncode,
        "stopped_at": "no_kernel",
        "lcd": ppm.exists(),
    }


@contextlib.contextmanager
def process(root, module, argv, sock, ppm, *, log=subprocess.DEVNULL):
    with subprocess.Popen(
        argv,
        cwd=root,
        env=probe.environment(root, ppm),
        stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL,
        stderr=log,
        start_new_session=True,
    ) as proc:
        q = module.QMPClient(sock)
        try:
            deadline = time.monotonic() + 6
            while (
                proc.poll() is None
                and not sock.exists()
                and time.monotonic() < deadline
            ):
                time.sleep(0.01)
            s.need(proc.poll() is None and sock.exists(), "自测板没有就绪。")
            q.connect(timeout_s=4)
            yield q
            try:
                q.cmd("quit")
            except (OSError, EOFError):
                pass
            s.need(
                proc.wait(timeout=6) == 0 and not ppm.exists(),
                "自测意外退出或产生画面。",
            )
        finally:
            q.close()
            if proc.poll() is None:
                proc.terminate()
                try:
                    proc.wait(timeout=3)
                except subprocess.TimeoutExpired:
                    proc.kill()
                    proc.wait()


def missing_resource(root, config, specs, target, argv, ppm):
    """Negative control only. The selected resource path must not exist."""
    s.need(
        target.source == "factory" and argv.count("-device") == 3 and "-S" in argv,
        "资源缺件对照无效。",
    )
    path = root / "firmware" / target.name
    index = specs.index(target)
    descriptor = config[config.index("-icount") + 3 + index * 2]
    s.need(
        s.size(path) is None and descriptor.startswith(f"loader,file={path},"),
        "缺件对照不能读取机身资料。",
    )
    result = subprocess.run(
        [*argv, "-device", descriptor],
        cwd=root,
        env=probe.environment(root, ppm),
        stdin=subprocess.DEVNULL,
        capture_output=True,
        timeout=10,
        check=False,
    )
    s.need(
        result.returncode == 1
        and b"Cannot load specified image " + bytes(path) in result.stderr
        and b"No such file" in result.stderr
        and not ppm.exists(),
        "缺件文件定位失败。",
    )
    return {"exit": result.returncode, "named_missing_file": True, "lcd": ppm.exists()}


def stimulus(flip):
    data = bytearray(struct.pack("<hhh", 13, 17, -21))
    if flip is not None:
        s.need(type(flip) is int and 0 <= flip < 6, "样本位置越界。")
        data[flip] ^= 1
    return data.hex()


def get(q, key):
    return q.cmd("qom-get", {"path": "/machine", "property": key})


def count_loaders(q, folder, specs, public):
    if public:
        return len(probe.loader_readback(q, folder, specs))
    rows = q.cmd("qom-list", {"path": "/machine/peripheral-anon"})
    s.need(
        not any(row["type"] == "child<loader>" for row in rows),
        "无加载项对照含有额外设备。",
    )
    return 0


def registration(tree, roms, root, specs, kind, public):
    """Verify QEMU's own map and registered files without inspecting any bytes."""
    spans = re.findall(
        r"([0-9a-f]+)-([0-9a-f]+) \(prio 0, romd\): z9\.main-image\b", tree
    )
    s.need(len(spans) == 1, "映射表中的主存储区不唯一。")
    lo, hi = (int(v, 16) for v in spans[0])
    covered = sum(lo <= r.address and r.address + r.length - 1 <= hi for r in specs)
    s.need(
        hi - lo + 1 == 128 * 1024**2 and covered == len(specs) == 10,
        "模拟器资源区间与清单不一致。",
    )
    pattern = (
        r'addr=(?:0x)?([0-9a-f]+)\s+size=(?:0x)?([0-9a-f]+)\s+mem=ram\s+name="([^"]+)"'
    )
    entries = re.findall(pattern, roms)
    expected = {
        str(root / "firmware" / r.name): (r.address, r.length)
        for r in specs
        if public and r.source == "generated"
    }
    program = str(root / (kind + ".img"))
    s.need(
        len(entries) == len(roms.splitlines()) == len(expected) + 1, "登记项数量不符。"
    )
    loaded = False
    for address, size, file in entries:
        if file == program:
            s.need(
                not loaded and int(size, 16) == IMAGES[kind][0], "诊断程序登记不符。"
            )
            loaded = True
        else:
            s.need(
                expected.pop(file, None) == (int(address, 16), int(size, 16)),
                "非预期的已登记文件。",
            )
    s.need(loaded and not expected, "登记表不完整。")
    return {
        "storage_bytes": hi - lo + 1,
        "mapped_ranges": covered,
        "files_including_diagnostic": len(entries),
        "camera_files": 0,
    }


def check_map(q, root, specs, kind, public):
    # Two constant, read-only inventory requests on our prelaunch diagnostic.
    tree = q.cmd("human-monitor-command", {"command-line": "info mtree -f"})
    roms = q.cmd("human-monitor-command", {"command-line": "info roms"})
    return registration(tree, roms, root, specs, kind, public)


def read_sensor(q):
    return json.loads(get(q, "zr-orientation-state"))


def elapsed(q):
    return json.loads(get(q, "runtime-clock-state"))["virtual_ns"]


def verify_observation(q, root, specs, public, sensor, framed):
    """Exercise the exact live entry point's reader against virtual devices."""
    available = [r for r in specs if public and r.source == "generated"]
    observed = host.device_summary(q, root / "firmware", available)
    s.need(
        observed
        == {
            "loaders_confirmed": sorted(r.name for r in available),
            "orientation": {k: sensor[k] for k in ("reads", "samples", "writes")},
            "lv_framed": framed,
            "firmware_resource_reads": "unmeasured",
        },
        "入口和独立的设备读数不一致。",
    )
    return True


def observe(root, module, specs, args, kind, live, public, flip):
    argv, sock, ppm = args
    path = root / (kind + ".img")
    check_program(path, kind)
    s.need(
        host.value(argv, "-kernel") == str(path) and "-S" in argv and s.binary_ok(),
        "只能运行本轮固定自测。",
    )
    with process(root, module, argv, sock, ppm) as q:
        s.need(
            q.cmd("query-status") == probe.PAUSED and elapsed(q) == 0,
            "模型没有从零时钟开始。",
        )
        count = count_loaders(q, root / "firmware", specs, public)
        inventory = check_map(q, root, specs, kind, public)
        sensor = read_sensor(q)
        start = get(q, FRAMED)
        s.need(
            all(sensor[k] == 0 for k in ("samples", "reads", "writes"))
            and start is False,
            "测试状态未清空。",
        )
        request = stimulus(flip)
        q.cmd("qom-set", {"path": "/machine", "property": POSE, "value": request})
        s.need(
            get(q, POSE) == read_sensor(q)["sample_hex"] == request, "样本设置不一致。"
        )
        q.cmd("cont")
        deadline = time.monotonic() + 4
        while elapsed(q) < MIN_NS and time.monotonic() < deadline:
            time.sleep(0.003)
        s.need(q.cmd("query-status") == READY, "诊断时钟未运行。")
        q.cmd("stop")
        s.need(q.cmd("query-status") == STOPPED, "无法停止自测。")
        delta = elapsed(q)
        sensor = read_sensor(q)
        result = {
            "program": kind,
            "flip": flip,
            "public_loaders": count,
            "inventory": inventory,
            "clock_ns": delta,
            "lv_model": get(q, LV),
            "framed_before": start,
            "framed_after": get(q, FRAMED),
            "sensor": {
                key: sensor[key]
                for key in (
                    "reads",
                    "samples",
                    "writes",
                    "enabled",
                    "physical_protocol_verified",
                    "identity_verified",
                )
            },
            "frames": json.loads(get(q, "engine1548-scanout-state"))["frames"],
            "cpus": len(q.cmd("query-cpus-fast")),
        }
        s.need(delta >= MIN_NS and result["lv_model"] is live, "测试条件不符。")
        result["device_readback"] = verify_observation(
            q, root, specs, public, sensor, result["framed_after"]
        )
    return result


def controls():
    """One idle, one matching read and six byte changes per model combination."""
    for public in (False, True):
        for live in (False, True):
            yield "idle", live, public, None
            for flip in [None, *range(6)]:
                yield "pose", live, public, flip


def sensor_policy(root, module, specs, args, kind, strict, public):
    """Compare the GUI default to strict QEMU on two self-authored bus requests.

    The historical note reports the next register after bank selection, but
    does not establish the requested length. This is a single-byte test only.
    """
    argv, sock, ppm = args
    s.need(kind in ("pointer", "pose"), "总线对照程序不匹配。")
    ix = argv.index("-M") + 1
    s.need(argv[ix].count(NONSTOP + "=on") == 1, "前端未知访问模式不符。")
    if strict:
        argv[ix] = argv[ix].replace(NONSTOP + "=on", NONSTOP + "=off")
    path = root / (kind + ".img")
    check_program(path, kind)
    s.need(
        host.value(argv, "-kernel") == str(path) and "-S" in argv and s.binary_ok(),
        "总线对照只运行固定自测程序。",
    )
    with tempfile.TemporaryFile(dir=root) as err:
        with process(root, module, argv, sock, ppm, log=err) as q:
            s.need(
                q.cmd("query-status") == probe.PAUSED
                and elapsed(q) == 0
                and get(q, NONSTOP) is (not strict)
                and get(q, LV) is True,
                "总线自测的初始状态不符。",
            )
            n = count_loaders(q, root / "firmware", specs, public)
            inventory = check_map(q, root, specs, kind, public)
            s.need(
                all(read_sensor(q)[k] == 0 for k in ("samples", "reads", "writes")),
                "姿态模型未清空。",
            )
            q.cmd(
                "qom-set",
                {"path": "/machine", "property": POSE, "value": stimulus(None)},
            )
            s.need(get(q, POSE) == stimulus(None), "三轴输入未设定。")
            q.cmd("cont")
            deadline = time.monotonic() + 4
            while time.monotonic() < deadline:
                status = q.cmd("query-status")
                if not status["running"] or elapsed(q) >= MIN_NS:
                    break
                time.sleep(0.003)
            s.need(
                status in (READY, {"status": "debug", "running": False}),
                "总线自测时钟异常。",
            )
            if status["running"]:
                q.cmd("stop")
                s.need(
                    q.cmd("query-status") == STOPPED and elapsed(q) >= MIN_NS,
                    "总线自测时钟未推进。",
                )
            sensor = read_sensor(q)
            s.need(
                sensor["bank"] == 0
                and sensor["pointer"] == (119 if kind == "pointer" else 37)
                and sensor["enabled"] is True
                and sensor["identity_verified"] is False
                and sensor["physical_protocol_verified"] is False,
                "姿态模型没有到达预期位置。",
            )
            result = {
                "program": kind,
                "strict": strict,
                "public_loaders": n,
                "inventory": inventory,
                "observed": status,
                "clock_advanced": elapsed(q) > 0,
                "device_readback": verify_observation(
                    q, root, specs, public, sensor, get(q, FRAMED)
                ),
                "sensor": {k: sensor[k] for k in ("reads", "samples", "writes")},
                "frames": json.loads(get(q, "engine1548-scanout-state"))["frames"],
            }
        # Exercise the same upstream log ring as a real session, with no user data.
        log = module.LogBuffer(maxlen=1)
        notices = host.PeripheralNotices(log)
        err.seek(0)
        lines = err.read(8193)
        s.need(len(lines) <= 8192, "自测日志超出预期。")
        for line in lines.decode().splitlines():
            log.append(line)
        result["peripheral_log"] = notices.result()
    return result


def run():
    s.need(
        'MACHINE_TYPE_NAME("nikon-z9-lab")' in lineage.pinned(lineage.ZR),
        "共享板型声明发生变化。",
    )
    with s.dependencies() as (root, p, specs), host.isolated(root):
        compile_programs(root)
        config = input_files(root, p, specs)
        module = s.load(root / "zrui/server.py", "zr_model_checks")

        def args(index, kind, live, public):
            return arguments(root, module, config, specs, index, kind, live, public)

        absent = []
        for public in (False, True):
            argv, _, ppm = args(f"none-{int(public)}", None, True, public)
            absent.append(missing_application(root, argv, ppm))
        missing = {}
        for i, spec in enumerate(specs):
            if spec.source != "factory":
                continue
            argv, _, ppm = args(f"absent-{i}", "idle", True, True)
            missing[spec.name] = missing_resource(root, config, specs, spec, argv, ppm)
        trials = []
        for ix, (kind, live, public, flip) in enumerate(controls()):
            call = args(ix, kind, live, public)
            trials.append(observe(root, module, specs, call, kind, live, public, flip))
        policies = []
        for public in (False, True):
            for strict in (False, True):
                for kind in ("pose", "pointer"):
                    call = args("bus-" + str(len(policies)), kind, True, public)
                    policies.append(
                        sensor_policy(root, module, specs, call, kind, strict, public)
                    )
        return {
            "schema": "zr-resource-board/2",
            "qemu_sha256": s.QEMU,
            "frontend": s.GUI_FIX,
            "programs": {k: digest for k, (_, digest) in IMAGES.items()},
            "no_application": absent,
            "absent_body_files": missing,
            "model_checks": trials,
            "bus_checks": policies,
            "camera_program_executed": False,
            "native_menu_confirmed": False,
            "camera_features_verified": [],
        }
