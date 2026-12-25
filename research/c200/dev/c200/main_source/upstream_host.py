"""Negative controls for tools/run_zr.py. Only missing or zero-filled inputs.

The outer launcher runs this module in a fresh macOS build or sends its text
to an isolated Linux container. No command accepts a firmware or resource path.
"""

import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

TOOLS = "1f79f89b70abb8eb8c20f1e052c723bd119891fb703892843301b20dfc96c75d"
COMPILED = "04ab624d014c3b1b644d48298f719bba4b06aacdda5a9a9e2abd6b3da5edd519"
BARS = "93cb9fb7747f69d22c0b2d191507afd706971be85d523d7a81d2a3317afcc60a"
MACHINE = "639773b4ac450e3b733fa5eceec4912f965a06d3c4f7a1b1666c9d6aeeb3a40d"
PREVIEW = "tools/zr/profiles/zr-native-preview.json"
PREVIEW_PIN = "8df16b647c3be53601e85555178b8850a00d65cbbe31935dd753ead7d9e88804"
FIXED_PIN = "0e80118aecaaa865fa66eeeaa1af738c032cfff1f43254070c38f25b49e7d137"
ENTRY = "eg2210_0200i0.b"
ALIAS = "main-c200.bin"
MODES = ("preview", "photo", "main10", "r3d")
CASES = {
    "missing": (ENTRY, None),
    "empty": (ENTRY, 0),
    "zeros_c111": (ENTRY, 88_157_349),
    "zeros_c200": (ENTRY, 89_067_221),
    "zeros_alias": (ALIAS, 89_067_221),
    "zeros_update_length": (ENTRY, 118_069_856),
}
ERRORS = {
    "path": (2, "run_zr.py: error: All three local input paths must exist"),
    "legacy_manifest": (
        1,
        "FileNotFoundError: [Errno 2] No such file or directory: '/tmp/qbuild/build/qemu-system-aarch64'",
    ),
    "continuous": (
        1,
        "ValueError: continuous shutter requires 1..8 separate half/full/half sequences",
    ),
    "timeout": (
        2,
        "probe_zr_mcu.py: error: liveview deadline requires a post-shot or video visibility gate",
    ),
    "focus": (
        2,
        "probe_zr_mcu.py: error: unique interior release states and visible rows0..6 required",
    ),
    "identity": (1, "ValueError: invalid slug or firmware fingerprint"),
}

# The launcher does not propagate -I to its Python child. Place an observer
# only in our private test environment. It sees no real camera files.
OBSERVER = r"""
import os, sys
def guard(event, args):
    if event == "open" and args[0] == os.environ["ZR_TEST_PATH"]:
        os.write(2, b"[test-input-open]\n")
    if event == "subprocess.Popen":
        if args[1][:3] != [sys.executable, "-B", os.environ["ZR_TEST_CHILD"]]:
            os.write(2, b"[unexpected-child]\n")
            raise RuntimeError("Unexpected child")
        os.write(2, b"[python-child]\n")
sys.addaudithook(guard)
os.write(2, b"[observer-installed]\n")
"""

ARCHIVE = r"""
import os, sys
from pathlib import Path
from types import SimpleNamespace
sys.path.insert(0, str(Path("tools/zr").resolve()))
import shared_z9_build as module
output = Path(sys.argv[1])
module.archive(SimpleNamespace(out=output, data={}), module.validate())
"""


def need(ok):
    if not ok:
        raise ValueError("Unexpected host control, input, or build identity")


def digest(data):
    return hashlib.sha256(data).hexdigest()


def fingerprint(data):
    return digest(json.dumps(data, sort_keys=True, separators=(",", ":")).encode())


def file_sha(path):
    with path.open("rb") as handle:
        return hashlib.file_digest(handle, "sha256").hexdigest()


def checked_tools(src):
    paths = [src / "tools" / n for n in ("run_zr.py", "make_cmos.py")]
    paths.extend(p for p in (src / "tools/zr").rglob("*") if p.is_file())
    values = {p.relative_to(src).as_posix(): file_sha(p) for p in paths}
    need(len(values) == 98 and fingerprint(values) == TOOLS)
    return values


def preview(raw, step):
    """Only adjust the half-press preview in a disposable copy."""
    need(type(step) is int and step in range(4) and digest(raw) == PREVIEW_PIN)
    if step == 0:
        return raw
    config = json.loads(raw)
    args = config["arguments"]
    keys = args["mode_keys"].split(",")
    need(len(keys) == 26 and keys[-1] == "half" and "full" not in keys)
    need(args["mode_continuous_shutter"] is True)
    args["mode_continuous_shutter"] = False
    if step >= 2:
        need(
            args["mode_post_capture_ready"] is False
            and args.get("mode_video_ready_after_state") is None
        )
        need(args["mode_liveview_timeout_seconds"] == 10)
        args["mode_liveview_timeout_seconds"] = None
    if step == 3:
        pairs = args["mode_focus_after_state"].split(",")
        inside = [p for p in pairs if int(p.split(":")[0]) < 2 * len(keys)]
        need(
            len(inside) == 12
            and [p for p in pairs if p not in inside]
            == ["58:3", "62:3", "66:3", "76:3", "80:3"]
        )
        args["mode_focus_after_state"] = ",".join(inside)
    output = (json.dumps(config, indent=2) + "\n").encode()
    need(step != 3 or digest(output) == FIXED_PIN)
    return output


