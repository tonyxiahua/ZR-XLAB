"""Reproduce zr-gui's no-card failure and audit the board without guest execution."""

import json
import subprocess
import sys
import time
from pathlib import Path

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from dev.c200.native import host, inputs, screen
from dev.c200.native import source as s
from dev.c200.runtime import image

PAUSED = {"status": "prelaunch", "running": False}
SLOTS = ((False, False), (False, True), (True, False), (True, True))


def update_control(root, path):
    """Exercise only the pinned upstream whole-file identity rejection."""
    s.need(inputs.classify(path) == "official_update", "未找到已核对的原厂更新件。")
    target = root / "never-created"
    result = subprocess.run(
        [
            sys.executable,
            "-I",
            "-B",
            root / "tools/prepare_firmware.py",
            "--main",
            path,
            "--dump",
            root / "not-supplied",
            "--output",
            target,
        ],
        capture_output=True,
        stdin=subprocess.DEVNULL,
        timeout=15,
        cwd=root,
        env=s.CLEAN,
        check=False,
    )
    s.need(
        result.returncode == 2
        and b"--main is not" in result.stderr
        and not target.exists()
        and inputs.classify(path) == "official_update",
        "上游更新件对照结果异常。",
    )
    return {
        "updater_unchanged": True,
        "exit": result.returncode,
        "stage": "main_identity",
        "output_created": target.exists(),
    }


def environment(root, ppm):
    return dict(
        s.CLEAN,
        HOME=str(root),
        TMPDIR=str(root),
        ZR_LOG="quiet",
        ZR_SCANOUT_LIVE=str(ppm),
    )


def absent_control(root, argv, ppm, *, pcie):
    """Leave all ten loader declarations and the missing MAIN in the real command."""
    s.need(
        not (root / "firmware/main.bin").exists() and s.binary_ok(),
        "主机对照条件异常。",
    )
    result = subprocess.run(
        [*argv, "-S", *host.EXTRA],
        cwd=root,
        env=environment(root, ppm),
        capture_output=True,
        stdin=subprocess.DEVNULL,
        timeout=12,
        check=False,
    )
    match = (
        b"pcie-dbi-model requires bootstrap and explicit diagnostic port2 mask4"
        in result.stderr
        if pcie
        else b"Could not open" in result.stderr
        and b"/firmware/main.bin" in result.stderr
        and b"No such file" in result.stderr
    )
    s.need(
        result.returncode == 1 and match and not ppm.exists(),
        "缺少 MAIN 对照实验结果不符。",
    )
    return {
        "exit": result.returncode,
        "stopped_at": "pcie" if pcie else "missing_main",
        "lcd_file": ppm.exists(),
        "loaders": 10,
    }


def readback(q):
    def get(name):
        return q.cmd("qom-get", {"path": "/machine", "property": name})

    before = q.cmd("query-status")
    s.need(before == PAUSED, "模拟 CPU 未在启动前暂停。")
    version = q.cmd("query-version")["qemu"]
    scan = json.loads(get("engine1548-scanout-state"))
    models = {
        k: get(k)
        for k in (
            *host.PCI,
            host.SLOT_MASK,
            "pcie-empty-fixture",
            "zr-sd-card",
            "zr-sd-empty-fixture",
            "zr-ui-english-model",
            "zr-lens-attached",
            "zr-touch-model",
            "zr-mcu-peer-model",
            "zr-no-standby-model",
            "zr-boot-video",
            "zr-lens-af",
            "zr-pdaf-model",
        )
    }
    devices = q.cmd("query-block")
    s.need(all(d["inserted"]["drv"] == "raw" for d in devices), "出现意外存储类型。")
    result = {
        "version": ".".join(str(version[k]) for k in ("major", "minor", "micro")),
        "before": before,
        "models": models,
        "disks": sorted(d["device"] for d in devices),
        "cpus": len(q.cmd("query-cpus-fast")),
        "scanout": {
            k: scan[k] for k in ("active", "frames", "ticks", "panel_verified")
        },
        "after": q.cmd("query-status"),
    }
    s.need(result["after"] == PAUSED, "暂停状态发生变化。")
    return result


def paused_argv(root, original, sock, ppm):
    # This path is deliberately separate from host.start. No camera data,
    # no loader, no semihosting. QMP has read-only queries plus quit.
    stop = original.index("-icount") + 2
    argv = original[:stop]
    probe = root / "board-check.img"
    image.check_image(s.read(probe, limit=1024 * 1024))
    argv[argv.index("-kernel") + 1] = str(probe)
    s.need(
        s.binary_ok()
        and not any(x.startswith(("loader,", "-semihosting")) for x in argv)
        and not (root / "firmware/main.bin").exists()
        and not sock.exists()
        and not ppm.exists()
        and host.value(argv, "-kernel") == str(probe),
        "暂停检查不能使用相机资料。",
    )
    return [*argv, "-S", *host.EXTRA]


