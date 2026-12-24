"""Compare an existing ZR updater to Nikon's stated version range, read only.

No device detection, card access, installation, package decoding or signing.
The local SHA-256 is a project reference. Nikon's pages supply the update
range and file name, not a digital signature or the camera's current version.
"""

import argparse
import json
import re
import sys
import tempfile
from pathlib import Path

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from dev import audit_zr_c200 as handbook
from dev import zr_guide_sources as sources
from dev.c200.five.main_folder import DATALESS
from dev.c200.native import source as s

NAME = "ZR__0200.bin"
START, END, TARGET = "1.01", "1.11", "2.00"
RANGES = {
    "en": "Supported camera firmware versions",
    "ja": "対象バージョン",
    "zh-cn": "支持的照相机固件版本",
    "zh-tw": "支援的相機韌體版本",
    "ko": "지원되는 카메라 펌웨어 버전 정보",
}


def published(region, raw):
    rows = [
        (handbook.text(th), handbook.text(td))
        for th, td in re.findall(
            r"<th\b[^>]*>([^<>]{1,140})</th>\s*<td\b[^>]*>([^<>]{1,200})</td>",
            raw.decode("utf-8"),
        )
    ]
    indices = [i for i, pair in enumerate(rows) if pair[0] == RANGES[region]]
    s.need(
        indices and len(indices) == rows.count(rows[indices[0]]), "版本栏缺失或冲突。"
    )
    for i in indices:
        s.need(2 <= i < len(rows) - 1, "尼康更新表不完整。")
        title, model, version, filename = [value for _, value in rows[i - 2 : i + 2]]
        numbers = re.findall(r"[0-9]+(?:\.[0-9]+)*", title)
        s.need(
            re.match(r"^ZR[ “「]", title)
            and "C" in title
            and numbers == [TARGET]
            and model == "ZR"
            and filename == NAME
            and "C" in version
            and re.findall(r"[0-9]+(?:\.[0-9]+)*", version) == [START, END]
            and re.search(r"1\.01\s*[-–~]\s*1\.11", version),
            "机型、文件或来源版本范围已变，停止判断。",
        )
    return [START, END]


def version_result(installed):
    s.need(
        bool(re.fullmatch(r"[0-9]\.[0-9]{2}", installed)),
        "须输入 C 版本号，例如 2.00。",
    )
    if installed == TARGET:
        return "target_already_installed"
    if START <= installed <= END:
        return "within_published_range_only"
    return "outside_published_range"


def review(directory, installed, package=None, *, online=False):
    outcome = version_result(installed)
    pages = {}
    for region in sources.REGIONS:
        key = f"downloadcenter/{region}.html"
        if online:
            sources.fetch(key, directory)
        page = s.read(directory / key, limit=1_500_000)
        s.need(sources.valid(page, key), "下载中心页面格式异常。")
        pages[region] = published(region, page)
    s.need(set(pages) == set(RANGES), "缺少发布页。")
    result = {
        "schema": "zr-c200-update-review/1",
        "model": "ZR",
        "reported_installed_c": installed,
        "target_c": TARGET,
        "published_ranges": pages,
        "version_result": outcome,
        "official_filename": NAME,
        "file_checked": False,
        "camera_version_read": False,
        "camera_connected": False,
        "signature_verified": False,
        "custom_package_verified": False,
        "flash_confirmed": False,
    }
    if package is not None:
        info = package.lstat()
        s.need(not getattr(info, "st_flags", 0) & DATALESS, "未读取云端占位文件。")
        digest = s.digest(package, length=s.UPDATE_SIZE)
        s.need(digest == s.UPDATE, "未匹配项目登记的原厂更新件。")
        result.update(
            file_checked=True,
            file_name_matches=package.name == NAME,
            local_reference_match=True,
            bytes=s.UPDATE_SIZE,
            sha256=digest,
        )
    return result


if __name__ == "__main__":
    p = argparse.ArgumentParser(
        description="只读核对原厂发布范围，不判断签名或执行安装。"
    )
    p.add_argument(
        "--installed", required=True, help="机身显示的 C 版本号，例如 2.00。"
    )
    p.add_argument("--file", type=Path, help="可选，仅比对已有原厂更新文件的完整指纹。")
    p.add_argument(
        "--online", action="store_true", help="只取尼康五个地区的发布网页，不下载固件。"
    )
    args = p.parse_args()
    try:
        with tempfile.TemporaryDirectory() as tmp:
            answer = review(
                Path(tmp) if args.online else sources.CACHE,
                args.installed,
                args.file,
                online=args.online,
            )
    except (OSError, ValueError, RuntimeError):
        p.exit(1, "未核实原厂发布信息或输入文件。未执行任何安装。\n")
    print(json.dumps(answer, sort_keys=True, indent=2))
