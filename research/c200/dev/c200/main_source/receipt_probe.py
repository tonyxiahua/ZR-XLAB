"""Isolated replay of the original session manager using self-written counters.

stdlib only, for the same experiment on the Mac and inside a read-only container.
There is no way to select a program, a QMP command, a manifest or a guest file.
The only imported historical source is the pinned public session manager.
"""

import hashlib
import importlib.util
import json
import re
import sys
import tempfile
import time
from array import array
from itertools import pairwise
from pathlib import Path

SESSION = "8959aadd004d81c8ee5a90ae0172758d2e010fff73b05cc797d282113a28464a"
MODEL = "639773b4ac450e3b733fa5eceec4912f965a06d3c4f7a1b1666c9d6aeeb3a40d"
TABLE = "26f54c2aaeb9c3706b4e722ec34192b7d04e0cbde302d4056a341a9cc7900e3a"
HEADER = "6b970f400d6bb8285538dc540c17449052efe8a55361725be0b1949a70f86002"
PROGRAMS = (
    "bc59d2fa43e98ada66caca597db74e68c64482dd7235edaca6e01132e0e8bdb6",
    "5368fe38cec60a6ba794c59dc4608a3b13b0cf07982e3328439ea4538681387b",
)
LINUX = "8841c5d2415333081352ac88630c1a4c51961d3972e13a7c7c37de4c8076016b"
SIZE = 89_067_221
UI = (9, 19, 67, 80, 86, 90, 98, 100)
ENTRY = 0x40160000
BASE = 0x40000000
END = BASE + 128 * 1024**2
CASES = (
    "empty",
    "only09",
    "all",
    "all_and_0c",
    "program_last",
    "slot_first",
    "slot_last",
    *(f"omit_{i:02X}" for i in UI),
)
BLANK = b"P6\n1 1\n255\n" + bytes(4)


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def canonical(rows):
    return sha(json.dumps(rows, separators=(",", ":")).encode())


def inputs(packet):
    require(set(packet) == {"session", "header", "banks"}, "Unexpected test inputs")
    code = packet["session"].encode()
    head = bytes.fromhex(packet["header"])
    banks = packet["banks"]
    require(
        sha(code) == SESSION
        and len(head) == 256
        and sha(head) == HEADER
        and canonical(banks) == TABLE
        and tuple(b[0] for b in banks) == UI,
        "Unknown source, numeric program or board inventory",
    )
    return code, head, banks


def write(path, data):
    with path.open("xb") as output:
        output.write(data)
    path.chmod(0o400)


def counters(folder, head, tail_error):
    # Bounded streaming equivalent of span.pattern. Check the entire result
    # against the independent paired.py pins before it can reach the subprocess.
    path = folder / "counter.img"
    first = 0x6CB95D21A15D0011
    words, tail = divmod(SIZE - len(head), 8)
    with path.open("xb") as f:
        f.write(head)
        for n in range(0, words, 131072):
            f.write(array("Q", range(first + n, first + min(n + 131072, words))))
        last = bytearray((first + words).to_bytes(8, "little")[:tail])
        last[-1] ^= int(tail_error)
        f.write(last)
    path.chmod(0o400)
    require(
        path.stat().st_size == SIZE and digest(path) == PROGRAMS[tail_error],
        "Wrong numeric counter",
    )
    return path


def slots(case, banks):
    require(case in CASES, "Unknown case")
    if case == "empty":
        return []
    if case == "only09":
        return banks[:1]
    return [b for b in banks if case != f"omit_{b[0]:02X}"]


