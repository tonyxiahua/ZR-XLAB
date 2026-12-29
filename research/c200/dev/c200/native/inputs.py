"""Inspect an authorized local C2.00 set, without trusting paths from launch.json.

The original files stay read-only. The public updater is recognized only by
whole-file identity. It is not a kernel, a source of factory data, or an input
to a firmware conversion routine.
"""

import json
import os
import stat
from pathlib import Path

from . import source as s

DEFAULT = s.GUI / "firmware"
REGISTERED = ("main-c200.bin", "main.bin", "eg2210_0200i0.b")
MAX_JSON = 96 * 1024


def classify(path):
    if path is None:
        return "missing"
    try:
        size = s.size(path)
        if size is None:
            return "missing"
        if size == s.UPDATE_SIZE and s.digest(path, length=size) == s.UPDATE:
            return "official_update"
        if size == s.LEGACY_MAIN_SIZE and s.digest(path, length=size) == s.LEGACY_MAIN:
            return "legacy_c111_main"
        if size != s.MAIN_SIZE:
            return "other_size"
        return (
            "verified_main"
            if s.digest(path, length=size) == s.MAIN
            else "other_fingerprint"
        )
    except (s.Stop, OSError):
        return "unreadable"


def content_ok(data, spec):
    if (
        len(data) != spec.length
        or s.sha(data[spec.body_length :]) != spec.suffix_digest
    ):
        return False
    if spec.source == "factory":
        payload = data[: spec.body_length]
        after = payload[len(spec.marker) :]
        return (
            payload.startswith(spec.marker)
            and bool(after)
            and after.count(after[0]) != len(after)
        )
    return True


def check_slot(path, spec):
    try:
        length = s.size(path)
        if length is None:
            return "missing"
        if length != spec.length:
            return "wrong_size"
        return (
            "present" if content_ok(s.read(path, length=length), spec) else "bad_layout"
        )
    except (OSError, s.Stop):
        return "unreadable"


def public_template(spec):
    """Only accept complete public constants from the pinned upstream declarations."""
    s.need(
        spec.source == "generated"
        and spec.body_length == 0
        and spec.template is not None
        and len(spec.template) == spec.length > 0
        and content_ok(spec.template, spec),
        "公开固定资源无法复核。",
    )
    return spec.template


def resource_plan(specs, slots):
    """Only missing, deterministic outputs can be regenerated. Never repair bad files."""
    missing = {"main": 0, "generated": 0}
    blocked = set()
    for spec in specs:
        status = slots[spec.name]
        if status == "present":
            continue
        if status == "missing" and spec.source in missing:
            if spec.source == "generated":
                public_template(spec)
            missing[spec.source] += 1
        else:
            blocked.add(spec.source)
    return missing, sorted(role + "_resources" for role in blocked)


def unique(pairs):
    data = {}
    for name, value in pairs:
        s.need(name not in data, "配置字段重复。")
        data[name] = value
    return data


def safe_path(value):
    s.need(
        isinstance(value, str)
        and 0 < len(value) <= 4096
        and not any(c in value for c in ("\0", "\r", "\n", ",")),
        "配置中的路径格式不支持。",
    )
    p = Path(value)
    s.need(
        p.is_absolute() and ".." not in p.parts and str(p) == value,
        "配置需要规范的绝对路径。",
    )
    return p


def canonical(prepare, specs, root, main):
    # The builder uses these public descriptors and file names. No bytes
    # from launch.json are executed, including its program or extra options.
    safe_path(str(root))
    safe_path(str(main))
    descriptors = [(spec.name, spec.address, None) for spec in specs]
    return prepare.command(root, main, descriptors)


