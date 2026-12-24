"""Import explicit, already prepared zr-gui inputs for a separate compatibility test.

Account for every byte by address. A join can establish the envelope but cannot
prove that an earlier capture, particularly the longer section in 56, agrees.
"""

import json
import os

from dev.c200.native import inputs
from dev.c200.native import source as s

from . import profile as p
from . import stage

NAMES = {
    0x09: ("resource-09.bin",),
    0x13: ("resource-13.bin",),
    0x43: ("resource-43.bin",),
    0x50: ("resource-50.bin",),
    0x56: ("resource-56.bin",),
    0x5A: ("resource-5a.bin",),
    0x62: ("resource-62.bin",),
    0x64: ("device-parameters.bin", "resource-64.bin"),
}

# The 45 public board options are a projection of zr-gui's 176 entries.
# Preserve the order, taking the first copy of two repeated options.
GUI_OPTIONS = (
    *range(12),
    *range(14, 22),
    25,
    26,
    41,
    42,
    167,
    169,
    175,
    67,
    *range(33, 38),
    40,
    39,
    38,
    158,
    159,
    *range(27, 33),
    60,
)
GUI_LIST = "f76cb64792bd8698d6541103ce59f46b38e9dfec81cc4197a51758d2a8e6beb7"
BANK_LIST = "8f99f28ff0ec061f6643e12a2188034a8fa34df5a0fb1c47095bfc7ee9931bde"


def project_machine(options):
    s.need(
        len(options) == 176
        and all(type(entry) is str and "," not in entry for entry in options)
        and len(set(options)) == 174
        and s.sha(",".join(options).encode()) == GUI_LIST,
        "zr-gui 的板级参数列表不同。",
    )
    selected = [options[i] for i in GUI_OPTIONS]
    machine = "nikon-zr-lab," + ",".join(selected)
    s.need(
        len(selected) == len(set(selected)) == 45
        and s.sha(machine.encode()) == p.MACHINE_SHA,
        "选出的板级参数和原先核对的菜单设置不同。",
    )
    return machine


def gui_banks(specs):
    """Reconstruct the eight envelopes from GUI declarations, never body data."""
    by_name = {v.name: v for v in specs}
    s.need(
        len(specs) == len(by_name) == 10
        and set(by_name)
        == {v for names in NAMES.values() for v in names} | {"resource-0c.bin"},
        "zr-gui 的资源项不同。",
    )
    banks = []
    for n in p.UI:
        parts = tuple(by_name[name] for name in NAMES[n])
        first = parts[0]
        size = sum(a.length for a in parts)
        content = first.body_length
        if n in (0x50, 0x62):
            data = inputs.public_template(first)
            s.need(data.count(b"ENDM") == 2, "公开模板边界不同。")
            content = data.index(b"ENDM") + 4
        elif n == 0x56:
            # The earlier descriptor counted GUI zero padding in this length.
            # Never use the legacy count as a size for today's factory data.
            s.need(size - content == 503_812, "快门项的公开填充长度不同。")
            content = size - 4
        banks.append(p.Bank(n, first.address, size, content))
    rows = [[b.number, b.address, b.length, b.content] for b in banks]
    s.need(
        s.sha(json.dumps(rows, separators=(",", ":")).encode()) == BANK_LIST,
        "菜单使用的八个范围与登记摘要不同。",
    )
    return tuple(banks)


def gui_profile(prepare, specs):
    """No access to the historical ZR archive. All identities must still match."""
    pr = p.Profile(project_machine(prepare.MACHINE), gui_banks(specs))
    groups(pr, specs)
    s.need(
        s.sha(pr.options("bridge", True).encode()) == p.BRIDGE_SHA
        and s.sha(pr.options("timed", True).encode()) == p.TIMED_SHA,
        "本机控制器设置与登记摘要不符。",
    )
    return pr


def groups(pr, specs):
    source = {r.name: r for r in specs}
    s.need(
        tuple(b.number for b in pr.banks) == p.UI
        and len(specs) == len(source) == 10
        and set(source)
        == {v for names in NAMES.values() for v in names} | {"resource-0c.bin"},
        "配套输入列表与公开版本不同。",
    )
    result = {}
    for b in pr.banks:
        pieces = tuple(source[name] for name in NAMES[b.number])
        cursor = b.address
        for r in pieces:
            s.need(r.address == cursor and r.length > 0, "输入片段有间隙或重叠。")
            cursor += r.length
        s.need(cursor == b.address + b.length, "输入片段未完整覆盖旧资源区。")
        result[b] = pieces
    s.need(
        [b.number for b, rs in result.items() if any(r.source == "factory" for r in rs)]
        == [0x13, 0x43, 0x56, 0x5A, 0x64]
        and result[pr.banks[0]][0].source == "main"
        and all(
            r.source == "generated"
            for b, rs in result.items()
            for r in rs
            if b.number in (0x50, 0x62) or r.name == "resource-64.bin"
        ),
        "所需机身文件类别改变。",
    )
    return result


