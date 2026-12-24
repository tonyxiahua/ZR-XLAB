"""Trace the firmware-free November qualification checks in a disposable container.

Neither side accepts a camera file. Only the four upstream diagnostic scripts
may launch QEMU. Their input identities are checked before the process starts.
"""

import hashlib
import json
import os
import re
import subprocess
import sys
from pathlib import Path

TAG = "zr-xlab-qemu:a188b37"
REV = "a188b3726b91eab6ae7ea217d0550f62887d10cf"
AUDITOR = "c7808af3ff8d00542c48a9dc2060b27dd87f15f83f41592e7dcadaa388e7c04e"
MANIFEST = "476aa3d9e3e3f633e62559396e99d11820f55cb1623ab413a54b12127fa28f34"
BIN = ".build/build/qemu-system-aarch64"
EXPECTED = "5815e6c6c92c625fc82ed3b3907119b61cd09ce12986752d53e0d48a5b903481"
NAMES = (
    "smoke_qemu",
    "check_video_options",
    "check_service_events",
    "check_receiver_frames",
)

# Observe the subprocess boundary without editing the pinned upstream code.
TRACE = r"""
import hashlib,json,runpy,sys
from pathlib import Path
kind=sys.argv[1]
binary=Path('.build/build/qemu-system-aarch64').resolve()
events=[]
def observe(event, data):
    if event!="subprocess.Popen":return
    file, argv, _, _=data
    if Path(file)!=binary or argv.count('-kernel')!=1 or '-drive' in argv or '-device' in argv:
        raise ValueError("unexpected argv")
    app=Path(argv[argv.index('-kernel')+1])
    if app.is_symlink() or not app.resolve().is_relative_to('/tmp') or app.stat().st_size not in (4,100):
        raise ValueError("unexpected input")
    blob=app.read_bytes()
    if kind=='check_service_events':
        if hashlib.sha256(blob).hexdigest()!='30060654772f67036863c6ace20eb854f152e2f806f4c5868b120a80b666b5c1':
            raise ValueError("wrong service test")
    elif blob!=bytes(4):
        raise ValueError("non-zero input")
    model=argv[argv.index('-M')+1].split(',')[0]
    accel=argv[argv.index('-accel')+1] if '-accel' in argv else 'default'
    events.append([model,len(blob),'-S' in argv,accel])
sys.addaudithook(observe)
sys.path.insert(0,str(Path('tools').resolve()))
tool='tools/'+kind+'.py'
sys.argv=[tool,str(binary)] if kind=='smoke_qemu' else [tool,'--qemu',str(binary),'--output','/tmp/'+kind]
runpy.run_path(tool,run_name='__main__')
print(json.dumps(events))
"""


def need(condition):
    if not condition:
        raise ValueError("公开检查与固定版本或测试范围不符。")


def run(cmd, **kwargs):
    return subprocess.run(
        cmd, check=True, timeout=180, capture_output=True, **kwargs
    ).stdout


def checksum(path):
    with Path(path).open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def exercise():
    need(os.getuid() != 0 and Path.cwd() == Path("/src"))
    need(
        checksum("tools/audit_publication.py") == AUDITOR
        and checksum("publication-manifest.json") == MANIFEST
    )
    exe = checksum(BIN)
    base = [sys.executable, "-B"]
    inventory = json.loads(run([*base, "tools/audit_publication.py"]))
    need(
        inventory["passed"]
        and inventory["reviewed_files"] == 289
        and inventory["runtime_data_excluded"]
    )
    suite = subprocess.run(
        ["sh", "tests/run.sh"], check=True, timeout=100, capture_output=True
    )
    total = int(re.search(rb"Ran (\d+) tests in ", suite.stderr)[1])
    need(total == 33 and suite.stderr.strip().endswith(b"OK"))
    checks = {}
    for name in NAMES:
        lines = run([sys.executable, "-I", "-B", "-c", TRACE, name]).splitlines()
        state, events = map(json.loads, lines[-2:])
        need(state["passed"] is True)
        if name == "smoke_qemu":
            need(not state["cpu_execution"] and not state["proprietary_firmware"])
        if name == "check_video_options":
            option = json.loads(Path("/tmp", name).read_text())
            need(option["binary_sha256"] == exe and not option["native_movie_accepted"])
            need(
                all(
                    not item["firmware_used"] and not item["cpu_execution"]
                    for item in option["reports"]
                )
            )
        if name == "check_receiver_frames":
            need(
                state["binary_sha256"] == exe
                and not state["native_camera_qualified"]
                and not state["proprietary_firmware"]
            )
        checks[name] = {"calls": events, "checks": state.get("checks")}
    return {
        "board_sha256": exe,
        "files": inventory["reviewed_files"],
        "unit_tests": total,
        "pixel_test": True,
        "observations": checks,
        "zr_qemu": REV,
        "schema": "zr-emu02-inputs/1",
        "lima_replayed": False,
        "dedup_card_replayed": False,
        "camera_application_started": False,
        "native_menu_confirmed": False,
    }


