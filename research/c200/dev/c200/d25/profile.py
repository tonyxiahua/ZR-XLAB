"""Read the recorded D2.4/D2.5 choices and pinned declarations as data only."""

import ast
import re
from dataclasses import dataclass
from itertools import pairwise
from pathlib import Path

from dev.c200.native import host, screen
from dev.c200.native import source as s
from dev.c200.resources import lineage as ref

from . import build

UI = (0x09, 0x13, 0x43, 0x50, 0x56, 0x5A, 0x62, 0x64)
UNSELECTED = (0x0A, 0x0B, 0x0C, 0x0D)
MAIN_NAME = "eg2210_0200i0.b"
MANIFEST = "c200-roms-manifest.json"
NACK = "zr-d25-orientation-nack"
TIMING = "zr-d25-peer-timing"
TX_FIRST = "zr-d25-tx-first"
TIMED_SHA = "01f5acff053aba86ba41d6f0fc3765f008d58f478ccf4b8f6ba1103cbeb9b142"
EMBEDDED = "zr-mcu-peer-model=on,zr-serial-autoclock-model=on,zr-touch-model=on,zr-nonstop-unknown=off"
MACHINE_SHA = "639773b4ac450e3b733fa5eceec4912f965a06d3c4f7a1b1666c9d6aeeb3a40d"
BRIDGE_SHA = "7b7a27c46e839bed4cc40bd4562a7f6edecd7e8834019963e1b0fe50851f7b34"
TRACE = ("menu",) * 4 + ("left",) + ("down",) * 4 + ("right", "up", "right")


@dataclass(frozen=True)
class Bank:
    number: int
    address: int
    length: int
    content: int

    @property
    def name(self):
        return f"zr-c200-item-{self.number:02x}.bin"

    @property
    def label(self):
        return f"{self.number:02X}"


@dataclass(frozen=True)
class Profile:
    machine: str
    banks: tuple[Bank, ...]
    replay: bool = False
    local: tuple[Path, dict[str, str]] | None = None
    tx_first: bool = False

    def binary(self, kind):
        if self.local is None:
            return executable(kind, replay=self.replay)
        folder, pins = self.local
        path = folder / kind
        s.need(
            not self.replay
            and path.resolve() == path
            and s.digest(path, limit=200_000_000) == pins[kind],
            "本地重编版本在检查后发生变化。",
        )
        return path

    def options(self, kind, enabled):
        s.need(
            kind in build.TESTED and not (kind == "stock" and enabled),
            "板型与姿态选项不兼容。",
        )
        model = self.machine
        if kind in ("bridge", "timed"):
            model += "," + EMBEDDED
        if enabled:
            model += "," + NACK + "=on"
        if kind == "timed":
            model += "," + TIMING + "=on"
        if self.tx_first:
            s.need(
                kind == "timed"
                and self.local is not None
                and set(self.local[1]) == {"timed"}
                and not self.replay,
                "此构建不含先发后收实验。",
            )
            model += "," + TX_FIRST + "=on"
        return model


