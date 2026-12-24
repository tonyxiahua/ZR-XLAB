"""Exercise stock zr-gui path selection alone, with no programs on disk."""

import json
import os

from dev.c200.native import host, inputs
from dev.c200.native import source as s


def paths():
    with s.dependencies() as (root, prepare, specs), host.isolated(root):
        folder = root / "firmware"
        candidate = folder / "absent"
        other = folder / "another-absent"
        backend = s.load(root / "zrui/stock.py", "zr_stock_controls")
        machine = host.machine(backend, root / "check")
        record = folder / "launch.json"
        s.need(
            backend.RUN_RECORD == record and not folder.exists(), "前端路径隔离不完整。"
        )
        os.environ["ZRUI_FIRMWARE"] = str(other)
        try:
            machine._build_argv(machine.runs_root)
        except FileNotFoundError as err:
            s.need(str(record) in str(err), "前端未报告缺失配置。")
        else:
            raise s.Stop("未检测到缺失启动配置。")
        del os.environ["ZRUI_FIRMWARE"]
        folder.mkdir(mode=0o700)
        argv = inputs.canonical(prepare, specs, folder, candidate)
        inputs.private_file(record, json.dumps({"command": argv}).encode())
        before = machine._build_argv(machine.runs_root)[0]
        os.environ["ZRUI_FIRMWARE"] = str(other)
        after = machine._build_argv(machine.runs_root)[0]
        changes = [
            i for i, (a, b) in enumerate(zip(before, after, strict=True)) if a != b
        ]
        loaders = sum(x.startswith("loader,") for x in before)
        s.need(
            changes == [before.index("-kernel") + 1]
            and host.value(before, "-kernel") == str(candidate)
            and host.value(after, "-kernel") == str(other)
            and loaders == len(specs) == 10
            and list(folder.iterdir()) == [record],
            "配置路径对照不符。",
        )
        return {
            "stock_server": s.FILES["zrui/server.py"],
            "missing_record_refused_with_override": True,
            "changed_arguments": len(changes),
            "changed_only_main_path": True,
            "unchanged_resource_arguments": loaders,
            "created_resource_files": len(list(folder.iterdir())) - 1,
            "started_emulator": False,
        }
