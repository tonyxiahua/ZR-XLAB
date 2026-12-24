"""Isolated, reproducible zr-gui use. No HTTP listener or external control channel."""

import contextlib
import json
import os
from pathlib import Path

from . import inputs
from . import source as s

PCI = (
    "pcie-dbi-model",
    "pcie-ram-dma-input",
    "pcie-image-ram-dma-input",
    "pcie-intx-model",
)
SLOT_MASK = "pcie-link-diagnostic-mask"
EXTRA = ("-no-user-config", "-nodefaults", "-nic", "none")
CLOCK = "shift=0,sleep=on"
EXTRAS_SHA = "fda5a89ad2d0ebfc47c8c3c36bf698323565635a8c3f73014c28721d35150f75"


class PeripheralNotices:
    """Count lines before the upstream ring rotates. Do not export log text."""

    def __init__(self, log):
        self.lines = 0
        self.continued = 0
        append = log.append

        def observe(line):
            if line.startswith("Z9_UNKNOWN "):
                self.lines += 1
                self.continued += int(line.rstrip().endswith(" (nonstop)"))
            append(line)

        log.append = observe

    def result(self):
        # The GUI board only prints the first 32 continued events.
        return {"unknown_lines": self.lines, "continued_lines": self.continued}


def registered_loaders(q, folder, specs):
    """Check QOM registrations, without reading any guest memory or device content."""
    expected = {str(folder / r.name): r for r in specs}
    s.need(len(expected) == len(specs), "资源加载声明重复。")
    base = "/machine/peripheral-anon"
    confirmed = []
    for item in q.cmd("qom-list", {"path": base}):
        if item["type"] != "child<loader>":
            continue
        name = item["name"]
        s.need(
            isinstance(name, str) and name not in ("", ".", "..") and "/" not in name,
            "加载器名称无效。",
        )

        def get(key, node=base + "/" + name):
            return q.cmd("qom-get", {"path": node, "property": key})

        spec = expected.pop(get("file"), None)
        s.need(spec is not None, "发现未登记或重复的资源加载器。")
        addr = get("addr")
        s.need(
            type(addr) is int
            and addr == spec.address
            and get("force-raw") is True
            and get("realized") is True,
            "资源加载器的登记状态不一致。",
        )
        confirmed.append(spec.name)
    s.need(not expected, "资源加载器缺失。")
    return sorted(confirmed)


def device_summary(q, folder, specs):
    """Observe the public peripheral model only. Never infer guest resource use."""
    names = registered_loaders(q, folder, specs)

    def prop(key):
        return q.cmd("qom-get", {"path": "/machine", "property": key})

    current = json.loads(prop("zr-orientation-state"), object_pairs_hook=inputs.unique)
    counts = {key: current[key] for key in ("reads", "writes", "samples")}
    framed = prop("zr-nor-lv-section-framed")
    s.need(
        all(type(n) is int and 0 <= n < 2**64 for n in counts.values())
        and counts["samples"] <= counts["reads"]
        and type(framed) is bool,
        "无法核对设备状态。",
    )
    return {
        "loaders_confirmed": names,
        "orientation": counts,
        "lv_framed": framed,
        "firmware_resource_reads": "unmeasured",
    }


def session_summary(m, folder, specs):
    """A failed observation must neither suppress the menu result nor block cleanup."""
    if not m.qmp or not m.proc or m.proc.poll() is not None:
        return {"status": "unavailable"}
    try:
        return {"status": "observed", **device_summary(m.qmp, folder, specs)}
    except s.Stop:
        return {"status": "mismatch"}
    except Exception:  # noqa: BLE001 - QMP may close with the guest, never expose its data
        return {"status": "unavailable"}


@contextlib.contextmanager
def isolated(root):
    """Use in the dedicated CLI process only, before starting any threads."""
    old_cwd, old_env, old_mask = Path.cwd(), os.environ.copy(), os.umask(0o077)
    try:
        os.chdir(root)
        os.environ.clear()
        os.environ.update(
            s.CLEAN,
            HOME=str(root),
            TMPDIR=str(root),
            ZRUI_SCENE="fixture",
            ZRUI_KEEP_STANDBY="1",
            ZRUI_PHOTO_NO_STANDBY="0",
            ZRUI_NO_BINARY_COPY="1",
            ZRUI_LENS_AF="0",
            ZRUI_PDAF="0",
            ZRUI_RUN_RECORD=str(root / "firmware/launch.json"),
        )
        yield
    finally:
        os.environ.clear()
        os.environ.update(old_env)
        os.chdir(old_cwd)
        os.umask(old_mask)


