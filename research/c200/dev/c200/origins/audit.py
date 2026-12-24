"""Reconcile published descriptions only. Never load a camera capture or firmware."""

import ast
import json
import re
import runpy
import subprocess
import sys
import tempfile
from itertools import combinations
from pathlib import Path

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from dev.c200.authors import audit as authors
from dev.c200.authors import history as h
from dev.c200.authors import models
from dev.c200.d25 import archive, comparison, compat, profile, stage
from dev.c200.native import inputs
from dev.c200.native import source as s
from dev.c200.resources import lineage as l

BUILDER = "tools/prepare_firmware.py"


def identities(raw):
    notes = l.pinned(l.INPUTS)
    official = l.pinned(l.OWNER)
    s.need(
        s.MAIN == ast.literal_eval(l.declaration(raw, "MAIN_SHA256"))
        and s.MAIN_SIZE == ast.literal_eval(l.declaration(raw, "MAIN_SIZE"))
        and all(
            k in notes
            for k in (
                s.MAIN,
                f"{s.MAIN_SIZE:,}",
                profile.MAIN_NAME,
                archive.DEFAULT_DIGEST,
                "Present locally (gitignored)",
                "content_sha256",
            )
        )
        and any(
            s.UPDATE in line and f"{s.UPDATE_SIZE:,}" in line
            for line in official.splitlines()
        )
        and (s.UPDATE_SIZE, s.UPDATE) != (s.MAIN_SIZE, s.MAIN),
        "主程序、默认项或更新包的公开记录不符。",
    )
    return {
        "main": {
            "name": profile.MAIN_NAME,
            "bytes": s.MAIN_SIZE,
            "sha256": s.MAIN,
            "listed_as_local_ignored": True,
            "matches_gui_declaration": True,
        },
        "download": {
            "name": "ZR__0200.bin",
            "bytes": s.UPDATE_SIZE,
            "sha256": s.UPDATE,
        },
        "note_default09_digest": archive.DEFAULT_DIGEST,
        "default09_recomputed": False,
    }


def catalog(text, tests):
    """Compare the original entry declarations to the sets in the independent tests."""
    resource_nodes = l.declaration(text, "C200_RESOURCES").elts
    groups = {}
    locations = {}
    for entry in resource_nodes:
        number = ast.literal_eval(entry.args[0])
        (source,) = [
            ast.literal_eval(k.value) for k in entry.keywords if k.arg == "span"
        ]
        s.need(number not in groups, "旧声明有重复项。")
        groups[number] = source
        if source != "flash_default":
            locations[number] = (
                ast.literal_eval(entry.args[6]),
                ast.literal_eval(entry.args[5]),
            )
    tested = {}
    for node in ast.walk(ast.parse(tests)):
        if not isinstance(node, ast.Assert) or not isinstance(node.test, ast.Compare):
            continue
        cmp = node.test
        if len(cmp.ops) == 1 and isinstance(cmp.ops[0], ast.Eq):
            key = ast.unparse(cmp.left)
            for group in ("a", "b"):
                if key == f"set(sliced_{group}.keys())":
                    tested["span_" + group] = ast.literal_eval(cmp.comparators[0])
    sets = {
        key: {n for n, v in groups.items() if v == key} for key in set(groups.values())
    }
    s.need(
        sets.pop("flash_default") == {9}
        and set(sets) == {"span_a", "span_b"}
        and sets == tested,
        "旧测试与机身项分组不一致。",
    )
    required = {
        ast.literal_eval(node.args[0])
        for node in ast.walk(ast.parse(text))
        if isinstance(node, ast.Call)
        and ast.unparse(node.func) == "frame_p.add_argument"
        and node.args
        and any(
            k.arg == "required" and ast.literal_eval(k.value) is True
            for k in node.keywords
        )
    }
    s.need(
        required == {"--pack-a", "--span-b", "--item09-rom", "--out-dir"}
        and "all 3 Part C camera captures verified" in l.pinned(l.FULL),
        "历史归档输入声明变更。",
    )
    spans = l.declaration(text, "CAPTURE_SPANS").elts
    summary = {}
    for key, spec in zip(("span_a", "span_b"), spans[1:], strict=True):
        label, begin, size = map(ast.literal_eval, spec.elts[:3])
        ranges = [locations[n] for n in sets[key]]
        models.disjoint(ranges)
        s.need(
            all(begin <= start and start + n <= begin + size for start, n in ranges),
            "机身分组的内容范围越界。",
        )
        summary[key] = {
            "name": label,
            "bytes": size,
            "bank_content_bytes": sum(n for _, n in ranges),
            "framed": [f"{n:02X}" for n in sorted(sets[key])],
            "menu": [f"{n:02X}" for n in sorted(sets[key] & set(profile.UI))],
        }
    summary.update(
        registry_metadata_bytes=ast.literal_eval(
            l.declaration(text, "REGISTRY_CAPTURE_LEN")
        ),
        legacy_whole_set_requires_both=True,
        original_framing_test_sets_agree=True,
        records_only=True,
    )
    return summary, groups, locations


