"""Verify this run's anonymous records offline. Never read any camera files."""

import sys
from pathlib import Path

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from dev.c200.d25 import verify as d25
from dev.c200.native import source as s

# Canonical JSON of the source-only report. Individual run clocks are checked
# separately by the original board validator, not rounded or silently dropped.
AUDIT = "bd3633878110582b314331872317ec7e97180b63d741cddb85917ebec53d29ad"


def audit(record):
    s.need(s.sha(d25.encode(record)) == AUDIT, "源码、模板或作者记录与本次不同。")


def blocked(kind):
    result = dict(
        d25.missing("timed"),
        menu_check=True,
        responsive_menu_confirmed=False,
        tx_first=True,
        local_build=True,
    )
    if kind == "gui":
        slots = dict.fromkeys(d25.IDS, "missing")
        slots.update({"09": "need_main", "50": "public", "62": "public"})
        result.update(
            schema="zr-d25-prepared/1",
            manifest="prepared",
            historical_bank_identity_proven=False,
            banks=slots,
        )
    elif kind == "archive":
        result.update(schema="zr-d25-archive/1", default09=True)
    elif kind == "update":
        result["main"] = "official_update"
    else:
        s.need(kind == "old", "未知检查。")
    return result


def verify(root):
    audit(d25.read(root, "origins.json"))
    for route in ("old", "archive", "gui", "update"):
        d25.exact(d25.read(root, route + ".json"), blocked(route))
    d25.comparison(d25.read(root, "compare.json"))
    d25.order_checks(
        d25.read(root, "order.json"), local_pins={"timed": d25.ORDER_BINARIES[2]}
    )


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("请给出本次 evidence 目录。")
    try:
        verify(Path(sys.argv[1]))
    except (s.Stop, ValueError, OSError, RecursionError, KeyError, TypeError) as exc:
        raise SystemExit("匿名记录未通过离线复核。" + type(exc).__name__) from None
    print(
        "7 份记录复核通过。5 次 QEMU 自写程序对照。4 次原生入口预检均缺输入。原生菜单尚未确认。"
    )