def machine(module, folder, *, cf=False, sd=False):
    """Optional temporary media are exclusively for the paused host test."""
    folder.mkdir(mode=0o700)
    card = folder / "cf.raw"
    for enabled, file in ((cf, card), (sd, folder / "microsd-card.raw")):
        if enabled:
            with file.open("xb") as f:
                f.truncate(128 * 1024 * 1024)
    os.environ["ZRUI_SD_CARD"] = str(int(sd))
    m = module.ZRNativeMachine(
        str(s.BIN),
        folder,
        english=False,
        lens_attached=False,
        card_inserted=cf,
        card_path=card,
    )
    m.boot_mode = "photo"
    m.persist_settings = False
    m.icount = CLOCK
    # No REC, so disable the upstream background guest-memory REC poll.
    # The navigation path uses LCD evidence and QMP machine state only.
    m._read_rec_state = lambda: ""
    s.need(
        not m.direct_video and not m.boot_preset and not m.english, "启动偏好未隔离。"
    )
    return m


def value(argv, flag):
    s.need(argv.count(flag) == 1 and argv[-1] != flag, "启动参数缺失或重复。")
    return argv[argv.index(flag) + 1]


def properties(argv):
    name, *pairs = value(argv, "-M").split(",")
    s.need(name == "nikon-zr-lab", "机型不匹配。")
    props = {}
    for item in pairs:
        key, eq, val = item.partition("=")
        s.need(eq and key and val and props.get(key, val) == val, "机型参数冲突。")
        props[key] = val
    return props


def validate(argv, config, root, work, *, cf=False, sd=False, stock=False):
    """Assert the complete argv after zrui processing; no user options or devices."""
    props = properties(argv)
    removed = set()
    if not cf:
        removed.add(SLOT_MASK)
        if not stock:
            removed.update(PCI)
    if sd:
        removed.add("zr-sd-empty-fixture")
    base = ",".join(
        x for x in value(config, "-M").split(",") if x.partition("=")[0] not in removed
    )
    if sd:
        base += ",zr-sd-card=on,zr-sd-drive=zrsd"
    models = value(argv, "-M")
    s.need(
        models.startswith(base) and s.sha(models[len(base) :].encode()) == EXTRAS_SHA,
        "启动机型含有意外参数。",
    )
    s.need(
        props["statistics-raw"] == str(root / "firmware/bars.raw")
        and props["pcie-empty-fixture"] == "on"
        and props.get(SLOT_MASK, "0") == ("4" if cf else "0")
        and all(props.get(k, "off") == ("on" if cf or stock else "off") for k in PCI)
        and props.get("zr-sd-empty-fixture", "off") == ("off" if sd else "on")
        and props.get("zr-sd-card", "off") == ("on" if sd else "off")
        and props.get("zr-sd-drive") == ("zrsd" if sd else None)
        and props.get("zr-ui-english-model", "off") == "off"
        and props.get("zr-boot-video", "off") == "off"
        and props.get("zr-no-standby-model", "off") == "off"
        and props["zr-lens-attached"] == "off"
        and props["zr-mcu-peer-model"] == "on"
        and props["zr-touch-model"] == "on",
        "机型或存储参数不符。",
    )
    expected = [str(s.BIN)]
    if sd:
        expected += [
            "-drive",
            f"file={work / 'microsd-card.raw'},if=none,id=zrsd,format=raw",
        ]
    expected += [
        "-M",
        value(argv, "-M"),
        "-kernel",
        str(root / "firmware/main.bin"),
        "-smp",
        "4",
        "-display",
        "none",
        "-serial",
        f"file:{work / 'serial.log'}",
        "-monitor",
        "none",
        "-no-reboot",
        "-qmp",
        f"unix:{work / 'qmp.sock'},server=on,wait=off",
        "-m",
        "1024M",
    ]
    if cf:
        expected += [
            "-drive",
            f"file={work / 'cf.raw'},if=none,id=card,format=raw",
            "-device",
            config[config.index("-device") + 1],
        ]
    expected += ["-accel", "tcg,thread=single", "-icount", CLOCK]
    loaders = config[config.index("-icount") + 2 :]
    s.need(
        len(loaders) == 20
        and loaders[::2] == ["-device"] * 10
        and all(x.startswith("loader,") for x in loaders[1::2])
        and argv == expected + loaders,
        "启动参数与标准资源配置不符。",
    )
    return props


def start(m, root, config):
    """Run a staged, verified camera set only. Keep diagnostic images out of this path."""
    raw_builder = m._build_argv

    def checked(work):
        argv, qmp, serial, ppm = raw_builder(work)
        validate(argv, config, root, work)
        s.need(
            inputs.classify(root / "firmware/main.bin") == "verified_main",
            "启动前 MAIN 复核失败。",
        )
        s.need(s.binary_ok(), "模拟器身份已变化。")
        return [*argv, *EXTRA], qmp, serial, ppm

    m._build_argv = checked
    m.start()
    s.need(m.proc and m.proc.poll() is None, "模拟器启动失败。")


def stop(m):
    proc = m.proc
    m.stop()
    for thread in m._threads:
        if thread.ident is not None:
            thread.join(timeout=18)
    s.need(not proc or proc.poll() is not None, "模拟器未完全退出。")
    s.need(not any(t.is_alive() for t in m._threads), "模拟器后台线程尚未结束。")