def relative_layout(pairs):
    """Report pair counts only. A shared relative layout says nothing about byte identity."""
    return {
        "sections": len(pairs),
        "comparisons": len(pairs) * (len(pairs) - 1) // 2,
        "same_spacing": sum(
            (x - a) == (y - b) for (a, b), (x, y) in combinations(pairs, 2)
        ),
        "same_start": sum(a == b for a, b in pairs),
        "same_content_inferred": False,
    }


def factory_positions(raw):
    (fn,) = (
        n
        for n in ast.parse(raw).body
        if isinstance(n, ast.FunctionDef) and n.name == "resources"
    )
    positions = {}
    for row in fn.body[-1].value.elts:
        for node in ast.walk(row.elts[2]):
            if isinstance(node, ast.Call) and getattr(node.func, "id", None) == "mem":
                positions[ast.literal_eval(row.elts[0])] = ast.literal_eval(
                    node.args[0]
                )
    s.need(len(positions) == 6, "上游机身声明数量变化。")
    return positions


def early_observations():
    """The early twelve-bank RAM report cannot authenticate an input or a later run."""
    doc = l.pinned(l.D20)
    found = {}
    for label, marker in (
        ("same_as_loaded", "SHA-256 exact matches"),
        ("all_zero", "All-zero in RAM"),
        ("changed", "Partial/modified"),
    ):
        (line,) = (line for line in doc.splitlines() if marker in line)
        numbers = [
            int(v, 16) for v in re.findall(r"`0x([0-9A-F]{2})`", line) if int(v, 16)
        ]
        s.need(
            len(numbers) == 4 and not set(numbers) & set(found), "早期记录分组不一致。"
        )
        found.update(dict.fromkeys(numbers, label))
    s.need(
        set(found) == set(profile.UI + profile.UNSELECTED) and "0.77 s" in doc,
        "早期十二项记录缺项。",
    )
    return found


def digest_references(public):
    """Search fixed public snapshots. Return only counts, no matching lines or paths."""
    tokens = {
        "main": s.MAIN,
        "package": s.UPDATE,
        "default09": archive.DEFAULT_DIGEST,
        **public,
    }
    s.need(len(tokens) == len(set(tokens.values())) == 8, "对比项有重复或遗漏。")
    # The history cache can be a partial clone. Reuse the full checkout's
    # local objects, with no lazy network fetch or write to either repository.
    env = {
        **s.CLEAN,
        "GIT_NO_LAZY_FETCH": "1",
        "GIT_ALLOW_PROTOCOL": "",
    }
    if s.ROOT != comparison.build.LAB / "ZR-XLAB.git":
        env["GIT_ALTERNATE_OBJECT_DIRECTORIES"] = str(s.ROOT / ".git/objects")

    def git(*args):
        return subprocess.run(
            [
                "/usr/bin/git",
                "--no-replace-objects",
                "-C",
                comparison.build.LAB / "ZR-XLAB.git",
                *args,
            ],
            env=env,
            capture_output=True,
            check=True,
            timeout=20,
        ).stdout

    results = {}
    for rev in comparison.REVISIONS:
        tree = git("ls-tree", "-r", "-l", rev).splitlines()
        sizes = [int(row.split(b"\t", 1)[0].split()[-1]) for row in tree]
        args = [arg for pin in tokens.values() for arg in ("-e", pin)]
        matches = git("grep", "-hiaF", *args, rev, "--").lower()
        mentions = {k: matches.count(pin.encode()) for k, pin in tokens.items()}
        s.need(
            mentions["main"] > 0
            and mentions["default09"] > 0
            and mentions["package"] > 0,
            "未能检出已知的正对照。",
        )
        results[rev] = {
            "files": len(tree),
            "largest_blob": max(sizes),
            "sha256_mentions": mentions,
        }
    return results


def check_constants(banks):
    """Invoke only the unmodified offline framing function on two published constants."""
    s.need({b.label for b in banks} == {"50", "62"}, "只核对两个完整公开常量。")
    results = {}
    with tempfile.TemporaryDirectory(prefix="zr-origin-", dir="/tmp") as tmp:
        module = Path(tmp) / "legacy_frame.py"
        module.write_text(l.pinned(l.TABLE), encoding="utf-8")
        s.need(
            s.digest(module, limit=128 * 1024) == l.PINS[l.TABLE], "封装源码指纹不符。"
        )
        frame = runpy.run_path(str(module), run_name="_zr_legacy_frame")[
            "frame_flash_item"
        ]
        for b, data in banks.items():
            prefix = data[: b.content]
            s.need(
                extension_matches(b, prefix, data)
                and prefix == bytes(b.content - 4) + b"ENDM"
                and stage.layout(data, b) == "matched",
                "公开常量与旧封装不兼容。",
            )
            rebuilt = frame(b.number, prefix)
            blank = frame(b.number, bytes(b.content))
            differing = sum(x != y for x, y in zip(blank, data, strict=True))
            s.need(rebuilt == data and differing == 4, "旧封装与公开固定项对照异常。")
            results[b.label] = {
                "legacy_function_round_trip": True,
                "end_markers": data.count(b"ENDM"),
                "different_bytes_vs_blank_content": differing,
            }
    return results