def combine(bank, parts, files):
    data = b"".join(files[part.name] for part in parts)
    for r in parts:
        s.need(inputs.content_ok(files[r.name], r), "已准备文件或公开固定项失配。")
    s.need(
        stage.layout(data, bank) == "matched", "合并后的资源范围、尾部或内屏选项不符。"
    )
    return data


def ready(prepare, groups, folder, main):
    # The five camera-specific files must be supplied, including the entire
    # modern resource-56 (its documented suffix included). Never pad any gap.
    kernel = s.read(main, length=s.MAIN_SIZE)
    selected = tuple(part for parts in groups.values() for part in parts)
    files = inputs.prepared_resources(prepare, selected, folder, kernel)
    first = selected[0]
    s.need(
        files[first.name]
        == kernel[prepare.MAIN_DEFAULT9 : prepare.MAIN_DEFAULT9 + first.body_length]
        + prepare.END,
        "默认资源与该 MAIN 不匹配。",
    )
    return {bank: combine(bank, parts, files) for bank, parts in groups.items()}


def relocated_main(prepare, specs, folder):
    """A standard zr-gui record may name MAIN outside its old output folder.

    Only use a verified, regular file immediately inside the selected folder.
    Never follow the embedded parent path, use its command or open its card.
    """
    if not inputs.path_under_user_control(folder):
        return None
    state, kernel = inputs.inspect_record(folder / "launch.json", prepare, specs)
    if state not in ("standard", "relocated") or kernel is None or not kernel.name:
        return None
    candidate = folder / kernel.name
    if inputs.classify(candidate) == "verified_main":
        return candidate
    return None


def inspect(pr, prepare, specs, folder, main, kind, *, update=stage.UPDATE):
    rows = groups(pr, specs)
    s.need(
        kind in ("timed", "bridge") and inputs.path_under_user_control(folder),
        "已准备文件目录或板型不符。",
    )
    selected = stage.selected_main(folder, main)
    status = inputs.classify(selected)
    from_record = None
    if main is None and status != "verified_main":
        from_record = relocated_main(prepare, specs, folder)
        if from_record is not None:
            selected, status = from_record, "verified_main"
    slots = {}
    for bank, parts in rows.items():
        values = []
        for r in parts:
            value = inputs.check_slot(folder / r.name, r)
            if value == "missing" and r.source == "generated":
                inputs.public_template(r)
                value = "public"
            if value == "missing" and r.source == "main":
                value = "from_main" if status == "verified_main" else "need_main"
            values.append(value)
        slots[bank.label] = next(
            (v for v in values if v not in ("present", "from_main", "public")),
            values[0],
        )
    try:
        built = os.access(pr.binary(kind), os.X_OK)
    except (s.Stop, OSError):
        built = False
    ok = (
        built
        and status == "verified_main"
        and all(v in ("present", "from_main", "public") for v in slots.values())
    )
    chosen = {}
    if ok:
        chosen = {
            b: s.sha(data) for b, data in ready(prepare, rows, folder, selected).items()
        }
    return (
        {
            "schema": "zr-d25-prepared/1",
            "board": kind,
            "main": status,
            "download": inputs.classify(update),
            "manifest": "prepared",
            "banks": slots,
            "binary_verified": built,
            "can_stage": ok,
            "process_created": False,
            "native_menu_confirmed": False,
            "historical_bank_identity_proven": False,
            **({"main_from_record_basename": True} if from_record else {}),
        },
        selected,
        chosen,
    )


def stage_copy(pr, prepare, specs, root, folder, selected, chosen):
    s.need(
        inputs.path_under_user_control(folder) and tuple(chosen) == pr.banks,
        "无法使用不完整的配套目录。",
    )
    candidate = root / "candidate"
    candidate.mkdir(mode=0o700)
    for bank, data in ready(prepare, groups(pr, specs), folder, selected).items():
        s.need(s.sha(data) == chosen[bank], "已准备输入发生变化。")
        inputs.private_file(candidate / bank.name, data)
    return stage.prepare(pr, root, candidate, selected, chosen)