def marker(number, n, case):
    if number == 9:
        buf = bytearray(array("Q", range(n // 8, 0, -1)))
        if case in ("slot_first", "slot_last"):
            buf[0 if case == "slot_first" else -1] ^= 1
        return bytes(buf)
    # A unique repeating number per fixture, never a plausible body resource.
    return bytes([number]) * n


def inventory(q, paths):
    windows = re.findall(
        r"([0-9a-f]+)-([0-9a-f]+) \(prio 0, romd\): z9\.main-image\b",
        q.hmp("info mtree -f"),
    )
    require(
        [(int(a, 16), int(b, 16) + 1) for a, b in windows] == [(BASE, END)],
        "Unexpected QEMU board",
    )
    cells = []
    for line in q.hmp("info roms").splitlines():
        m = re.fullmatch(
            r'addr=(?:0x)?([0-9a-f]+)\s+size=(?:0x)?([0-9a-f]+)\s+mem=ram\s+name="([^"]+)"',
            line.strip(),
        )
        require(m is not None, "Unexpected file registration")
        cells.append((m[3], int(m[1], 16), int(m[2], 16)))
    require(
        sorted(cells) == sorted(paths) and len({c[0] for c in cells}) == len(paths),
        "Missing, duplicate or changed file registration",
    )
    require(
        all(BASE <= a < a + n <= END for _, a, n in paths)
        and all(a + n <= b for (_, a, n), (_, b, _) in pairwise(paths)),
        "Out-of-bounds or overlapping files",
    )
    return canonical([(Path(p).name, a, n) for p, a, n in paths])


def observe(session, paths, before):
    q = session.qmp
    expected = "prelaunch" if before else "paused"
    require(
        q.query_status() == {"status": expected, "running": False}
        and q.command("query-block") == []
        and len(q.command("query-cpus-fast")) == 4,
        "Unexpected machine state",
    )
    registry = inventory(q, paths)
    ns = session.virtual_ns()
    metrics = q.qom_get_json("/machine", "zr-orientation-state")
    events = [metrics[k] for k in ("reads", "writes", "samples")]
    output = session.work_dir / (expected + ".ppm")
    q.screendump(output)
    panel = q.qom_get_json("/machine", "engine1548-scanout-state")
    require(
        [panel[k] for k in ("period_ns", "active", "ticks", "frames")]
        == [33_333_333, False, 0, 0]
        and output.read_bytes() == BLANK
        and ns == session.virtual_ns()
        and (ns == 0 if before else ns >= 66_800_000),
        "Unexpected display or time",
    )
    return registry, events, digest(output)


def experiment(module, folder, case, kernel, banks, binary):
    chosen = slots(case, banks)
    work = folder / case
    work.mkdir(mode=0o700)
    items = {}
    paths = [(str(kernel), ENTRY, SIZE)]
    files = {kernel: PROGRAMS[case == "program_last"]}
    for number, addr, size in chosen:
        f = work / f"number-{number:02X}.dat"
        data = marker(number, size, case)
        write(f, data)
        files[f] = sha(data)
        paths.append((str(f), addr, size))
        items[f"{number:02X}"] = {"file": f.name, "flash_addr": hex(addr)}
    if case == "all_and_0c":
        # This absent, out-of-profile entry must not be opened.
        items["0C"] = {"file": "not-present"}
    manifest = work / "selection.json"
    write(manifest, json.dumps({"items": items}).encode())
    sess = module.QemuSession(
        qemu_bin=binary,
        firmware=kernel,
        roms_dir=work,
        manifest_path=manifest,
        work_dir=work / "run",
        extra_machine_props=module.ZR_UI_EXTRA_FIXTURES,
        include_ids=set(UI),
    )
    require(all(digest(f) == h for f, h in files.items()), "Changed test fixture")
    try:
        sess.__enter__()
        proc, q = sess.proc, sess.qmp
        args = proc.args
        require(
            args[0:2] == [str(binary), "-M"]
            and sha(args[2].encode()) == MODEL
            and args[3:5] == ["-kernel", str(kernel)]
            and args.count("-device") == len(chosen)
            and args.count("-S") == 1
            and "-drive" not in args
            and "-netdev" not in args
            and not sess.armed_bps,
            "Unexpected session options",
        )
        before, pre, first = observe(sess, paths, True)
        require(pre == [0, 0, 0], "Counter advanced while paused")
        q.cont()
        require(q.query_status() == {"status": "running", "running": True}, "No resume")
        deadline = time.monotonic() + 8.0
        # The self-test ends in WFI. The virtual clock may then stop advancing.
        while sess.virtual_ns() < 66_800_000 and time.monotonic() < deadline:
            time.sleep(0.01)
        time.sleep(0.04)
        q.stop()
        after, post, final = observe(sess, paths, False)
        done = case not in {
            "program_last",
            "slot_first",
            "slot_last",
            "empty",
            "omit_09",
        }
        require(
            (before, first) == (after, final)
            and post == [int(done)] * 3
            and sess.proc is proc
            and proc.poll() is None
            and not sess.stderr_unknown_lines()
            and not sess.armed_bps
            and all(digest(f) == h for f, h in files.items()),
            "Incomplete or unstable synthetic run",
        )
    finally:
        sess.__exit__(None, None, None)
    require(proc.poll() is not None, "QEMU did not close")
    return {
        "case": case,
        "manifest_entries": len(items),
        "requested": sorted(sess.include_ids),
        "registered": [i for i, _, _ in chosen],
        "other_bytes": sum(n for _, _, n in chosen),
        "fixture_sha256": files[kernel],
        "slot09_sha256": files.get(work / "number-09.dat"),
        "registration_sha256": before,
        "same_process_unchanged": True,
        "virtual_time_advanced": True,
        "completion_signal": post,
        "screen_sha256": final,
        "frames": 0,
        "closed": True,
    }


def execute(packet, binary, pin, tmp):
    require(sys.byteorder == "little" and digest(binary) == pin, "Unexpected test host")
    source, head, banks = inputs(packet)
    with tempfile.TemporaryDirectory(dir=tmp, prefix="zrs-") as td:
        root = Path(td)
        script = root / "session.py"
        write(script, source)
        require(digest(script) == SESSION, "Session source changed")
        spec = importlib.util.spec_from_file_location("archived_session", script)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        kernels = []
        for change in (False, True):
            folder = root / ("last" if change else "first")
            folder.mkdir(mode=0o700)
            kernels.append(counters(folder, head, change))
        trials = [
            experiment(module, root, k, kernels[k == "program_last"], banks, binary)
            for k in CASES
        ]
        require(digest(binary) == pin, "Test host changed")
    return {
        "schema": "zr-counter-session/1",
        "system": sys.platform,
        "binary_sha256": pin,
        "host_session_sha256": SESSION,
        "counter_bytes": SIZE,
        "model_sha256": MODEL,
        "inventory_sha256": TABLE,
        "trials": trials,
        "camera_files": 0,
        "nikon_application_started": False,
        "native_menu_confirmed": False,
    }


if __name__ == "__main__":
    require(
        sys.platform == "linux" and Path.cwd() == Path("/src") and len(sys.argv) == 1,
        "Run via receipt_run.py only",
    )
    binary = Path("/src/.build/build/qemu-system-aarch64")
    print(
        json.dumps(
            execute(json.loads(sys.stdin.buffer.read(65536)), binary, LINUX, "/tmp")
        )
    )
