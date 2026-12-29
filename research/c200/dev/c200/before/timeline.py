"""Separate dated notes, public Git objects and emulator qualification.

The local audit only counts literal file identities in the November notes.
The optional online check sends fixed public repository URLs, never local data.
"""

import argparse
import ast
import json
import re
import subprocess
import sys
import urllib.request
from collections import Counter
from pathlib import Path

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from dev.c200.authors import history as h
from dev.c200.before import board
from dev.c200.d25 import build, comparison, profile
from dev.c200.five import provenance
from dev.c200.native import source as s

REV = comparison.REVISIONS[0]
CUTOFF = "2026-11-29"
SESSION_TREE = "24307fd0079015a8031f1c78ae56dadb4da4ac6b1895dd73cdae2a8f9238dc87"
RESEARCH_TREE = "111f32becf00ceb1b34f2577b424db7904c5eec157626910f46dbd6687dd9647"
TAG = "8ef50cbc30fce8a0633eed94e04a4a051d036e07"
PARENT = "alperkaganavci/zr-opengate-takedown-request"
NOTICE = "ebf826de2a50734ee6fc761a6a81a64f66d20635"
COMMENT = "2026-11-27T23:32:38Z"
XLAB = "tonyxiahua/ZR-XLAB"
REPO_ID = 1507693000
REPO_CREATED = "2026-12-22T20:18:50Z"
TREE_ID = "aa57fe6ac3cce1e211b4c514d42765b29a03554b"
SIZED_FILES = "3af65c5753c328bce6d1f8305ce95874d62afb0855bd57fa2e26f8c3f0454d43"


def archive(*args, folder=None):
    return subprocess.run(
        [
            "/usr/bin/git",
            "--no-replace-objects",
            "-C",
            folder or build.LAB / "ZR-XLAB.git",
            *args,
        ],
        env={
            **s.CLEAN,
            "GIT_NO_LAZY_FETCH": "1",
            "GIT_CONFIG_GLOBAL": "/dev/null",
            "GIT_CONFIG_NOSYSTEM": "1",
        },
        check=True,
        timeout=20,
        capture_output=True,
    ).stdout


def snapshot_sizes():
    """Detect renamed regular inputs by size in three fixed public trees."""
    stats = {}
    for name, folder, rev in (
        ("ZR-XLAB", s.ROOT, REV),
        ("zr-gui", s.GUI, s.COMMIT),
        ("zr-qemu", s.ROOT.parent / "zr-qemu", h.BASE),
    ):
        files = archive("ls-tree", "-rl", rev, folder=folder).splitlines()
        fields = [row.split(b"\t", 1)[0].split() for row in files]
        s.need(
            all(f[1] == b"blob" and f[3].isdigit() for f in fields),
            "有未取得长度的文件。",
        )
        sizes = [int(f[3]) for f in fields]
        s.need(max(sizes) < s.MAIN_SIZE, "公开清单出现大文件，需要重新核实。")
        stats[name] = {"files": len(sizes), "largest": max(sizes), "total": sum(sizes)}
    for rev in comparison.REVISIONS[1:]:
        s.need(
            archive("diff", "--name-only", rev, REV) == b"README.md\n"
            and int(archive("cat-file", "-s", rev + ":README.md")) < s.MAIN_SIZE,
            "早期版本文件表发生变化。",
        )
    return stats


def sessions(tree):
    """Select by the file's stated date, not by a date mentioned in passing."""
    found = {}
    for row in tree.decode().splitlines():
        obj, path = row.split("\t")
        day = re.fullmatch(r"notes/sessions/(\d{4}-\d\d-\d\d)-.+\.md", path)
        if day and day[1] < CUTOFF:
            found[row] = (day[1], obj.split()[2])
    s.need(
        s.sha(("\n".join(found) + "\n").encode()) == SESSION_TREE,
        "截止日期前的会话清单与公开快照不符。",
    )
    return list(found.values())


