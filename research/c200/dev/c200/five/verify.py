"""Replay anonymous evidence without Git, QEMU, network or camera inputs."""

import json
import re
import sys
from itertools import product
from pathlib import Path

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from dev.c200.d25 import verify as d
from dev.c200.native import inputs
from dev.c200.native import source as s
from dev.c200.resources.board import IMAGES

BOARD = d.ORDER_BINARIES[2]
CLEAN_BOARD = "cbaee2ed637f1927e850178fd55c6f7c63f3af7d85181389950975584ab096f3"
GUI_BOARD = "a36d43bf4472925fa61dee8660926dfc50e45ad6436b31662c7de668a918158c"
REBUILDS = {"public-rebuild": CLEAN_BOARD, "gui-rebuild": GUI_BOARD}
COUNTER = "38de7b90d1bb4f4ebb253b7130bda166c65932f3fb4126ccfa115dbddaffe7fb"
AUTHORS = "5856a0000b07fb458712bc0752938b030791460e370b65ad99be84600ca191ee"
PROGRAMS = "3d0f25a11c8ea42a6c87c0f741cedd54e586e056639a32b4a77da80415f328d7"
TIMER_PROGRAMS = "aaa16eb599584410e43e38940b979b734eeea38ed095e9b37bbfda8713fe6e1b"
WIDTH = "bf77c3d4527e5c6540a886514f884b9d28f1d8ea7eb59a1c9b1c10d2935e0fcc"
SMALL = "8730b144c7e0b13b06dcc006d98362c0fede34ad87456bd04850977faae910a9"
FULL = "193093a5facd5e81de2d4529dcae2e71e54b7ce9dc92bef1f336c80bc7f8122f"
ONLY09 = "65a1bf9fa0fb32b40a3fee3427126eae06f6786680bd9c28447994a61d440d28"
SIZES = {
    "09_main": 0,
    "0D_copy1": 8,
    "0D_copy2": 8,
    "13_head": 4,
    "13_unknown": 131064,
    "13_tail": 4,
    "14_front": 4,
    "43_head": 6,
    "43_unknown": 250,
    "14_back": 4,
    "50_fixed": 131072,
    "56_head": 7,
    "56_unknown": 282613,
    "56_tail": 503812,
    "5A_unknown": 815104,
    "5A_tail": 102400,
    "62_fixed": 2097152,
    "64_head": 8,
    "64_unknown": 1265656,
    "64_fixed": 45056,
}
LEVELS = ("off", "pdaf", "lv", "both")
GROUPS = ["13", "43", "56", "5A", "64"]
SKIP = "13_head", "43_head", "56_head", "5A_tail", "64_head", "14_front", "0D_copy1"
PREFLIGHT = {"preflight", "updater-as-main", "prepared", "drop", "reference", "only09"}


def authors(value):
    s.need(s.sha(d.encode(value)) == AUTHORS, "作者输入、写入顺序或公开模型发生变化。")


def counters(n=0, total=None, unique=None):
    return {
        "loads": n,
        "bytes": n if total is None else total,
        "unique": n if unique is None else unique,
        "stores": 0,
    }


def patterns():
    full = {k: counters(v) for k, v in SIZES.items()}
    result = [full]
    for stop in SKIP:
        partial = {}
        done = False
        for label, size in SIZES.items():
            partial[label] = counters(0 if done else 1 if label == stop else size)
            done |= label == stop
        result.append(partial)
    empty = {k: counters() for k in SIZES}
    width = {**empty}
    # Two 8-byte loads then 2, 4 and 1. Count an access once per region
    # and count only the intersecting bytes in that region.
    for item, n in (("13", 4), ("43", 6), ("56", 7)):
        width[item + "_head"] = counters(5, n * 2 + 7, n)
        width[item + "_unknown"] = counters(2, (8 - n) * 2, 8 - n)
    width["5A_unknown"] = width["64_head"] = counters(5, 23, 8)
    return [*result, empty, width]


