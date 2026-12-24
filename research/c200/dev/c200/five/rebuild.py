"""Public-only QEMU rebuild on Apple Silicon. Run in a throwaway tree.

The only optional local artifact is the original, pinned QEMU source archive.
The normal path never reads a local repository, application or camera directory.
"""

import json
import os
import shutil
import subprocess
import sys
import tempfile
from contextlib import contextmanager
from pathlib import Path

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from dev.c200.d25 import build, qualify
from dev.c200.d25 import verify as d
from dev.c200.five import boundary, frontend, lab, verify, watch
from dev.c200.native import source as s
from dev.c200.origins import public


@contextmanager
def temporary_build(root):
    old, home, cwd = qualify.ORDER, os.environ.copy(), Path.cwd()
    try:
        os.chdir(root)
        os.environ.clear()
        os.environ.update(
            HOME=str(root),
            PATH="/opt/homebrew/bin:/usr/bin:/bin:/usr/sbin:/sbin",
            LC_ALL="C",
            LANG="C",
            GIT_TERMINAL_PROMPT="0",
            GIT_CONFIG_NOSYSTEM="1",
            GIT_CONFIG_GLOBAL="/dev/null",
        )
        qualify.ORDER = root / "qualified-order"
        with public.sources_only(root):
            yield
    finally:
        os.chdir(cwd)
        os.environ.clear()
        os.environ.update(home)
        qualify.ORDER = old


def progress(label):
    print(label, file=sys.stderr, flush=True)


def captured_compile():
    # Native subprocess output should not corrupt the anonymous stdout receipt.
    sys.stdout.flush()
    old = os.dup(1)
    try:
        os.dup2(2, 1)
        qualify.qualify(order=True)
    finally:
        sys.stdout.flush()
        os.dup2(old, 1)
        os.close(old)


def run(*, cached=False):
    s.need(
        sys.flags.isolated
        and sys.dont_write_bytecode
        and sys.platform == "darwin"
        and sys.version_info >= (3, 12),
        "需要 macOS 和隔离的 Python 3.12 或更高版本。",
    )
    with tempfile.TemporaryDirectory(prefix="zr-five-clean-", dir="/tmp") as tmp:
        root = Path(tmp).resolve()
        progress("只取得 zr-gui，重编无需 ZR-XLAB 或 Z8 历史仓库")
        public.fetch(root, public.GUI_BUILD)
        s.need(
            set(root.iterdir()) == {root / "zr-gui.git"},
            "临时目录应当只有一个公开 Git 仓库。",
        )
        if cached:
            archive = build.LAB / build.TAR
            s.need(s.digest(archive) == build.TAR_SHA, "原版 QEMU 源码包摘要不符。")
            shutil.copyfile(archive, root / build.TAR)
        with temporary_build(root):
            progress("仅在临时目录重编公开模拟器")
            captured_compile()
            board = qualify.read(qualify.ORDER, order=True)[1]["timed"]
            data = watch.header()
            progress("运行逐字节比较")
            tests = lab.run(header_data=data, progress=lambda n: progress(f"{n} / 152"))
            verify.experiment(tests, board=board)
            progress("运行边界实验和前端启停")
            limits = boundary.run(header_data=data)
            verify.timers(limits, board=board)
            ui = frontend.run(header_data=data)
            verify.front(ui, board=board)
            s.need(not s.ROOT.exists(), "重编不能使用已归档的工程。")
            # Use the local board's actual digest. A new executable can differ.
            return {
                "schema": "zr-five-rebuild/1",
                "from_cache": cached,
                "qemu_source": build.TAR_SHA,
                "gui_revision": s.COMMIT,
                "board_sha256": board,
                "order": d.read(qualify.ORDER, "observations.json"),
                "matrix": tests,
                "boundary": limits,
                "frontend": ui,
                "non_nikon_processes": 5
                + len(tests["records"])
                + len(limits["records"])
                + len(ui["cases"]),
                "camera_application_started": False,
                "native_menu_confirmed": False,
            }


if __name__ == "__main__":
    if sys.argv[1:] not in ([], ["--cached-archive"]):
        raise SystemExit("公开重编不接收相机文件、目录或其他选项。")
    try:
        result = run(cached=len(sys.argv) == 2)
    except (
        s.Stop,
        OSError,
        ValueError,
        RuntimeError,
        KeyError,
        subprocess.SubprocessError,
    ) as exc:
        raise SystemExit(
            str(exc) if isinstance(exc, s.Stop) else "重编未完成。" + type(exc).__name__
        ) from None
    print(json.dumps(result, ensure_ascii=False, sort_keys=True, indent=2))