def research_index():
    """Keep the five dated planning papers separate from the session log."""
    files = archive("ls-tree", "-r", REV, "notes/research/")
    s.need(s.sha(files) == RESEARCH_TREE, "研究目录与公开修订不符。")
    mentions = {}
    for row in files.decode().splitlines():
        path = row.split("\t")[1]
        raw = archive("cat-file", "blob", row.split()[2], folder=s.ROOT).decode()
        if "**Researched:** 2026-11-27" not in raw.splitlines()[:12]:
            continue
        label = Path(path).stem
        lower = raw.lower()
        s.need(
            profile.MAIN_NAME not in lower
            and s.MAIN not in lower
            and not re.search(r"\b89[,_ ]?067[,_ ]?221\b", lower),
            "早期文档中出现了独立主程序标识。",
        )
        mentions[label] = lower.count("zr__0200.bin")
        if label == "SUMMARY":
            heading = raw.index("### Expected Features")
            s.need(
                heading
                < raw.index("Stock ZR C 2.00")
                < raw.index("### Architecture Approach"),
                "早期启动条目所在章节已变化。",
            )
    s.need(
        len(mentions) == 5 and "SUMMARY" in mentions and all(mentions.values()),
        "研究文档日期或更新包记录有变化。",
    )
    return {
        "research_date": "2026-11-27",
        "updater_mentions": mentions,
        "main_name_size_or_digest_mentions": 0,
        "heading": "Expected Features",
        "tree_sha256": RESEARCH_TREE,
    }


def identity_index():
    commits = archive("log", "--format=%H %cI", REV).decode().splitlines()
    s.need(
        tuple(c.split()[0] for c in commits) == comparison.REVISIONS
        and all(c.split()[1][:10] == "2026-12-07" for c in commits),
        "归档历史不一致。",
    )
    revs = [
        sessions(archive("ls-tree", "-r", r, "notes/sessions/"))
        for r in comparison.REVISIONS
    ]
    s.need(revs[0] == revs[1] == revs[2], "三个提交中的早期会话不同。")
    counts = Counter()
    rows = []
    for day, blob in revs[0]:
        raw = archive("cat-file", "blob", blob, folder=s.ROOT).decode().lower()
        s.need("2026-12-05" in raw.splitlines()[2], "笔记转档日变化。")
        counts[day] += 1
        locations = {
            name: [i for i, line in enumerate(raw.splitlines(), 1) if term in line]
            for name, term in (
                ("name", profile.MAIN_NAME),
                ("size", f"{s.MAIN_SIZE:,}"),
                ("digest", s.MAIN),
            )
        }
        if any(locations.values()):
            result = raw.find("## part 2")
            s.need(
                result >= 0
                and all(
                    not locations[k] or raw.find(x) >= result
                    for k, x in (
                        ("name", profile.MAIN_NAME),
                        ("size", f"{s.MAIN_SIZE:,}"),
                    )
                ),
                "须重新区分计划和结果。",
            )
            rows.append({"date": day, "document": blob, "lines": locations})
    s.need(
        counts == {"2026-11-27": 1, "2026-11-28": 6}
        and len(rows) == 2
        and all(r["date"] == "2026-11-28" for r in rows)
        and [r["lines"] for r in rows]
        == [
            {"name": [], "size": [60], "digest": []},
            {"name": [131, 187, 188], "size": [133], "digest": []},
        ],
        "早期记录的名称、长度或完整摘要需要复查。",
    )
    return {
        "archive_commits": commits,
        "notes_by_date": dict(counts),
        "converted": "2026-12-05",
        "tree_sha256": SESSION_TREE,
        "result_mentions": rows,
    }


def pinned(path, digest):
    data = archive("cat-file", "blob", REV + ":" + path, folder=s.ROOT)
    s.need(s.sha(data) == digest, "旧版检查脚本或文档变化。")
    return data.decode()