def public_options(root, original, specs):
    """Select just the three stock constant loaders. Never accept an arbitrary file."""
    options = []
    for ix, spec in enumerate(specs):
        path = root / "firmware" / spec.name
        if spec.source != "generated":
            s.need(s.size(path) is None, "暂停检查不能包含相机运行资源。")
            continue
        expected = inputs.public_template(spec)
        s.need(s.read(path, length=spec.length) == expected, "固定资源已变化。")
        option = original[original.index("-icount") + 3 + 2 * ix]
        s.need(
            option.startswith(f"loader,file={path},")
            and option.endswith(",force-raw=on"),
            "固定资源不在标准加载项中。",
        )
        options.extend(("-device", option))
    s.need(len(options) == 6, "需要三项公开固定资源。")
    return options


def loader_readback(q, folder, specs):
    """Check the live QEMU object model. Do not read guest memory."""
    public = [r for r in specs if r.source == "generated"]
    s.need(len(public) == 3, "固定项清单不符。")
    confirmed = host.registered_loaders(q, folder, public)
    s.need(q.cmd("query-status") == PAUSED, "暂停状态变化。")
    return confirmed


def paused_control(module, root, original, sock, ppm, *, public_specs=None):
    argv = paused_argv(root, original, sock, ppm)
    if public_specs is not None:
        argv.extend(public_options(root, original, public_specs))
    with subprocess.Popen(
        argv,
        cwd=root,
        env=environment(root, ppm),
        stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        start_new_session=True,
    ) as proc:
        q = module.QMPClient(sock)
        try:
            until = time.monotonic() + 10
            while (
                proc.poll() is None and not sock.exists() and time.monotonic() < until
            ):
                time.sleep(0.01)
            s.need(proc.poll() is None and sock.exists(), "板级初始化中断。")
            q.connect(timeout_s=5)
            result = readback(q)
            if public_specs is not None:
                result["confirmed"] = loader_readback(
                    q, root / "firmware", public_specs
                )
            try:
                q.cmd("quit")
            except (OSError, EOFError):
                pass
            result["exit"] = proc.wait(timeout=6)
            result["lcd_file"] = ppm.exists()
            return result
        finally:
            q.close()
            if proc.poll() is None:
                proc.terminate()
                try:
                    proc.wait(timeout=3)
                except subprocess.TimeoutExpired:
                    proc.kill()
                    proc.wait()


def public_controls(root, module, config, specs):
    """Run after the missing-file tests, with only the public constants present."""
    folder = root / "firmware"
    for spec in specs:
        if spec.source == "generated":
            inputs.private_file(folder / spec.name, inputs.public_template(spec))
    trials = []
    for cf, sd in SLOTS:
        work = root / f"public-{int(cf)}-{int(sd)}"
        m = host.machine(module, work, cf=cf, sd=sd)
        argv, sock, _, ppm = m._build_argv(work)
        host.validate(argv, config, root, work, cf=cf, sd=sd)
        observed = paused_control(module, root, argv, sock, ppm, public_specs=specs)
        trials.append({"cf": cf, "sd": sd, **observed})
    return {
        "trials": trials,
        "files": {
            spec.name: {
                "bytes": spec.length,
                "sha256": s.digest(folder / spec.name, length=spec.length),
            }
            for spec in specs
            if spec.source == "generated"
        },
    }


def loader_controls(root, module, config, specs):
    """Stop each stock loader at a deliberately absent file, CPU paused.

    This is a path/argument check, not a test of the missing contents.
    A failed QEMU process can leave its socket behind, so each run has
    a fresh directory and the result depends on its exit and error.
    """
    checks = {}
    for ix, spec in enumerate(specs):
        work = root / f"slot-{ix}"
        m = host.machine(module, work)
        argv, sock, _, ppm = m._build_argv(work)
        host.validate(argv, config, root, work)
        paused = paused_argv(root, argv, sock, ppm)
        path = root / "firmware" / spec.name
        target = str(path).encode()
        option = argv[argv.index("-icount") + 3 + 2 * ix]
        s.need(
            f"file={path}," in option and not path.exists(), "资源路径需要独立复核。"
        )
        result = subprocess.run(
            [*paused, "-device", option],
            cwd=root,
            env=environment(root, ppm),
            capture_output=True,
            stdin=subprocess.DEVNULL,
            timeout=10,
            check=False,
        )
        matched = (
            b"Cannot load specified image " + target in result.stderr
            and b"Could not open '" + target + b"'" in result.stderr
            and b"No such file or directory" in result.stderr
        )
        s.need(
            matched and result.returncode == 1 and not ppm.exists(),
            "资源缺失对照不符。",
        )
        checks[spec.name] = {
            "origin": spec.source,
            "exit": result.returncode,
            "path_matched": matched,
            "lcd_file": ppm.exists(),
        }
    return checks


