"""Reconcile dated reports with the two GUI snapshots, without running a guest.

Git operations are offline, anchored to public commits, with no checkout.
The notes scan emits counts and line numbers only. No camera file is required.
"""

import argparse
import ast
import json
import os
import subprocess
import sys
import tarfile
from datetime import UTC, datetime
from pathlib import Path

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from dev.c200.d25 import profile
from dev.c200.d25.verify import exact
from dev.c200.five import provenance
from dev.c200.native import source as s

PARENT = "a188b3726b91eab6ae7ea217d0550f62887d10cf"
FIRST = "4fe4c789905744196f6d0845e966e6e23e1db326"
XLAB = "f80ad885131dbbaabd9d6292f7b83b951af68157"
VERSIONS = (FIRST, s.COMMIT)
FILES = {
    "zrui/macos/build.sh": "1f7e23f1557d32a95e833baa38197801458b5d03c4072f6070b0bf4c3780c16f",
    "zrui/macos/main.swift": "2aae012535634d44284e35c95da4eaa4f810510f7a16106563de411e06f7be77",
    "zrui/macos/make_icon.swift": "90803f23d8a4f8b7868070e04258cef30cb48c02fbe2d6d54ba3adfe7fab6ea6",
    **s.FILES,
    "docs/images/menu.png": "1407e4743ea7321e50dd13f437a706142db0feeae9f4c71089c58145b11fc4ef",
    "docs/images/recording.png": "dadee1fafbdf3d2df0f513ae2a60cdb7e5ac348da32888105b5050d531fedc32",
    "docs/images/live-view.png": "a60b2772abd9bf20c39c6a28ea80affc5578a4a60e37d9d6f491751556fe42ed",
}
MARKERS = {
    "name": profile.MAIN_NAME,
    "alias": "main-c200.bin",
    "updater": "ZR__0200.bin",
    "update_sha256": s.UPDATE,
    "main_sha256": s.MAIN,
    "main_prefix_8": s.MAIN[:8],
    "launch": "launch.json",
    "gui": "zr-gui",
    "frontend": "zrui",
    "gui_account": "kaconAh",
}
HEADERS = {
    "converted": "Converted to a normal note on 2026-12-05",
    "image": "docs/images/menu.png",
}


def git(repo, *args, empty=False, data=b""):
    command = ["/usr/bin/git", "--no-replace-objects", "-C", repo, *args]
    run = subprocess.run(
        command,
        check=False,
        input=data,
        env={
            **s.CLEAN,
            "GIT_NO_LAZY_FETCH": "1",
            "GIT_CONFIG_NOSYSTEM": "1",
            "GIT_CONFIG_GLOBAL": os.devnull,
            "GIT_TERMINAL_PROMPT": "0",
            "GIT_ALLOW_PROTOCOL": "",
        },
        capture_output=True,
        timeout=35,
    )
    if empty and run.returncode == 1 and not run.stdout and not run.stderr:
        return b""
    s.need(
        run.returncode == 0, "未取得指定的公开 Git 记录，检查本地仓库是否有完整历史。"
    )
    return run.stdout


def raw(repo, rev, path):
    s.need(rev in VERSIONS and path in FILES, "只读固定公开修订的指定文件。")
    data = git(repo, "cat-file", "blob", rev + ":" + path)
    exact(s.sha(data), FILES[path])
    return data


def matches(repo, rev, tag, paths=()):
    s.need(rev in (*VERSIONS, XLAB), "版本不符。")
    needle = (MARKERS | HEADERS)[tag]
    # Never collect surrounding instructions, paths outside the tree or Git identities.
    lines = git(
        repo,
        "grep",
        "--no-textconv",
        "-I",
        "-i",
        "-n",
        "-o",
        "-F",
        "-e",
        needle,
        rev,
        "--",
        *paths,
        empty=True,
    )
    result = []
    for row in lines.decode().splitlines():
        commit, path, n, token = row.split(":")
        exact([commit, token.casefold()], [rev, needle.casefold()])
        result.append((path, int(n)))
    return result