def checks():
    vm = ast.parse(
        pinned(
            "tools/zr_vm.py",
            "f9b2e30fca547dad46062fa00c0d259c5d91bb1132d636b3f36faf027149c7d2",
        )
    )
    qemu = ast.parse(
        pinned(
            "tools/zr_qemu_qualify.py",
            "69c64d5ab8a401536002d932eef52c8d42d5ce1a731f9e92a0ba00eb89ff9f4d",
        )
    )
    lifecycle = next(
        f for f in vm.body if getattr(f, "name", None) == "qualify_vm_lifecycle"
    )

    def declaration(tree, key):
        return next(
            n.value
            for n in tree.body
            if isinstance(n, ast.AnnAssign) and getattr(n.target, "id", None) == key
        )

    def literal_names(nodes):
        names = []
        for node in nodes:
            if not isinstance(node, ast.Constant) or not isinstance(node.value, str):
                raise s.Stop("检查项名称必须是字符串常量。")
            names.append(node.value)
        return names

    checks = declaration(lifecycle, "checks")
    expected = declaration(qemu, "EXPECTED_CHECK_KEYS")
    if not isinstance(checks, ast.Dict) or not isinstance(expected, ast.Tuple):
        raise s.Stop("原始检查清单结构已变化。")
    one = literal_names(checks.keys)
    two = literal_names(expected.elts)
    scripts = {
        n.value
        for n in ast.walk(qemu)
        if isinstance(n, ast.Constant) and isinstance(n.value, str)
    }
    doc = pinned("docs/zr-qemu-c200-inputs.md", h.NOTES_SHA)
    ready = pinned(
        "notes/sessions/2026-11-28-zr200-emulator-readiness.md",
        "4160be2ecd751d9f316b2a89afe7e9299aabdace8550aca8b0e75eeeb2a9f937",
    )
    s.need(
        len(one) == 10
        and len(two) == 9
        and all("tools/" + n + ".py" in scripts for n in board.NAMES)
        and all(
            t in doc
            for t in (
                board.REV,
                "2026-11-27",
                "all 9 EMU-02 checks",
                "all 10 EMU-01 checks",
                s.MAIN,
                "Present locally (gitignored)",
                "payloads/official-2.00/" + profile.MAIN_NAME,
            )
        )
        and "Firmware-free prep only" in ready
        and profile.MAIN_NAME not in ready,
        "旧版检查范围或输入状态有变化。",
    )
    return {
        "emu_01": one,
        "emu_02": two,
        "named_in_readiness": False,
        "main_marked_local_in_nov29_inventory": True,
        "original_receipts_replayed": False,
    }


def comparison_at_cutoff():
    # These are commit dates in the retained histories, not publication times.
    heads = {}
    for repo, head, wanted in (
        (h.ZR, s.COMMIT, h.BASE),
        (h.Z8, h.Z8_HEAD, h.Z8_HEAD),
        (h.NFP, h.RELEASE, TAG),
    ):
        row = (
            h.git(
                repo,
                "log",
                "-1",
                "--first-parent",
                "--until=2026-11-28T23:59:59Z",
                "--format=%H %cI",
                head,
            )
            .decode()
            .strip()
        )
        s.need(row.split()[0] == wanted, "截止日的来源提交变化。")
        heads[repo] = row
    guide = h.public(
        h.ZR,
        h.BASE,
        "docs/zr-inputs.md",
        "715d5a3510ef8c175aa67178498c5f0c7bf3f3310d3755041fd9e65e7ba4072e",
    )
    first = (
        h.git(
            h.ZR,
            "log",
            "--diff-filter=A",
            "--format=%H %cI",
            s.COMMIT,
            "--",
            provenance.BUILDER,
        )
        .decode()
        .strip()
    )
    script = h.public(h.ZR, h.FIRST, provenance.BUILDER, s.FILES[provenance.BUILDER])
    runtime = h.public(
        h.Z8,
        h.Z8_HEAD,
        "tools/runtime.py",
        "b02e64be06be4bbfa781ee50e2e5c899fd13898e86f8015652b8c3e5eb18eaf8",
    )
    report = json.loads(
        h.public(
            h.NFP,
            TAG,
            h.REPORT,
            "d99ab8319acd30873f1db48b5f6bf709159103b8fd22e364d57666dc5fec83a6",
        )
    )
    cases = Counter(
        x["startup"] for x in report["cases"] if x["bounded_startup"] == "PASS"
    )
    s.need(
        b"C1.11" in guide
        and b"88,157,349" in guide
        and b"--firmware" in guide
        and first.startswith(h.FIRST + " 2026-12-15")
        and s.MAIN.encode() in script
        and b"81807709" in runtime
        and b"original Z8 C3.11 MAIN" in runtime
        and report["release"] == "v0.5.1"
        and len(report["cases"]) == 15
        and cases == {"emulator": 14, "camera": 1},
        "公开资料的版本或结果不符。",
    )
    return {
        "first_parent_asof_utc": heads,
        "first_gui_builder": first,
        "gui_path_check": provenance.writes(script),
        "zr_profile": "C1.11",
        "z8_profile": "C3.11",
        "z8_validation_release": report["release"],
        "reported_bounded_startup": dict(cases),
    }


