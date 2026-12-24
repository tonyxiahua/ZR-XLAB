"""Run the system OCR engine locally over a private two-way pipe."""

import contextlib
import json
import os
import select
import subprocess
import time
from pathlib import Path

from . import guide
from . import source as s

SWIFT = "a7817dae7714c9f52b3926aa7bcab9dc27b1c8c6359bfe96d6a98e5caf64b053"
SIZE = 1280 * 800 * 3


class WorkerClosed(s.Stop):
    """The local Vision helper closed its output before finishing a frame."""


class Reader:
    def __init__(self, proc):
        self.proc = proc

    def __call__(self, rgb, *, timeout=6):
        s.need(len(rgb) == SIZE, "LCD 帧不完整。")
        end = time.monotonic() + timeout
        tx, rx = self.proc.stdin, self.proc.stdout
        rest = memoryview(rgb)
        response = bytearray()
        while True:
            ready, writable, _ = select.select(
                [rx], [tx] if rest else [], [], max(0, end - time.monotonic())
            )
            s.need(ready or writable, "本机识字超时。")
            if writable:
                n = os.write(tx.fileno(), rest[:8192])
                rest = rest[n:]
            if ready:
                more = os.read(rx.fileno(), 65536)
                if not more:
                    try:
                        status = self.proc.wait(timeout=0.5)
                    except subprocess.TimeoutExpired:
                        status = None
                    s.need(status != 4, "本机识字模型未通过数字预检。")
                    raise WorkerClosed("本机识字进程提前关闭，未取得完整帧。")
                s.need(
                    not rest and len(response) + len(more) <= 65536,
                    "本机识字结果不完整。",
                )
                response.extend(more)
                if response.endswith(b"\n"):
                    return json.loads(response)


@contextlib.contextmanager
def worker(root: Path, *, language="auto"):
    """Warm up before launching QEMU. Kill and reap on a partial read or interrupt."""
    s.need(language == "auto" or language in guide.TITLES, "未登记的 OCR 语种。")
    folder = root / "vision"
    folder.mkdir(mode=0o700)
    source = folder / "ReadLCD.swift"
    code = s.read(s.HERE / source.name, limit=8192)
    s.need(s.sha(code) == SWIFT, "本机识字工具版本不符。")
    source.write_bytes(code)
    env = dict(s.CLEAN, HOME=str(folder), TMPDIR=str(folder))
    subprocess.run(
        [
            "/usr/bin/swiftc",
            "-O",
            "-warnings-as-errors",
            "-target",
            "arm64-apple-macosx14.0",
            source.name,
            "-o",
            "read-lcd",
        ],
        check=True,
        stdin=subprocess.DEVNULL,
        cwd=folder,
        env=env,
        capture_output=True,
        timeout=90,
    )
    with subprocess.Popen(
        [folder / "read-lcd"] + ([] if language == "auto" else [language]),
        cwd=folder,
        env=env,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        bufsize=0,
        stderr=subprocess.DEVNULL,
    ) as child:
        try:
            for pipe in (child.stdin, child.stdout):
                os.set_blocking(pipe.fileno(), False)
            read = Reader(child)
            # The first request triggers a private numeric recognition control
            # inside Swift, then reads a blank frame. No QEMU process exists yet.
            s.need(not read(bytes(SIZE), timeout=120), "空白对照异常。")
            yield read
        finally:
            child.stdin.close()
            try:
                child.wait(timeout=3)
            except subprocess.TimeoutExpired:
                child.kill()
                child.wait()
