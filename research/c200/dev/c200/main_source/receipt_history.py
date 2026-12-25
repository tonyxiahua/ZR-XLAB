"""Which published record links an input identity to an actual display?

Only literal occurrences, their positions, host-side source and aggregate display
metrics are used. No extraction of camera data, commands or private paths.
"""

import argparse
import ast
import json
import re
import sys
from datetime import UTC, datetime
from pathlib import Path

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from dev.c200.before import timeline
from dev.c200.d25 import profile
from dev.c200.d25.verify import exact
from dev.c200.main_source import author as a
from dev.c200.main_source import author_accounts as accounts
from dev.c200.main_source import receipt_run as sources
from dev.c200.main_source import upstream_history as history
from dev.c200.main_source import upstream_peer as peer
from dev.c200.native import screen
from dev.c200.native import source as s
from dev.c200.resources import lineage as ref

HUD = "a7740166a4f043cadd8dab66399da22d7e952eb32f52c6f7d49fe9bc82b80c4c"
STEP = "notes/sessions/2026-11-29-option-a-step1-step2.md"
PPM = ("screen-006-final.ppm", "screen-019-firmware_version_final.ppm")
RAW = ("d2_4_ui_receipt.json", "d2_5_update_page_receipt.json")
KEYS = {
    "main_name": profile.MAIN_NAME,
    "alias": "main-c200.bin",
    "main_length": "89,067,221",
    "main_digits": str(s.MAIN_SIZE),
    "update_name": "ZR__0200.bin",
    "update_sha256": s.UPDATE,
    "main_sha256": s.MAIN,
    "early_host_sha256": history.HISTORICAL_QEMU,
    "hud_sha256": HUD,
    "version_sha256": screen.PRIOR,
    "d24_receipt": RAW[0],
    "d25_receipt": RAW[1],
    "d24_ppm": PPM[0],
    "d25_ppm": PPM[1],
    "d25_time": "19,847,844,569",
    "d25_target_time": "19,172,553,636",
    "manifest": profile.MANIFEST,
    "vm_label": "zr-noble",
}
SHORT = {
    k.removesuffix("_sha256") + "_first8": v[:8]
    for k, v in KEYS.items()
    if k.endswith("_sha256")
}
SHORT["source_first8"] = a.PARENT[:8]
REV = [
    a.XLAB,
    "d8a23844d2c8f351ed89c6c146922aca0ce59e57",
    "ce45e335d2e764b6600d47bb0d9824ee7511c560",
]


def hits(repo, rev, terms, paths):
    """Separate searches for short and long identifiers; -o suppresses overlap."""
    expected = {value.lower(): name for name, value in terms.items()}
    exact(len(expected), len(terms))
    index = {name: [] for name in terms}
    raw = a.git(
        repo,
        "grep",
        "--no-textconv",
        "-I",
        "-i",
        "-n",
        "-o",
        "-F",
        *(part for value in terms.values() for part in ("-e", value)),
        rev,
        "--",
        empty=True,
    )
    for row in raw.decode().splitlines():
        revision, path, line, text = row.split(":", 3)
        s.need(
            revision == rev and path in paths and text.lower() in expected,
            "命中项超出固定快照或固定标记。",
        )
        index[expected[text.lower()]].append((path, int(line)))
    return index


def occurrences(index):
    def files(term):
        return {path for path, _ in index[term]}

    targets = (
        "main_name",
        "alias",
        "main_first8",
        "main_sha256",
        "main_digits",
        "main_length",
        "early_host_first8",
        "source_first8",
        "update_sha256",
        "vm_label",
        "manifest",
    )
    return {
        "occurrences": {k: len(v) for k, v in index.items()},
        "documents": {k: len(files(k)) for k in index},
        "documents_with_version_first8_and": {
            name: len(files(name) & files("version_first8")) for name in targets
        },
        "documents_with_hud_sha256_and": {
            name: len(files(name) & files("hud_sha256")) for name in targets
        },
    }