def fixed_example():
    z9, zr = "nikon-z9-lab", "nikon-zr-lab"
    return {
        "smoke_qemu": [[z9, 4, True, "default"]],
        "check_video_options": [
            [m, 4, True, "default"] for m in [z9, zr] for _ in range(2)
        ],
        "check_service_events": [[z9, 100, True, "tcg,thread=single"]],
        "check_receiver_frames": [
            [m, 4, False, "qtest"] for m in [z9, zr] for _ in range(4)
        ],
    }


def verify(evidence, *, archived=False):
    """Compare every flag and call, including the difference between false and 0."""
    exe = evidence["board_sha256"]
    need(isinstance(exe, str) and re.fullmatch("[0-9a-f]{64}", exe))
    if archived:
        need(exe == EXPECTED)
    expected = {
        "board_sha256": exe,
        "zr_qemu": REV,
        "files": 289,
        "unit_tests": 33,
        "pixel_test": True,
        "schema": "zr-emu02-inputs/1",
        "observations": {
            name: {"calls": calls, "checks": count}
            for (name, calls), count in zip(
                fixed_example().items(), (None, 108, 13, 138), strict=True
            )
        },
        "lima_replayed": False,
        "dedup_card_replayed": False,
        "camera_application_started": False,
        "native_menu_confirmed": False,
    }
    need(json.dumps(evidence, sort_keys=True) == json.dumps(expected, sort_keys=True))
    calls = [
        call for item in evidence["observations"].values() for call in item["calls"]
    ]
    return {
        "processes": len(calls),
        "zr_processes": sum(row[0] == "nikon-zr-lab" for row in calls),
        "zero_inputs": sum(row[1] == 4 for row in calls),
        "service_test_inputs": sum(row[1] == 100 for row in calls),
        "camera_inputs": 0,
    }


def execute():
    inspect = json.loads(run(["docker", "image", "inspect", TAG]))[0]
    need(
        inspect["Config"]["Labels"]["org.opencontainers.image.revision"] == REV
        and inspect["Architecture"] == "arm64"
    )
    result = run(
        [
            "docker",
            "run",
            "--rm",
            "--pull=never",
            "-i",
            "--read-only",
            "--network",
            "none",
            "--cap-drop=ALL",
            "--security-opt=no-new-privileges",
            "--pids-limit=104",
            "--memory=1408m",
            "--tmpfs",
            "/tmp:rw,exec,size=160m",
            "--user",
            "1000:1000",
            "--entrypoint",
            "python3",
            inspect["Id"],
            "-I",
            "-B",
            "-",
            "container",
        ],
        input=Path(__file__).read_bytes(),
    )
    evidence = json.loads(result)
    verify(evidence)
    return evidence


if __name__ == "__main__":
    if sys.argv == ["-", "container"]:
        value = exercise()
    elif len(sys.argv) == 1:
        value = execute()
    else:
        raise SystemExit("只运行固定的无固件实验，不接收其他选项。")
    print(json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2))