def local():
    return {
        "schema": "zr-before-nov29/1",
        "notes": identity_index(),
        "research": research_index(),
        "public_file_sizes": snapshot_sizes(),
        "qualification": checks(),
        "sources": comparison_at_cutoff(),
    }


def api(path):
    url = "https://api.github.com/repos/" + path
    request = urllib.request.Request(
        url,
        headers={
            "Accept": "application/vnd.github+json",
            "User-Agent": "zr-history-public-metadata",
        },
    )
    with urllib.request.urlopen(request, timeout=15) as res:
        data = res.read(512001)
        s.need(
            res.geturl() == url and len(data) <= 512000, "公开元数据地址或长度有变。"
        )
    return json.loads(data)


def current_files(tree):
    """Check each public file entry even if its former parent is unavailable."""
    s.need(
        tree["sha"] == TREE_ID and tree["truncated"] is False,
        "公开目录不完整或提交所指目录已改变。",
    )
    paths = []
    sized = []
    sizes = []
    for item in tree["tree"]:
        if item["type"] == "tree" and item["mode"] == "040000":
            continue
        size = item.get("size")
        s.need(
            item["type"] == "blob"
            and item["mode"] == "100644"
            and type(size) is int
            and size >= 0
            and isinstance(item["sha"], str)
            and re.fullmatch(r"[a-f0-9]{40}", item["sha"]) is not None
            and isinstance(item["path"], str)
            and not any(c in item["path"] for c in "\r\n\t"),
            "公开清单中有非预期条目。",
        )
        prefix = f"{item['mode']} blob {item['sha']}"
        paths.append(f"{prefix}\t{item['path']}\n")
        sized.append(f"{prefix} {size}\t{item['path']}\n")
        sizes.append(size)
    s.need(
        bool(sizes) and s.sha("".join(sized).encode()) == SIZED_FILES,
        "公开目录中的路径、文件编号、次序或长度有变。",
    )
    notes = sessions("".join(paths).encode())
    return {
        "files": len(sizes),
        "largest": max(sizes),
        "total": sum(sizes),
        "entries_with_sizes_sha256": SIZED_FILES,
        "notes_tree_sha256": SESSION_TREE,
        "early_notes": len(notes),
    }


def current_network():
    """Use only the named repository's public commit and tree, never a mirror."""
    meta = api(XLAB)
    s.need(
        meta["full_name"] == XLAB
        and type(meta["id"]) is int
        and meta["id"] == REPO_ID
        and meta["created_at"] == REPO_CREATED
        and type(meta["fork"]) is bool,
        "研究仓库身份或公开元数据已改变。",
    )
    commit = api(f"{XLAB}/git/commits/{REV}")
    s.need(
        commit["sha"] == REV and commit["tree"]["sha"] == TREE_ID,
        "待复核提交与目录不匹配。",
    )
    files = current_files(api(f"{XLAB}/git/trees/{TREE_ID}?recursive=1"))
    return {
        "schema": "zr-before-current/1",
        "repository": XLAB,
        "id": REPO_ID,
        "created_utc": REPO_CREATED,
        "commit": REV,
        "tree": TREE_ID,
        "fork": meta["fork"],
        "parent_listed": isinstance(meta.get("parent"), dict),
        "source_listed": isinstance(meta.get("source"), dict),
        "files": files,
        "owner_matches_comment": None,
        "parent_notice_checked": False,
        "main_obtained": False,
        "native_menu_verified": False,
    }