def read():
    session, peer = ref.pinned(ref.SESSION), ref.pinned(ref.UI)
    note, hud = ref.pinned(ref.NOTE), ref.pinned(ref.HUD)
    ui, _ = ref.profiles()
    table = sorted(ref.registry(), key=lambda a: a.number)
    s.need(
        tuple(sorted(ui)) == UI
        and tuple(a.number for a in table if a.number not in ui) == UNSELECTED,
        "旧版菜单资源集合不符。",
    )
    banks = tuple(
        Bank(a.number, a.base, a.length, a.declared) for a in table if a.number in ui
    )
    s.need(
        sum(x.length for x in banks) == 5_505_280
        and all(x.address + x.length <= y.address for x, y in pairwise(banks)),
        "旧版资源区长度或范围不符。",
    )
    route = next(r for r in hud.splitlines() if "12-ROM vs 8-ROM" in r)
    s.need(
        tuple(
            int(v, 16)
            for v in re.findall(
                r"0x[0-9a-fA-F]+\b",
                route.split("Selecting the 8-ROM")[1].split("unblocked")[0],
            )
        )
        == UI,
        "前一阶段使用了其他资源集合。",
    )
    fields = [
        (
            ref.pinned(ref.FRAMES),
            [
                "reset_flag: int = 0",
                "body[12] = reset_flag",
                "body = bytearray(124)",
                "for off, val in (selectors or {}).items()",
            ],
        ),
        (
            ref.pinned(ref.DELIVER),
            ["def settle_host(", "time.monotonic() - t0 >= seconds"],
        ),
        (
            peer,
            [
                "pre_bat = settle_host(sess, 1.0)",
                '"--settle-seconds", type=float, default=20.0',
                "_service_step(1.5)",
                "_service_virtual(0.35, max_host_sec=4.0)",
                "key_init = key_input_body((), selectors=initial_selectors)",
                "initial_selectors: dict[int, int] | None = None",
            ],
        ),
        (ref.pinned(ref.INPUTS), [MAIN_NAME, "89,067,221", s.MAIN]),
        (ref.pinned(ref.FULL), ["build/c200-roms/" + MANIFEST, "all `12`"]),
        (
            hud,
            [
                MAIN_NAME,
                "stock item",
                "item 0x09[0x124] == 0",
                "external display route",
                "frames = 315",
                "ticks = 318",
            ],
        ),
        (
            ref.pinned(ref.TABLE),
            [
                'f"zr-c200-item-{item_id:02x}.bin"',
                "payload[0x124] = 1",
                "manifest[hex(item_id)]",
                '"flash_addr": hex(',
                '"bytes": len(framed)',
            ],
        ),
        (
            session,
            [
                "self.firmware = Path(firmware)",
                '"-kernel",\n            str(self.firmware),\n            *loader_flags,',
                "smp: int = 4",
                "ram_mib: int = 1024",
                '"tcg,thread=single"',
                '"shift=0,sleep=on"',
                "force-raw=on",
            ],
        ),
        (
            peer,
            [
                '"--firmware", type=Path, required=True',
                "firmware=args.firmware,",
                '"--extra-fixtures", action=argparse.BooleanOptionalAction, default=True',
                "for attempt in range(10)",
                screen.PRIOR,
            ],
        ),
        (
            note,
            [
                "up to 6 presses",
                "1.5 s",
                "12 key steps",
                "menu x 4",
                "down x 4",
                "active_row: 5",
                "19,847,844,569",
                "19,172,553,636",
                "frames: 550",
                "ticks: 553",
                screen.PRIOR,
            ],
        ),
        (ref.pinned(ref.EARLY), ["14` writes", "bank=0 reg=0x76", "119 = 0x77"]),
        (ref.pinned(ref.DIAGNOSIS), ["instead of returning NACK"]),
        (ref.pinned(ref.REBUILD), ["booted past", "5,975", "5,948", "10.0058"]),
    ]
    for index, (text, tokens) in enumerate(fields):
        s.need(
            all(token in text for token in tokens),
            f"历史资料与程序声明不符（第 {index + 1} 组）。",
        )
    base, extra = [
        ast.literal_eval(ref.declaration(session, k))
        for k in ("ZR_BASE_FIXTURES", "ZR_UI_EXTRA_FIXTURES")
    ]
    model = "nikon-zr-lab," + base + "," + extra
    s.need(
        (len(base.split(",")), len(extra.split(","))) == (27, 18)
        and len(host.properties(["-M", model])) == 45
        and s.sha(model.encode()) == MACHINE_SHA,
        "历史板级设置不符。",
    )
    result = Profile(model, banks)
    s.need(
        s.sha(result.options("bridge", True).encode()) == BRIDGE_SHA,
        "兼容板型设置不符。",
    )
    s.need(
        s.sha(result.options("timed", True).encode()) == TIMED_SHA,
        "旧时序板级设置不符。",
    )
    return result


def executable(kind, *, replay=False):
    pin = (build.REBUILT if replay else build.TESTED)[kind]
    loc = "rebuild" if replay else "artifacts"
    if kind == "timed":
        loc = "timed-rebuild" if replay else "timed"
    path = build.LAB / loc / kind
    s.need(
        path.is_file()
        and path.resolve() == path
        and s.digest(path, limit=200_000_000) == pin,
        "本地模拟器与已测试的构建不符。",
    )
    return path


def argv(profile, kind, enabled, work, kernel, folder, banks, *, paused):
    """Only internal staged paths are used, never the manifest's loader_args."""
    s.need(
        tuple(b for b in profile.banks if b in banks) == tuple(banks),
        "资源声明、选择或排列异常。",
    )
    sock = work / "qmp.sock"
    serial = work / "serial.log"
    ppm = work / "scanout.ppm"
    s.need(
        all(
            p.is_absolute() and "," not in str(p) and ".." not in p.parts
            for p in [work, folder, kernel]
        ),
        "隔离目录异常。",
    )
    args = [
        str(profile.binary(kind)),
        "-M",
        profile.options(kind, enabled),
        "-kernel",
        str(kernel),
    ]
    for spec in banks:
        args += [
            "-device",
            f"loader,file={folder / spec.name},addr={hex(spec.address)},force-raw=on",
        ]
    args += [
        "-smp",
        "4",
        "-m",
        "1024M",
        "-accel",
        "tcg,thread=single",
        "-icount",
        host.CLOCK,
        "-display",
        "none",
        "-serial",
        "none" if paused else f"file:{serial}",
        "-monitor",
        "none",
        "-no-reboot",
        "-qmp",
        f"unix:{sock},server=on,wait=off",
        *host.EXTRA,
    ]
    if paused:
        args.append("-S")
    return args, sock, serial, ppm