def dated(repo):
    directory = "notes/sessions/"
    files = (
        git(repo, "ls-tree", "-r", "--name-only", XLAB, directory).decode().splitlines()
    )
    out = {}
    for day, expected in (("2026-11-28", 6), ("2026-11-29", 20)):
        names = [
            name
            for name in files
            if name.startswith(directory + day + "-") and name.endswith(".md")
        ]
        exact(len(names), expected)
        converted = matches(repo, XLAB, "converted", names)
        exact(converted, [(name, 3) for name in names])
        by = {tag: matches(repo, XLAB, tag, names) for tag in MARKERS}
        shared = set(by["name"]) & set(by["main_prefix_8"])
        out[day] = {
            "sessions": len(names),
            "converted_on_2026_12_05": len(converted),
            "literal_counts": {k: len(v) for k, v in by.items()},
            "name_and_prefix_same_line": [
                {"document": Path(path).name, "line": line}
                for path, line in sorted(shared)
            ],
        }
    registry = matches(repo, XLAB, "main_sha256", ("docs/zr-qemu-c200-inputs.md",))
    exact(registry, [("docs/zr-qemu-c200-inputs.md", 35)])
    return {
        "commit": XLAB,
        "sessions_by_note_date": out,
        "separate_table_sha256_line": 35,
    }


def inventory(repo, inherited):
    """Count reachable blobs even when absent in the latest checkout."""
    ids = git(repo, "rev-list", "--objects", "--no-object-names", s.COMMIT)
    table = git(repo, "cat-file", "--batch-check=%(objecttype) %(objectsize)", data=ids)
    lines = [line.split() for line in table.decode().splitlines()]
    s.need(
        len(lines) == len(ids.splitlines())
        and all(
            kind in {"commit", "tree", "blob"} and size.isdecimal()
            for kind, size in lines
        ),
        "本地历史不完整。",
    )
    sizes = [int(n) for kind, n in lines if kind == "blob"]
    tags = [name for name in MARKERS if name != "gui"]
    patterns = [item for key in tags for item in ("-e", MARKERS[key])]
    hits = git(
        repo,
        "grep",
        "--no-textconv",
        "-I",
        "-i",
        "-o",
        "-F",
        *patterns,
        *inherited,
        "--",
        empty=True,
    )
    return {
        "unique_blobs": len(sizes),
        "largest_blob_bytes": max(sizes),
        "matched_main_size": sizes.count(s.MAIN_SIZE),
        "inherited_commits": len(inherited),
        "inherited_text_queries": tags,
        "inherited_text_hits": len(hits.splitlines()),
    }


def history(repo):
    chain = git(repo, "rev-list", "--reverse", s.COMMIT).decode().splitlines()
    exact(len(chain), 14)
    exact(chain[-3:], [PARENT, FIRST, s.COMMIT])
    delta = (
        git(repo, "diff-tree", "-r", "--no-commit-id", "--name-only", FIRST, s.COMMIT)
        .decode()
        .splitlines()
    )
    exact(delta, ["README.md"])
    snapshots = []
    for rev, prior in ((FIRST, PARENT), (s.COMMIT, FIRST)):
        metadata = (
            git(repo, "show", "-s", "--format=%P %T %ct", rev).decode().strip().split()
        )
        exact(metadata[0], prior)
        stamp = datetime.fromtimestamp(int(metadata[2]), UTC).isoformat()
        files = git(repo, "ls-tree", "-r", "-l", rev).decode().splitlines()
        sizes = [int(row.split()[3]) for row in files]
        found = {}
        for tag in ("name", "alias", "updater", "update_sha256", "main_sha256"):
            found[tag] = [
                {"path": path, "line": n} for path, n in matches(repo, rev, tag)
            ]
        tool = raw(repo, rev, "tools/prepare_firmware.py")
        tree = ast.parse(tool)
        required = sorted(
            n.args[0].value
            for n in ast.walk(tree)
            if isinstance(n, ast.Call)
            and isinstance(n.func, ast.Attribute)
            and n.func.attr == "add_argument"
            and any(
                k.arg == "required"
                and isinstance(k.value, ast.Constant)
                and k.value.value is True
                for k in n.keywords
            )
        )
        exact(required, ["--dump", "--main"])
        snapshots.append(
            {
                "revision": rev,
                "parent": prior,
                "tree": metadata[1],
                "committed_utc": stamp,
                "files": len(files),
                "largest_file_bytes": max(sizes),
                "matched_main_file_size": sizes.count(s.MAIN_SIZE),
                "readme_menu_image_lines": [
                    n for _, n in matches(repo, rev, "image", ("README.md",))
                ],
                "text_hits": found,
                "preparer_outputs": provenance.writes(tool),
                "requires_main_and_camera_input": True,
            }
        )
    return {
        "reachable_commits": len(chain),
        "all_history": inventory(repo, chain[:-2]),
        "changes_between_gui_revisions": delta,
        "snapshots": snapshots,
    }