def environment(tmp):
    return {
        "HOME": str(tmp),
        "TMPDIR": str(tmp),
        "PATH": "/usr/bin:/bin",
        "LC_ALL": "C",
        "PYTHONDONTWRITEBYTECODE": "1",
        "PYTHONNOUSERSITE": "1",
    }


def invoke(args, cwd, env):
    return subprocess.run(
        args,
        cwd=cwd,
        env=env,
        stdin=subprocess.DEVNULL,
        capture_output=True,
        timeout=35,
        check=False,
    )


def attempt(copy, tmp, mode, case, step, expected):
    name, length = CASES[case]
    path = tmp / name
    target = tmp / f"check-{mode}-{case}-{step}".replace("_", "-")
    need(not path.exists() and not path.is_symlink() and not target.exists())
    if length is not None:
        with path.open("xb") as stream:
            stream.truncate(length)
        path.chmod(0o400)
    try:
        call = [
            sys.executable,
            "-B",
            str(copy / "tools/run_zr.py"),
            "--firmware",
            str(path),
            "--resources",
            str(tmp / "empty"),
            "--raw",
            str(tmp / "bars.raw"),
            "--output",
            str(target),
            "--profile",
            mode,
        ]
        env = dict(
            environment(tmp),
            PYTHONPATH=str(tmp / "observer"),
            ZR_TEST_CHILD=str(copy / "tools/zr/probe_zr_mcu.py"),
            ZR_TEST_PATH=str(path),
        )
        result = invoke(call, copy, env)
        lines = result.stderr.decode().splitlines()
        need(lines and (result.returncode, lines[-1]) == ERRORS[expected])
        child = int(length is not None)
        opened = lines.count("[test-input-open]")
        need(lines.count("[observer-installed]") == 1 + child)
        need(
            lines.count("[python-child]") == child and "[unexpected-child]" not in lines
        )
        need(opened == int(expected == "identity") and not target.exists())
        if length is not None:
            need(path.stat().st_size == length)
        return {"stop": expected, "exit": result.returncode, "input_opens": opened}
    finally:
        if length is not None:
            path.unlink()


def controls(src, tmp, legacy):
    original = checked_tools(src)
    copy = tmp / "runner"
    for filename in original:
        target = copy / filename
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src / filename, target)
    (copy / "qemu").symlink_to(src / "qemu", target_is_directory=True)
    (copy / ".local").mkdir()
    shutil.copyfile(
        src / ".local/build-manifest.json", copy / ".local/build-manifest.json"
    )
    need(checked_tools(copy) == original)
    (tmp / "observer").mkdir()
    (tmp / "observer/sitecustomize.py").write_text(OBSERVER)
    (tmp / "empty").mkdir()
    pattern = tmp / "bars.raw"
    generated = invoke(
        [
            sys.executable,
            "-I",
            "-B",
            str(copy / "tools/make_cmos.py"),
            "--width",
            "6016",
            "--height",
            "4016",
            "--bits",
            "14",
            "--output",
            str(pattern),
        ],
        copy,
        environment(tmp),
    )
    need(generated.returncode == 0 and file_sha(pattern) == BARS)
    rows = {}
    for mode in MODES:
        if legacy:
            rows[mode] = {
                "empty": attempt(copy, tmp, mode, "empty", 0, "legacy_manifest")
            }
            continue
        norm = "continuous" if mode == "preview" else "identity"
        rows[mode] = {
            case: attempt(
                copy, tmp, mode, case, 0, "path" if case == "missing" else norm
            )
            for case in CASES
        }
    if not legacy:
        raw = (src / PREVIEW).read_bytes()
        for step, expected in enumerate(["timeout", "focus", "identity"], 1):
            (copy / PREVIEW).write_bytes(preview(raw, step))
            rows[f"preview_{step}"] = {
                case: attempt(
                    copy,
                    tmp,
                    "preview",
                    case,
                    step,
                    "path" if case == "missing" else expected,
                )
                for case in (CASES if step == 3 else ("empty",))
            }
        (copy / PREVIEW).write_bytes(raw)
    need(
        checked_tools(src) == checked_tools(copy) == original
        and not any((tmp / "empty").iterdir())
    )
    return rows