def scan(repo):
    exact(a.git(repo, "rev-list", a.XLAB).decode().splitlines(), REV)
    tip = history.tree(repo, a.XLAB)
    rows = []
    reference = {}
    for n, rev in enumerate(REV):
        obj = history.tree(repo, rev)
        exact(len(obj), 156)
        exact(sorted(tip), sorted(obj))
        delta = sorted(p for p in tip if tip[p] != obj[p])
        exact(delta, ["README.md"] if n else [])
        index = hits(repo, rev, KEYS, obj) | hits(repo, rev, SHORT, obj)
        if n:
            exact(index, reference)
        else:
            reference = index
        tracked = {Path(p).name.lower() for p in obj}
        wanted = [
            *RAW,
            *PPM,
            *(f.replace(".ppm", ".png") for f in PPM),
            profile.MANIFEST,
            profile.MAIN_NAME,
            KEYS["alias"],
        ]
        stamp = a.git(repo, "log", "-1", "--format=%cI", rev).decode().strip()
        rows.append(
            {
                "revision": rev,
                "committed": stamp,
                "file_count": len(obj),
                "changed_paths_vs_tip": delta,
                "matching_artifact_basenames": [
                    name for name in wanted if name.lower() in tracked
                ],
            }
        )
    by_date = {}
    for day, count in ((28, 6), (29, 20)):
        dated = {
            p
            for p in tip
            if p.startswith(f"notes/sessions/2026-11-{day}-") and p.endswith(".md")
        }
        exact(len(dated), count)
        by_date[str(day)] = {
            "documents": len(dated),
            "occurrences": {
                k: sum(p in dated for p, _ in v) for k, v in reference.items()
            },
        }
    joint = set(reference["main_name"]) & set(reference["update_name"])
    prior = sorted(
        (p, no) for p, no in joint if p.startswith("notes/sessions/2026-11-28-")
    )
    exact([n for p, n in prior], [187])
    focus = {
        "nov28_validation": prior[0][0],
        "nov29_steps": STEP,
        "input_registry": ref.INPUTS,
        "early_boot": ref.EARLY,
        "shooting_note": ref.HUD,
        "version_note": ref.NOTE,
        "host_ui": ref.UI,
        "host_session": ref.SESSION,
    }
    places = {
        alias: {
            key: [n for p, n in matches if p == name]
            for key, matches in reference.items()
            if any(p == name for p, n in matches)
        }
        for alias, name in focus.items()
    }
    return {
        "snapshots": rows,
        "indexed_positions_equal": True,
        "notes": by_date,
        "per_snapshot": occurrences(reference),
        "references_by_line": places,
    }


def metric(line, expression):
    found = re.findall(expression, line)
    exact(len(found), 1)
    return int(found[0].replace(",", ""))


def display(text, version):
    lines = text.splitlines()
    stamp, scan, frame = (16, 21, 22) if version else (29, 38, 40)
    line = lines[frame - 1]
    record = {
        "virtual_ns": metric(lines[stamp - 1], r"([\d,]+) ns"),
        "frames": metric(lines[scan - 1], r"frames[:= ]+(\d+)"),
        "ticks": metric(lines[scan - 1], r"ticks[:= ]+(\d+)"),
        "width": metric(lines[scan - 1], r"width[:= ]+(\d+)"),
        "height": metric(lines[scan - 1], r"height[:= ]+(\d+)"),
        "ppm_bytes": metric(line, r"([\d,]+)` bytes"),
        "ppm_sha256": re.findall(r"sha256: ([0-9a-f]{64})", line),
        **{
            k: metric(line, k + r" = ([\d,]+)")
            for k in ("nonzero_bytes", "bright_edge_pixels", "dark_edge_pixels")
        },
    }
    exact(record["ppm_sha256"], [screen.PRIOR if version else HUD])
    record["ppm_sha256"] = record["ppm_sha256"][0]
    record["ppm_overhead"] = (
        record["ppm_bytes"] - 3 * record["width"] * record["height"]
    )
    record["ticks_minus_frames"] = record["ticks"] - record["frames"]
    record["edge_other_pixels"] = (
        record["width"] * 200
        - record["bright_edge_pixels"]
        - record["dark_edge_pixels"]
    )
    if version:
        reached = metric(lines[18], r"virtual_ns = ([\d,]+)")
        record["target_virtual_ns"] = reached
        record["after_target_ns"] = record["virtual_ns"] - reached
        record["target_reported_before_end"] = reached < record["virtual_ns"]
        record["page_hit_frame_count_available"] = "frame" in lines[18].lower()
    return record