def experiment(value, *, board=BOARD):
    programs = [r["program_sha256"] for r in value["records"][:128]]
    s.need(s.sha(d.encode(programs)) == PROGRAMS, "全量比较程序不同。")
    expected = []

    def add(mask, level, kind, program, pattern, replies, flip=None):
        expected.append(
            {
                "mask": mask,
                "level": level,
                "kind": kind,
                "flip": flip,
                "frames": 0,
                "loaders": 2
                + sum(c for i, c in enumerate((2, 1, 2, 1, 2)) if mask & (1 << i)),
                "models": [level in ("pdaf", "both"), level in ("lv", "both")],
                "pattern": pattern,
                "pose": [replies] * 3,
                "program_sha256": program,
            }
        )

    for i, (mask, level) in enumerate(product(range(32), LEVELS)):
        add(mask, level, "scan", programs[i], 0, 2)
    for index, mask in enumerate((30, 29, 27, 23, 15, 31, 31), 1):
        level = "both" if index <= 5 else "lv" if index == 6 else "pdaf"
        add(mask, level, "omission", FULL, index, 0)
    for mask, flip in product((29, 31), (None, *range(6))):
        add(mask, "both", "pose", IMAGES["pose"][1], 8, 2 if flip is None else 1, flip)
    add(31, "both", "idle", IMAGES["idle"][1], 8, 0)
    add(0, "off", "width", WIDTH, 9, 2)
    add(31, "both", "width", WIDTH, 9, 2)
    d.exact(
        value,
        {
            "schema": "zr-five-virtual/1",
            "board_sha256": board,
            "counter_source": COUNTER,
            "target": "zrlab-d25-tx-first",
            "guest": "own_arm_only",
            "records": expected,
            "patterns": patterns(),
            "camera_files_opened": 0,
            "camera_application_started": False,
            "native_menu_confirmed": False,
            "frames": 0,
        },
    )


def timers(value, *, board=BOARD):
    programs = [r["program_sha256"] for r in value["records"]]
    s.need(s.sha(d.encode(programs)) == TIMER_PROGRAMS, "分组对照程序不同。")
    rows = []
    for origin, pdaf, case in product(
        ("loader", "inventory"),
        (False, True),
        ("off", "no_copy", "first", "second", "bad_counter", "bad_tail"),
    ):
        rows.append(
            {
                "placement": origin,
                "lv": case,
                "pdaf": pdaf,
                "frames": 0,
                "pose": [2] * 3,
                "models": [pdaf, case in ("no_copy", "bad_counter", "bad_tail")],
                "loaders": 5 if case in ("off", "no_copy") else 6,
                "require_item": False,
                "program_sha256": programs[len(rows)],
            }
        )
    for pdaf in (False, True):
        rows.append(
            {
                "placement": "inventory",
                "lv": "no_copy",
                "pdaf": pdaf,
                "frames": 0,
                "pose": [0] * 3,
                "models": [pdaf, True],
                "loaders": 5,
                "require_item": True,
                "program_sha256": programs[len(rows)],
            }
        )
    d.exact(
        value,
        {
            "schema": "zr-five-boundary/1",
            "board_sha256": board,
            "counter_source": COUNTER,
            "guest": "own_arm_only",
            "records": rows,
            "positive_bytes_each": 1966080,
            "camera_application_started": False,
            "native_menu_confirmed": False,
        },
    )


def front(value, *, negative=False, board=BOARD):
    rows = []
    for mask, active in (
        [(31, True)] if negative else product((None, 0, 31), (False, True))
    ):
        rows.append(
            {
                "mask": mask,
                "level": "both" if mask else "off",
                "test_marker_bytes": 15,
                "loaders": {None: 1, 0: 3, 31: 11}[mask],
                "counter": active,
                "program_sha256": {None: ONLY09, 0: SMALL, 31: FULL}[mask],
                "cardless": True,
                "closed": True,
                "frames": 0,
                "virtual_pose": {"reads": 1, "writes": 1, "samples": 1},
                "normal_blank_timeout": negative,
                "cpu_unique": 5374232 if active else None,
                "keys": 0,
                "camera_application_started": False,
                "native_menu_confirmed": False,
            }
        )
    d.exact(
        value,
        {
            "schema": "zr-five-frontend/1",
            "board_sha256": board,
            "guest": "own_arm_only",
            "cases": rows,
        },
    )


def expected_stop(name):
    s.need(name in PREFLIGHT, "未登记的预检。")
    result = {
        "schema": "zr-five-preflight/1",
        "board_sha256": BOARD,
        "tx_first": True,
        "stage": "preflight",
        "process_created": False,
        "binary_verified": True,
        "configuration": "public",
        "download": "official_update",
        "main": "official_update" if name == "updater-as-main" else "missing",
        "counter": True,
        "omitted": [],
        "simulated": None,
        "level": "off",
        "loaders_planned": 11,
        "can_stage": False,
        "menu_check": True,
        "partial_groups": GROUPS,
        "native_menu_confirmed": False,
        "responsive_menu_confirmed": False,
    }
    if name == "drop":
        result.update(loaders_planned=3, omitted=GROUPS, level="both")
    if name == "only09":
        result.update(configuration="only09", loaders_planned=1, omitted=GROUPS)
    if name in ("prepared", "reference"):
        slots = dict.fromkeys(GROUPS, "missing")
        slots.update({"09": "need_main", "50": "public", "62": "public"})
        result.update(
            configuration="prepared", banks=slots, partial_groups=[], loaders_planned=8
        )
        if name == "reference":
            result.update(
                configuration="replace_one",
                partial_groups=["64"],
                simulated="64",
                loaders_planned=9,
            )
    return result