def server_control(root, module, config):
    """Exercise the real server lifecycle with a deliberately paused board."""
    m = host.machine(module, root / "paused")
    original = m._build_argv

    def pause(work):
        argv, sock, serial, ppm = original(work)
        host.validate(argv, config, root, work)
        return paused_argv(root, argv, sock, ppm), sock, serial, ppm

    m._build_argv = pause
    try:
        m.start()
        proc = m.proc
        until = time.monotonic() + 12
        while m.state == "starting" and time.monotonic() < until:
            time.sleep(0.04)
        s.need(m.state == "running" and proc.poll() is None, "前端检查未能连接。")
        status = m.qmp.cmd("query-status")
        s.need(status == PAUSED, "独立测试板没有暂停。")
        try:
            screen.camera_clock(m)
        except s.Stop:
            rejected = True
        else:
            rejected = False
        result = {
            "frontend": m.state,
            "qmp": status,
            "seq": m.frame_seq,
            "composed": m.composed_frames,
            "sample_rejected": rejected,
        }
    finally:
        host.stop(m)
    return dict(
        result,
        closed=m.state,
        exit=proc.returncode,
        live_threads=sum(t.is_alive() for t in m._threads),
    )


def template(root, prepare, specs):
    """Build a disposable command for paths that intentionally do not exist."""
    folder = root / "firmware"
    folder.mkdir(mode=0o700)
    argv = inputs.canonical(prepare, specs, folder, folder / "main.bin")
    record = folder / "launch.json"
    inputs.private_file(record, json.dumps({"command": argv}).encode())
    s.need(
        inputs.inspect_record(record, prepare, specs)
        == ("standard", folder / "main.bin"),
        "上游启动配置不能往返核对。",
    )
    bars = prepare.color_bars()
    s.need(len(bars) == s.BARS_SIZE and s.sha(bars) == s.BARS, "标准色条不匹配。")
    inputs.private_file(folder / "bars.raw", bars)
    inputs.private_file(root / "board-check.img", image.compile_image())
    return argv


def slot_trial(root, stock, fixed, config, cf, sd):
    def setup(mod, suffix):
        work = root / f"run-{int(cf)}-{int(sd)}-{suffix}"
        obs = host.machine(mod, work, cf=cf, sd=sd)
        args, sock, _, ppm = obs._build_argv(work)
        props = host.validate(
            args, config, root, work, cf=cf, sd=sd, stock=mod is stock
        )
        return args, sock, ppm, props

    a, _, old_ppm, old = setup(stock, "a")
    b, _, new_ppm, new = setup(fixed, "b")
    changed = sorted(k for k in old.keys() | new.keys() if old.get(k) != new.get(k))
    before = absent_control(root, a, old_ppm, pcie=not cf)
    after = absent_control(root, b, new_ppm, pcie=False)
    args, sock, ppm, _ = setup(fixed, "pause")
    return {
        "cf": cf,
        "sd": sd,
        "changed_properties": changed,
        "original": before,
        "fixed": after,
        "fixed_argc": len(b),
        "fixed_properties": len(new),
        "paused_board": paused_control(fixed, root, args, sock, ppm),
    }


def audit(update):
    with s.dependencies() as (root, prepare, specs), host.isolated(root):
        control = update_control(root, update)
        argv = template(root, prepare, specs)
        stock = s.load(root / "zrui/stock.py", "zr_baseline")
        fixed = s.load(root / "zrui/server.py", "zr_revised")
        test = root / "tests/launch-fixture.json"
        case = inputs.inspect_record(test, prepare, specs)[0]
        counts = {
            kind: sum(r.source == kind for r in specs)
            for kind in ("main", "generated", "factory")
        }
        return {
            "schema": "zr-native-board/2",
            "gui": s.COMMIT,
            "fix": s.GUI_FIX,
            "binary": s.digest(s.BIN),
            "paused_program": s.digest(root / "board-check.img"),
            "updater_test": control,
            "fixture": case,
            "stock_profile": {
                "arguments": len(argv),
                "unique_properties": len(host.properties(argv)),
                "assigned_properties": len(host.value(argv, "-M").split(",")) - 1,
                "loaders": len(specs),
                "resources_by_origin": counts,
                "total_bytes": sum(r.length for r in specs),
                "factory_body_bytes": sum(
                    r.body_length for r in specs if r.source == "factory"
                ),
                "bars_bytes": s.size(root / "firmware/bars.raw"),
            },
            "trials": [
                slot_trial(root, stock, fixed, argv, cf, sd) for cf, sd in SLOTS
            ],
            "frontend_control": server_control(root, fixed, argv),
            "missing_loader_checks": loader_controls(root, fixed, argv, specs),
            "public_loader_checks": public_controls(root, fixed, argv, specs),
            "camera_guest_executed": False,
            "native_menu_confirmed": False,
            "camera_features_verified": [],
        }


if __name__ == "__main__":
    data = audit(Path.home() / "Downloads/ZR__0200.bin")
    print(json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True))