def run(gui, xlab):
    return {
        "schema": "zr-gui-authorship/1",
        "xlab": dated(xlab),
        "gui": history(gui),
        "shared_private_input_proven": False,
        "original_image_creation_reproduced": False,
        "native_menu_confirmed": False,
    }


def main():
    cli = argparse.ArgumentParser(
        allow_abbrev=False,
        description="复核文件身份和作者时间线。只有 --accounts 访问 GitHub。",
    )
    cli.add_argument("--gui", type=Path, help="本机 zr-gui 完整公开仓库")
    action = cli.add_mutually_exclusive_group(required=True)
    action.add_argument(
        "--inspect-gui",
        type=Path,
        help="只读检查指定旧目录。可另用 --gui 指定原版仓库以核对启动清单。",
    )
    action.add_argument(
        "--accounts",
        action="store_true",
        help="仅查询 GitHub 公开元数据，比对仓库和署名。",
    )
    action.add_argument(
        "--xlab", type=Path, help="有原项目公开 main 历史的 ZR-XLAB 仓库"
    )
    action.add_argument(
        "--host",
        action="store_true",
        help="仅限 macOS。在空目录重编窗口并测试独立服务，不启动相机。",
    )
    action.add_argument(
        "--pristine",
        type=Path,
        help="使用已核对的 QEMU 10.2.4 官方源码包和原版 zr-gui 重编，跑六项无程序对照。",
    )
    action.add_argument(
        "--trace",
        action="store_true",
        help="无相机文件对照。用本机已核对的 QEMU 暂停启动，检查原版服务报告的错误。",
    )
    action.add_argument(
        "--screens",
        action="store_true",
        help="只读原版仓库的三张公开截图并检查菜单识别结果。",
    )
    a = cli.parse_args()
    if a.accounts and a.gui:
        cli.error("--accounts 不接收本地目录。")
    if not a.accounts and not a.inspect_gui and not a.gui:
        cli.error("需要用 --gui 指定本机的公开仓库。")
    try:
        if a.inspect_gui:
            from dev.c200.main_source import author_folder

            report = author_folder.inspect(a.inspect_gui, a.gui)
        elif a.accounts:
            from dev.c200.main_source import author_accounts

            report = author_accounts.online()
        elif a.pristine:
            from dev.c200.main_source import author_stock

            report = author_stock.pristine(a.gui, a.pristine)
        elif a.trace:
            from dev.c200.main_source import author_trace

            report = author_trace.trace(a.gui)
        elif a.host or a.screens:
            from dev.c200.main_source import author_host

            report = author_host.host(a.gui) if a.host else author_host.screens(a.gui)
        else:
            report = run(a.gui, a.xlab)
    except (
        s.Stop,
        OSError,
        ValueError,
        TypeError,
        KeyError,
        IndexError,
        subprocess.SubprocessError,
        tarfile.TarError,
    ) as exc:
        raise SystemExit(
            str(exc) if isinstance(exc, s.Stop) else "未完成原版入口复核。"
        ) from None
    print(json.dumps(report, indent=2, sort_keys=True))
    if a.inspect_gui and not report["main_identity_verified"]:
        raise SystemExit(2)


if __name__ == "__main__":
    main()