def expected_series(prepared):
    return {
        "schema": "zr-five-series/1",
        "prepared": prepared,
        "complete": False,
        "process_created": False,
        "responsive_menu_confirmed": False,
        "native_menu_confirmed": False,
        "trials": [
            {
                **expected_stop("prepared" if prepared else "preflight"),
                "trial": "baseline",
                "outcome": "missing_input",
            }
        ],
    }


def rebuilt(record, *, expected_board=None):
    board = record["board_sha256"]
    cached = record["from_cache"]
    s.need(
        re.fullmatch(r"[0-9a-f]{64}", board) and type(cached) is bool,
        "重编来源记录不符。",
    )
    if expected_board is not None:
        s.need(board == expected_board and not cached, "未采用对应的公开重编记录。")
    d.order_checks(record["order"], local_pins={"timed": board})
    experiment(record["matrix"], board=board)
    timers(record["boundary"], board=board)
    front(record["frontend"], board=board)
    d.exact(
        record,
        {
            "schema": "zr-five-rebuild/1",
            "board_sha256": board,
            "from_cache": cached,
            "qemu_source": d.build.TAR_SHA,
            "gui_revision": s.COMMIT,
            "order": record["order"],
            "matrix": record["matrix"],
            "boundary": record["boundary"],
            "frontend": record["frontend"],
            "non_nikon_processes": 189,
            "camera_application_started": False,
            "native_menu_confirmed": False,
        },
    )


def read_rebuild(path):
    return json.loads(s.read(path, limit=192 * 1024), object_pairs_hook=inputs.unique)


def all_files(root):
    names = PREFLIGHT | {
        "authors",
        "matrix",
        "matrix-repeat",
        "boundary",
        "frontend",
        "blank",
        "update",
        "series-baseline",
        "series-prepared",
        *REBUILDS,
    }
    s.need(
        {p.name for p in root.iterdir()} == {n + ".json" for n in names},
        "复验记录数量或目录不符。",
    )

    def read(name):
        return d.read(root, name + ".json")

    authors(read("authors"))
    matrix = read("matrix")
    experiment(matrix)
    d.exact(matrix, read("matrix-repeat"))
    timers(read("boundary"))
    front(read("frontend"))
    front(read("blank"), negative=True)
    for name in sorted(PREFLIGHT):
        d.exact(read(name), expected_stop(name))
    d.exact(read("series-baseline"), expected_series(False))
    d.exact(read("series-prepared"), expected_series(True))
    for name, digest in REBUILDS.items():
        recompiled = read_rebuild(root / (name + ".json"))
        rebuilt(recompiled, expected_board=digest)
        for label in ("matrix", "boundary", "frontend"):
            d.exact(read(label), dict(recompiled[label], board_sha256=BOARD))
    d.exact(
        read("update"),
        {
            "exit": 2,
            "stage": "main_identity",
            "output_created": False,
            "updater_unchanged": True,
        },
    )
    return {
        "verified_files": len(names),
        "matrix_runs": 2,
        "cases_per_matrix": 152,
        "boundary_cases": 26,
        "frontend_cases": 7,
        "recompiled_cases": 189 * len(REBUILDS),
        "camera_application_started": False,
        "native_menu_confirmed": False,
    }


if __name__ == "__main__":
    fresh = len(sys.argv) == 3 and sys.argv[1] == "--rebuilt"
    if len(sys.argv) != 2 and not fresh:
        raise SystemExit("需要指定匿名记录目录。")
    try:
        if fresh:
            rebuilt(read_rebuild(Path(sys.argv[2])))
            print("已复核独立重编及 189 次自写程序实验。未运行尼康主程序。")
            raise SystemExit(0)
        verified = all_files(Path(sys.argv[1]))
    except (
        OSError,
        s.Stop,
        KeyError,
        TypeError,
        ValueError,
        IndexError,
        RecursionError,
    ):
        raise SystemExit("记录缺失或复核失败。") from None
    print(
        f"已离线复核 {verified['verified_files']} 份记录。尼康应用启动 0 次，原生菜单未确认。"
    )