def projected(raw, groups, positions):
    specs = s.inventory(raw)
    current = factory_positions(raw)
    early = early_observations()
    rows = {}
    pairs = []
    public = {}
    constants = {}
    for b, parts in compat.groups(profile.read(), specs).items():
        origin = parts[0].source
        body = sum(r.body_length for r in parts)
        fixed = sum(r.length - r.body_length for r in parts)
        s.need(body + fixed == b.length, "八项来源字节数不闭合。")
        row = {
            "legacy_source": groups[b.number],
            "legacy_content": b.content,
            "bank_bytes": b.length,
            "early_12_bank_ram_077s": early[b.number],
            "gui_files": [r.name for r in parts],
            "gui_source": origin,
            "gui_body": body,
            "gui_public": fixed,
        }
        if origin == "factory":
            pairs.append((positions[b.number][0], current[parts[0].name]))
        if origin == "generated":
            data = inputs.public_template(parts[0])
            prefix = data[: b.content]
            constants[b] = data
            public[b.label + "_bank"] = s.sha(data)
            public[b.label + "_content"] = s.sha(prefix)
        if b.number == 0x56:
            gap = b.content - body
            s.need(
                gap > 0 and s.sha(bytes(gap) + b"ENDM") == parts[0].suffix_digest,
                "56 的已公开后段与声明不同。",
            )
            row["gui_zero_bytes_inside_old_content"] = gap
        if b.number == 0x64:
            s.need(
                inputs.public_template(parts[-1])
                == bytes([255]) * (fixed - 4) + b"ENDM",
                "64 末段与旧封装不符。",
            )
            row["fixed_last_part_bytes"] = parts[-1].length
            public[b.label + "_tail"] = parts[-1].suffix_digest
        rows[b.label] = row
    for label, outcome in check_constants(constants).items():
        rows[label].update(outcome)
    sums = {
        "banks": sum(r["bank_bytes"] for r in rows.values()),
        "legacy_owner": sum(
            r["legacy_content"] for r in rows.values() if r["legacy_source"] == "span_a"
        ),
        "gui_owner": sum(
            r["gui_body"] for r in rows.values() if r["gui_source"] == "factory"
        ),
        "gui_main": sum(
            r["gui_body"] for r in rows.values() if r["gui_source"] == "main"
        ),
        "gui_public": sum(r["gui_public"] for r in rows.values()),
    }
    sums["difference_in_owner_lengths"] = sums["legacy_owner"] - sums["gui_owner"]
    return {
        "ui": rows,
        "sums": sums,
        "relative_layout_menu": relative_layout(pairs),
        "relative_layout_including_0c": relative_layout(
            pairs + [(positions[12][0], current["resource-0c.bin"])]
        ),
        "identity_or_minimum_established": False,
        "historical_digest_search": digest_references(public),
    }


def extension_matches(bank, prefix, data):
    return (
        bank.length - bank.content >= 4
        and len(prefix) == bank.content
        and prefix + bytes([255]) * (bank.length - bank.content - 4) + b"ENDM" == data
    )


def z8():
    log = h.report(h.LOG, h.LOG_SHA)["boot_investigation_20261019"]
    guide = h.public(h.Z8, h.Z8_OLD, "docs/firmware.md", h.GUIDE_SHA)
    s.need(
        log["tools_commit"] == h.Z8_OLD
        and log["board_commit"] == h.BOARD
        and "MAIN boot" in log["scope"]
        and "synthetic inputs" in log["scope"],
        "Z8 作者验证范围改变。",
    )
    tool_versions = {
        h.git(h.Z8, "rev-parse", commit + ":tools/rom_inputs.py").strip()
        for commit in h.Z8_HEADS
    }
    known = {
        h.git(h.Z8, "rev-parse", commit + ":tools/rom_inputs.py").strip()
        for commit in models.PINS
    }
    s.need(tool_versions == known, "存在其他合成程序版本。")
    return {
        "public_report": authors.boot_record(log, guide),
        "separate_main_and_synthetic_inputs_reported": True,
        "heads_checked": len(h.Z8_HEADS),
        "generator_versions": len(tool_versions),
        "host_only": models.check(),
    }


def run():
    s.need(sys.flags.isolated and sys.dont_write_bytecode, "需要隔离的 Python。")
    raw = s.read_public(BUILDER)
    summary, groups, positions = catalog(l.pinned(l.TABLE), l.pinned(l.RESOURCE_TESTS))
    return {
        "schema": "zr-source-audit/1",
        "xlab_ref": l.BASE,
        "gui_ref": s.COMMIT,
        "identity": identities(raw),
        "historical_sets": summary,
        "projection": projected(raw, groups, positions),
        "z8": z8(),
        "camera_data_opened": False,
        "camera_guest_executed": False,
        "native_menu_confirmed": False,
    }


if __name__ == "__main__":
    try:
        data = run()
    except (s.Stop, OSError, ValueError, KeyError, subprocess.SubprocessError) as exc:
        raise SystemExit(
            "来源对照未完成，检查固定历史版本与本地 Git 缓存。" + type(exc).__name__
        ) from None
    print(json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True))
