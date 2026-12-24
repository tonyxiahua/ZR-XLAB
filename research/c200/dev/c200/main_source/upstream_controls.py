"""Exercise unmodified upstream input checks with zero-filled controls only.

This macOS test has no firmware option. No camera images, update files,
camera-specific data, patch software or emulators are supplied to either tool.
"""

import json
import subprocess
import sys
import tempfile
from pathlib import Path

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from dev.c200.authors import history, host_test
from dev.c200.main_source.menu_reports import Z8_MAIN
from dev.c200.native import source as s

Z8_SIZE = 81_807_709
SAMPLES = (
    ("eg2210_0200i0.b", s.MAIN_SIZE),
    ("main-c200.bin", s.MAIN_SIZE),
    ("ZR__0200.bin", s.UPDATE_SIZE),
    ("z8-control.bin", Z8_SIZE),
)


def check():
    s.need(
        sys.platform == "darwin" and sys.flags.isolated and sys.dont_write_bytecode,
        "请在 macOS 使用隔离的 Python 运行。",
    )
    raw = history.git(history.Z8, "archive", "--format=tar", history.Z8_OLD)
    tool = "tools/prepare_firmware.py"
    results = []
    with tempfile.TemporaryDirectory(prefix="zr-host-", dir="/private/tmp") as tmp:
        root = Path(tmp)
        host_test.unpack(raw, root)
        script = root / "prepare_firmware.py"
        with script.open("xb") as f:
            f.write(s.read_public(tool))
        s.need(s.digest(script) == s.FILES[tool], "前端工具版本不符。")
        command, env = host_test.sandbox(root)
        target = root / "no-result"
        for name, length in SAMPLES:
            sample = root / name
            with sample.open("xb") as f:
                f.truncate(length)
            sample.chmod(0o400)
            pin = s.digest(sample, length=length)
            s.need(pin not in (s.UPDATE, s.MAIN, Z8_MAIN), "空白对照意外匹配目标。")
            for tool_id, argv, code, marker in (
                (
                    "zr-gui",
                    [script, "--main", sample, "--dump", "no-body", "--output", target],
                    2,
                    b"error: --main is not",
                ),
                (
                    "z8-qemu",
                    [
                        "tools/run.py",
                        "--check-only",
                        "--firmware",
                        sample,
                        "--qemu",
                        "no-emulator",
                        "--raw",
                        "no-scene",
                        "--output",
                        target,
                    ],
                    1,
                    b"ValueError: Expected original Z8 C3.11 MAIN",
                ),
            ):
                proc = subprocess.run(
                    [*command, *argv],
                    env=env,
                    cwd=root,
                    stdin=subprocess.DEVNULL,
                    capture_output=True,
                    check=False,
                    timeout=18,
                )
                s.need(
                    proc.returncode == code
                    and marker in proc.stderr
                    and not proc.stdout
                    and not target.exists()
                    and s.digest(sample, length=length) == pin,
                    "未能确认上游在主程序身份检查时拒绝测试件。",
                )
                results.append(
                    {
                        "tool": tool_id,
                        "control_filename": name,
                        "bytes": length,
                        "exit": code,
                        "main_rejected": True,
                        "output_created": False,
                    }
                )
            sample.unlink()
    return {
        "schema": "zr-main-upstream-controls/1",
        "scope": "synthetic_zero_files_only",
        "zr_gui": s.COMMIT,
        "z8_qemu": history.Z8_OLD,
        "cases": results,
        "camera_files_used": 0,
        "emulator_started": False,
        "native_menu_confirmed": False,
    }


if __name__ == "__main__":
    if len(sys.argv) != 1:
        raise SystemExit("此自测不接收输入文件。")
    print(json.dumps(check(), indent=2, sort_keys=True))