def check_archiver(src, tmp, work, receipt):
    output = tmp / "archive"
    output.mkdir()
    env = dict(environment(tmp), WL_ZR_WORK=str(work), WL_ZR_FIRMWARE=str(tmp / ENTRY))
    run = invoke([sys.executable, "-I", "-B", "-c", ARCHIVE, str(output)], src, env)
    need(run.returncode == 0)
    copied = {
        p.relative_to(output).as_posix(): file_sha(p)
        for p in output.rglob("*")
        if p.is_file()
    }
    recorded = json.loads((output / "shared-z9-build-manifest.json").read_bytes())
    need(recorded == receipt)
    copied.pop("shared-z9-build-manifest.json")
    expected = dict(receipt["compiled_sources"])
    expected.update(
        {
            "he-runtime-source/" + k: v
            for k, v in receipt["he_codec_dependency"]["sources"].items()
        }
    )
    need(copied == expected and len(copied) == 69)
    return {
        "compiled_sources": 29,
        "he_sources": 40,
        "manifest": 1,
        "all_identical": True,
    }


def paused(binary, model, tmp):
    # The first test has no virtual clock and should stop at the machine
    # prerequisite. The second uses the recorded host timing. Both paths
    # must be absent. Never register or execute a payload here.
    need(digest(model.encode()) == MACHINE)
    env = environment(tmp)
    listing = invoke([binary, "-machine", "nikon-zr-lab,help"], tmp, env)
    need(listing.returncode == 0)
    keys = {
        line.split("=", 1)[0].strip()
        for line in listing.stdout.decode().splitlines()
        if "=" in line
    }
    asked = {item.split("=", 1)[0] for item in model.split(",")[1:]}
    need(len(asked) == 45 and asked <= keys)
    observations = {}
    for name in (ENTRY, ALIAS):
        path = tmp / name
        rows = []
        for timed in (False, True):
            need(not path.exists() and not path.is_symlink())
            command = [
                binary,
                "-M",
                model,
                "-kernel",
                path,
                "-smp",
                "4",
                "-m",
                "1024M",
                "-accel",
                "tcg,thread=single",
            ]
            if timed:
                command += ["-icount", "shift=0,sleep=on"]
            command += [
                "-display",
                "none",
                "-serial",
                "none",
                "-monitor",
                "none",
                "-no-reboot",
                "-no-user-config",
                "-nodefaults",
                "-nic",
                "none",
                "-S",
            ]
            result = invoke(command, tmp, env)
            diagnostic = (
                f"Could not open '{path}': No such file or directory"
                if timed
                else "service-core-event-model requires four CPUs and single-thread TCG with -icount"
            )
            need(
                result.returncode == 1
                and result.stderr.decode().strip().endswith(diagnostic)
            )
            rows.append(
                {
                    "icount": timed,
                    "stop": "missing_main" if timed else "clock",
                    "exit": 1,
                }
            )
        observations[name] = rows
    return {
        "advertised": len(keys),
        "selected": len(asked),
        "selected_missing": 0,
        "machine_options_sha256": MACHINE,
        "cpu_paused_requested": True,
        "resources_supplied": 0,
        "observations": observations,
    }


def run(src, executable, model, *, legacy=False):
    need(sys.flags.isolated and sys.dont_write_bytecode)
    receipt = json.loads((src / ".local/build-manifest.json").read_bytes())
    binary = Path(receipt["binary"])
    pin = file_sha(executable)
    need(pin == receipt["binary_sha256"])
    need(
        receipt["qemu_version"] == "10.2.4"
        and fingerprint(receipt["compiled_sources"]) == COMPILED
    )
    if legacy:
        need(
            binary == Path("/tmp/qbuild/build/qemu-system-aarch64")
            and not binary.exists()
        )
    else:
        need(file_sha(binary) == pin and binary.resolve() == binary)
    with tempfile.TemporaryDirectory(prefix="zr-ctrl-") as folder:
        tmp = Path(folder).resolve()
        results = controls(src, tmp, legacy)
        archive = (
            None if legacy else check_archiver(src, tmp, binary.parents[1], receipt)
        )
        board = None if legacy else paused(executable, model, tmp)
    need(file_sha(executable) == pin)
    return {
        "schema": "zr-upstream-host/1",
        "system": sys.platform,
        "binary_sha256": pin,
        "manifest_path_live": not legacy,
        "stock_inputs_sha256": TOOLS,
        "compiled_inventory_sha256": COMPILED,
        "test_pattern_sha256": BARS,
        "preview_sha256": PREVIEW_PIN,
        "disposable_preview_sha256": None if legacy else FIXED_PIN,
        "controls": results,
        "archive": archive,
        "board": board,
        "upstream_files_unchanged": True,
        "camera_files": 0,
        "guest_program_started": False,
        "native_menu_confirmed": False,
        "native_menu_frames": 0,
    }


if __name__ == "__main__":
    need(
        sys.argv[0] == "-" and len(sys.argv) == 3 and sys.argv[1] in {"legacy", "linux"}
    )
    need(sys.platform == "linux" and os.getuid() != 0 and Path.cwd() == Path("/src"))
    print(
        json.dumps(
            run(
                Path("/src"),
                Path("/src/.build/build/qemu-system-aarch64"),
                sys.argv[2],
                legacy=sys.argv[1] == "legacy",
            ),
            sort_keys=True,
        )
    )