def decode(raw, prepare, specs):
    """Round-trip the entire stock command. Do not follow any embedded path."""
    s.need(len(raw) <= MAX_JSON, "配置过大。")
    obj = json.loads(raw.decode("utf-8"), object_pairs_hook=unique)
    s.need(type(obj) is dict and set(obj) == {"command"}, "无效的启动结构。")
    argv = obj["command"]
    if (
        type(argv) is not list
        or not 4 < len(argv) < 100
        or not all(type(x) is str for x in argv)
    ):
        raise s.Stop("启动参数类型不匹配。")
    s.need(
        argv.count("-kernel") == 1
        and argv.count("-M") == 1
        and argv[-1] not in ("-kernel", "-M"),
        "主程序或机型参数重复或缺失。",
    )
    kernel = safe_path(argv[argv.index("-kernel") + 1])
    name, sep, bars = argv[argv.index("-M") + 1].rpartition(",statistics-raw=")
    s.need(sep and name.startswith("nikon-zr-lab,"), "缺少标准画面输入。")
    base = safe_path(bars).parent
    s.need(
        argv == canonical(prepare, specs, base, kernel),
        "参数或配套资源与标准启动配置不一致。",
    )
    return base, kernel


def inspect_record(path, prepare, specs):
    try:
        if s.size(path) is None:
            return "missing", None
        raw = s.read(path, limit=MAX_JSON)
        if s.sha(raw) == s.FILES["tests/launch-fixture.json"]:
            return "test_only", None
        base, kernel = decode(raw, prepare, specs)
        return ("standard" if base == path.parent else "relocated"), kernel
    except (OSError, ValueError, IndexError, RecursionError, s.Stop):
        return "invalid", None


def main_candidate(folder, explicit, kernel):
    # Paths in an untrusted record never cause an arbitrary file read.
    if explicit is not None:
        return explicit
    if kernel is not None:
        candidate = folder / kernel.name
        if kernel.name not in ("", ".", "..") and candidate.exists():
            return candidate
    found = [folder / name for name in REGISTERED if (folder / name).exists()]
    if len(found) == 1:
        return found[0]
    return None


def path_under_user_control(folder):
    try:
        s.need(folder.is_absolute() and ".." not in folder.parts, "请选择本机目录。")
        if not folder.exists() and not folder.is_symlink():
            return True
        st = folder.lstat()
        return (
            stat.S_ISDIR(st.st_mode)
            and st.st_uid == os.getuid()
            and not st.st_mode & 0o022
        )
    except (OSError, s.Stop):
        return False


def inspect(prepare, specs, *, folder, main=None, memory=None, update=None):
    """Return an anonymous public summary and the explicitly selected local file."""
    good_dir = path_under_user_control(folder)
    report = {
        "schema": "zr-native-preflight/2",
        "source_ref": s.COMMIT,
        "qemu_verified": s.binary_ok(),
        "folder_trusted": good_dir,
        "update": classify(update) if update else "not_checked",
        "guest_started": False,
        "native_menu_confirmed": False,
        "camera_features_verified": [],
    }
    record, kernel = (
        inspect_record(folder / "launch.json", prepare, specs)
        if good_dir
        else ("untrusted", None)
    )
    candidate = main_candidate(folder, main, kernel) if good_dir else main
    verified = classify(candidate)
    report["main"] = verified
    if kernel is not None and record == "standard" and candidate != kernel:
        record = "main_path_changed" if candidate else "main_path_not_selected"
    report["record"] = record
    slots = {
        r.name: check_slot(folder / r.name, r) if good_dir else "untrusted"
        for r in specs
    }
    report["resources"] = {
        kind: {
            "expected": sum(r.source == kind for r in specs),
            "present": sum(
                r.source == kind and slots[r.name] == "present" for r in specs
            ),
        }
        for kind in ("main", "factory", "generated")
    }
    report["resource_states"] = slots
    report["rebuild_if_staged"] = None
    report["factory_provenance_verified"] = False
    report["bars"] = "not_found"
    if good_dir:
        try:
            bp = folder / "bars.raw"
            if s.size(bp) is not None:
                report["bars"] = (
                    "matching"
                    if s.digest(bp, length=s.BARS_SIZE) == s.BARS
                    else "different"
                )
        except (s.Stop, OSError):
            report["bars"] = "different"
    try:
        original = s.size(memory) if memory is not None else None
        report["factory_image"] = (
            "not_selected"
            if memory is None
            else (
                "missing"
                if original is None
                else ("size_match_only" if original == s.MEMORY_SIZE else "wrong_size")
            )
        )
    except (s.Stop, OSError):
        report["factory_image"] = "unreadable"
    blockers = []
    if not report["qemu_verified"]:
        blockers.append("qemu")
    if verified != "verified_main":
        blockers.append("main")
    if memory is not None:
        report["route"] = "authorized_pair"
        if report["factory_image"] != "size_match_only":
            blockers.append("factory_image")
    else:
        report["route"] = "prepared_folder"
        if not good_dir:
            blockers.append("directory")
        if record in ("invalid", "test_only"):
            blockers.append("record")
        planned, bad = resource_plan(specs, slots)
        report["rebuild_if_staged"] = planned
        blockers.extend(bad)
    report["blockers"] = blockers
    # A successful inspection only allows an attempt to stage, never a boot claim.
    report["can_stage"] = not blockers
    return report, candidate


