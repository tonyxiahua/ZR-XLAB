"""Build a new, private set on this Mac and qualify it before opt-in use.

A local receipt is a check against accidental drift, not proof of authorship.
Never import a prebuilt set from a download or camera data directory.
"""

import os
import secrets
import stat
import sys
from pathlib import Path

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from dev.c200.d25 import build, controls, verify
from dev.c200.native import inputs
from dev.c200.native import source as s

TARGET = build.LAB / "qualified"
ORDER = build.LAB / "qualified-order"


def provenance(*, order=False):
    details = {
        "qemu": build.TAR_SHA,
        "source": build.PARENT,
        "gui": s.COMMIT,
        "sensor": build.PATCH,
        "controller": build.TIMING_PATCH,
        "sources": {**build.BOARDS, "timed": build.TIMED_BOARD},
    }
    if order:
        details.update(order=build.ORDER_PATCH, sources={"timed": build.ORDER_BOARD})
    return details


def read(folder=TARGET, *, order=False):
    s.need(
        folder.resolve() == folder
        and inputs.path_under_user_control(folder)
        and folder.stat().st_mode & 0o077 == 0,
        "仅允许本机独立编译目录。",
    )
    kinds = ("timed",) if order else tuple(build.TESTED)
    names = {*kinds, "identities.json", "sources.json", "observations.json"}
    s.need({f.name for f in folder.iterdir()} == names, "本机构建不完整。")
    for name in names:
        statbuf = (folder / name).lstat()
        s.need(
            stat.S_ISREG(statbuf.st_mode)
            and statbuf.st_uid == os.getuid()
            and statbuf.st_mode & 0o222 == 0,
            "本机构建含不受信任的文件。",
        )
    verify.exact(verify.read(folder, "sources.json"), provenance(order=order))
    pins = {kind: s.digest(folder / kind, limit=200_000_000) for kind in kinds}
    s.need(len(set(pins.values())) == len(kinds), "独立构建重复。")
    verify.exact(verify.read(folder, "identities.json"), pins)
    check = verify.order_checks if order else verify.lab
    check(verify.read(folder, "observations.json"), local_pins=pins)
    return folder, pins


def qualify(*, order=False):
    target = ORDER if order else TARGET
    s.need(not target.exists() and not target.is_symlink(), "保留已有的本机验证结果。")
    candidate = build.LAB / ("validation-" + secrets.token_hex(8))
    pins = build.build(candidate, suite=not order, timed=order, order=order)
    if order:
        print("验证先发后收选项，运行 5 次顺序对照。", flush=True)
        data = controls.order_checks((candidate, pins))
        verify.order_checks(data, local_pins=pins)
    else:
        print("验证四个新构建，运行 80 次无固件对照。", flush=True)
        data = controls.run(local=(candidate, pins))
        verify.lab(data, local_pins=pins)
    for name, value in [("observations", data), ("sources", provenance(order=order))]:
        inputs.private_file(candidate / (name + ".json"), verify.encode(value) + b"\n")
    for f in candidate.iterdir():
        f.chmod(0o500 if f.name in pins else 0o400)
    read(candidate, order=order)
    s.need(not target.exists() and not target.is_symlink(), "目标目录已存在。")
    candidate.rename(target)
    read(target, order=order)
    opt = "--tx-first" if order else "--local-build"
    print(f"新构建通过，可显式使用 {opt}。未运行尼康应用。")


if __name__ == "__main__":
    if sys.argv[1:] not in ([], ["--order"]):
        raise SystemExit("重编验证不接收相机文件或其他选项。")
    qualify(order=bool(sys.argv[1:]))