def network():
    """No search for firmware. Fetch only public metadata and one issue statement."""
    repo = XLAB
    fork = api(repo)
    s.need(
        fork.get("fork") is True
        and all(
            isinstance(fork.get(k), dict) and fork[k].get("full_name") == PARENT
            for k in ("source", "parent")
        ),
        "公开分支关系变化，需要重新核实。",
    )
    note = api("WonderLantern/zr-qemu/issues/comments/7230221427")
    s.need(
        note["created_at"] == note["updated_at"] == COMMENT
        and fork["parent"]["owner"]["id"] == note["user"]["id"]
        and "I cannot contribute captures or plaintext"
        in " ".join(note["body"].split())
        and profile.MAIN_NAME not in note["body"],
        "原作者公开评论或归属变化。",
    )
    head = api(PARENT + "/commits?per_page=1")[0]
    root = api(PARENT + "/git/trees/main")
    s.need(
        head["sha"] == root["sha"] == NOTICE
        and [c["sha"] for c in head["parents"]] == [REV]
        and not root["truncated"]
        and [x["path"] for x in root["tree"]] == ["README.md"],
        "公开撤档说明的提交关系变化。",
    )
    tree = api(repo + "/git/trees/" + REV + "?recursive=1")
    s.need(not tree["truncated"] and tree["sha"] == REV, "公开目录有截断。")
    entries = sessions(
        "".join(
            f"{x['mode']} {x['type']} {x['sha']}\t{x['path']}\n" for x in tree["tree"]
        ).encode()
    )
    sizes = [x["size"] for x in tree["tree"] if x["type"] == "blob"]
    s.need(
        len(sizes) == 156 and max(sizes) == 98391 and sum(sizes) == 2948439,
        "远端清单长度有变化。",
    )
    return {
        "schema": "zr-before-public/1",
        "public_file_sizes": {
            "files": len(sizes),
            "largest": max(sizes),
            "total": sum(sizes),
        },
        "comment_utc": COMMENT,
        "owner_matches_comment": True,
        "main_named_in_comment": False,
        "parent_readme": NOTICE,
        "readme_commit_utc": head["commit"]["committer"]["date"],
        "readme_parent": REV,
        "fork_created_utc": fork["created_at"],
        "notes_tree_sha256": SESSION_TREE,
        "public_early_notes": len(entries),
    }


if __name__ == "__main__":
    p = argparse.ArgumentParser(
        description="只校对日期、公开声明和资料清单。默认使用本机 Git 记录。",
        allow_abbrev=False,
    )
    mode = p.add_mutually_exclusive_group()
    mode.add_argument(
        "--current",
        action="store_true",
        help="只复核当前公开仓库的固定文件表和会话清单，不核对作者。",
    )
    mode.add_argument(
        "--online",
        action="store_true",
        help="严格复核原父仓库关系和评论。原关系不再公开时会失败。",
    )
    args = p.parse_args()
    try:
        if args.current:
            value = current_network()
        else:
            value = network() if args.online else local()
    except (
        OSError,
        subprocess.SubprocessError,
        ValueError,
        KeyError,
        TypeError,
        IndexError,
        StopIteration,
        s.Stop,
    ):
        raise SystemExit(
            "公开记录已变、缓存不齐或网络不可用。严格归属核对失败时可用 --current 单独核对清单。"
        ) from None
    print(json.dumps(value, indent=2, sort_keys=True, ensure_ascii=False))