def prepared_resources(prepare, specs, folder, kernel):
    """Check all camera files first. Generate only absent deterministic outputs."""
    s.need(len(kernel) == s.MAIN_SIZE and s.sha(kernel) == s.MAIN, "MAIN 指纹不符。")
    files = {}
    for spec in specs:
        path = folder / spec.name
        if spec.source != "factory" and s.size(path) is None:
            continue
        data = s.read(path, length=spec.length)
        s.need(content_ok(data, spec), "机身资源或配套数据不完整。")
        files[spec.name] = data
    for spec in specs:
        if spec.name in files:
            continue
        if spec.source == "generated":
            files[spec.name] = public_template(spec)
        elif spec.source == "main":
            start = prepare.MAIN_DEFAULT9
            files[spec.name] = kernel[start : start + spec.body_length] + prepare.END
        else:
            raise s.Stop("不能重建机身资源。")
    return files


def files_for_stage(prepare, specs, folder, main, memory):
    """Use a verified MAIN and an authorized set. Never synthesize camera-specific data."""
    kernel = s.read(main, length=s.MAIN_SIZE)
    s.need(s.sha(kernel) == s.MAIN, "MAIN 指纹不符。")
    if memory is not None:
        try:
            with s.regular(memory, length=s.MEMORY_SIZE) as src:
                data = prepare.resources(kernel, src)
        except ValueError:
            raise s.Stop("上游拒绝读取所选的机身输入。") from None
        s.need(
            [(n, a, len(blob)) for n, a, blob in data]
            == [(r.name, r.address, r.length) for r in specs],
            "上游输出的资源清单不符。",
        )
        files = {name: blob for name, _, blob in data}
    else:
        files = prepared_resources(prepare, specs, folder, kernel)
    for r in specs:
        s.need(content_ok(files[r.name], r), "机身资源或配套数据不完整。")
        if r.source == "main":
            s.need(
                files[r.name]
                == kernel[prepare.MAIN_DEFAULT9 : prepare.MAIN_DEFAULT9 + r.body_length]
                + prepare.END,
                "配套资源与所选主程序不符。",
            )
    # All non-camera test material is produced by the unmodified upstream tool.
    bars = prepare.color_bars()
    s.need(len(bars) == s.BARS_SIZE and s.sha(bars) == s.BARS, "色条输入不符。")
    return {**files, "bars.raw": bars, "main.bin": kernel}


def private_file(path, data):
    with path.open("xb") as stream:
        stream.write(data)
    path.chmod(0o400)
    s.need(s.digest(path, length=len(data)) == s.sha(data), "本地副本复核失败。")


def stage(prepare, specs, dest, folder, main, memory, update):
    """No in-place edits. The caller owns a fresh private temporary directory."""
    report, candidate = inspect(
        prepare, specs, folder=folder, main=main, memory=memory, update=update
    )
    s.need(report["can_stage"], "缺少匹配的运行输入。")
    files = files_for_stage(prepare, specs, folder, candidate, memory)
    dest.mkdir(mode=0o700, exist_ok=False)
    for name, data in files.items():
        private_file(dest / name, data)
    argv = canonical(prepare, specs, dest, dest / "main.bin")
    record = dest / "launch.json"
    private_file(record, json.dumps({"command": argv}).encode())
    s.need(
        decode(s.read(record, limit=MAX_JSON), prepare, specs)
        == (dest, dest / "main.bin"),
        "重建配置复核失败。",
    )
    return record