def host_check(repo, project):
    src = peer.source(repo, ref.UI).decode()
    session, _ = sources.declarations(repo)
    parsed = ast.parse(src)
    selector = [
        n for n in ast.walk(parsed) if isinstance(n, ast.If) and n.lineno == 2120
    ]
    exact(len(selector), 1)
    node = selector[0]
    exact(ast.unparse(node.test), "is_fw_ver")
    test = node.body[0]
    exact([test.lineno, test.end_lineno], [2121, 2131])
    # Preserve the shape of the recorded criterion. Never evaluate a stored
    # expression, run a historical navigation script, or construct a pass receipt.
    clauses = test.value.args[0]
    exact(isinstance(clauses, ast.BoolOp) and isinstance(clauses.op, ast.And), True)
    observed = sorted(
        {
            n.attr
            for n in ast.walk(clauses)
            if isinstance(n, ast.Attribute)
            and isinstance(n.value, ast.Name)
            and n.value.id == "peer"
        }
    )
    reads = [
        n.args[0].value
        for n in ast.walk(clauses)
        if isinstance(n, ast.Call)
        and isinstance(n.func, ast.Attribute)
        and ast.unparse(n.func) == "final_scr.get"
    ]
    exact(ast.unparse(clauses.values[-1]), "int(final_scr.get('bytes', 0)) > 1000")
    exact(
        ast.literal_eval(ref.declaration(src, "C200_FIRMWARE_VERSION_PAGE_SHA256")),
        screen.PRIOR,
    )
    # For ordinary version-page runs the published code does not enable the
    # alternate byte-for-byte comparison. A citation of its constant is not
    # an additional independent rendering.
    optional = next(
        n.value
        for n in ast.walk(parsed)
        if isinstance(n, ast.keyword) and n.arg == "visual_page_sha256"
    )
    exact(
        isinstance(optional, ast.IfExp) and ast.unparse(optional.orelse) == "None", True
    )
    exact(ast.unparse(optional.body), "C200_FIRMWARE_VERSION_PAGE_SHA256")
    for string in (
        "frames >= page_hit_frames + 15",
        "time.monotonic() + 4.0",
        'int(rec["bytes"]) > 1000',
        '"sha256": sha',
        "bright_count >= 256 and dark_count >= 256",
    ):
        s.need(string in src, "原始画面记录语义变化。")
    exact(session.count("sha256"), 0)
    board = sources.board_source(project).decode()
    for marker in (
        "s->engine1548_scanout_ticks++;",
        "s->engine1548_scanout_frames++;",
        "if (engine1548_scanout_fetch(s))",
        "never creates a frame or interrupt",
    ):
        exact(board.count(marker), 1)
    period = re.findall(
        r"qemu_clock_get_ns\(QEMU_CLOCK_VIRTUAL\) \+ (\d+)\);",
        board[
            board.index(
                "static void engine1548_scanout_update(NikonZ9State *s)\n{"
            ) : board.index("static void engine1548_console_update(void")
        ],
    )
    exact(period, ["33333333"] * 2)
    return {
        "version_success_lines": [test.lineno, test.end_lineno],
        "condition_count": len(clauses.values),
        "peer_flags": observed,
        "final_screen_fields_checked": reads,
        "final_bytes_must_exceed": 1000,
        "visual_comparison_conditional": True,
        "historical_ppm_hash_also_a_source_constant": True,
        "session_sha256_calls": 0,
        "scan_period_ns": int(period[0]),
        "post_hit_frame_goal": 15,
        "post_hit_host_seconds_cap": 4,
    }


def run(repo, project):
    checks = host_check(repo, project)
    hud = display(sources.fixed(repo, ref.HUD), False)
    note = display(sources.fixed(repo, ref.NOTE), True)
    delta = note["after_target_ns"]
    period = checks["scan_period_ns"]
    note["max_periodic_ticks_after_target_if_pinned_board"] = (
        delta + period - 1
    ) // period
    return {
        "schema": "zr-november-identity/1",
        "archive": scan(repo),
        "host": checks,
        "display_notes": {"shooting": hud, "version": note},
        "historical_main_and_display_bound_in_one_run": False,
        "raw_display_file_verified": False,
        "independent_main_source_verified": False,
        "native_menu_confirmed": False,
    }


def channels():
    """Public counts only. Fixed GETs, no log, artifact or release downloads."""
    result = {}
    for label, repo in (
        ("retained_project", accounts.XLAB),
        ("parent_notice", timeline.PARENT),
        ("gui", accounts.GUI),
    ):
        row = {}
        for category in ("actions/runs", "actions/artifacts"):
            data = timeline.api(f"{repo}/{category}?per_page=1")
            count = data["total_count"]
            s.need(type(count) is int and count >= 0, "公开运行总数异常。")
            row[category] = count
        for category in ("releases", "tags", "branches"):
            data = timeline.api(f"{repo}/{category}?per_page=100")
            s.need(type(data) is list and len(data) < 100, "仓库清单需要另行分页核对。")
            row[category] = len(data)
        result[label] = row
    return {
        "schema": "zr-public-receipt-counts/1",
        "observed_utc": datetime.now(UTC).isoformat(timespec="seconds"),
        "visible": result,
        "logs_or_artifacts_downloaded": False,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("xlab", type=Path, nargs="?")
    parser.add_argument("upstream", type=Path, nargs="?")
    parser.add_argument("--channels", action="store_true")
    args = parser.parse_args()
    if args.channels:
        if args.xlab or args.upstream:
            parser.error("公开计数不接收任何本地输入。")
        result = channels()
    else:
        if not (args.xlab and args.upstream):
            parser.error("离线核对需要两个固定版本的 Git 仓库。")
        result = run(args.xlab, args.upstream)
    print(json.dumps(result, sort_keys=True, indent=2))
