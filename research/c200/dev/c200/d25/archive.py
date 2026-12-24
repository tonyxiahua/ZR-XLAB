"""Check a legacy manifest missing only the MAIN-derived display default.

Never replace a supplied file, repair a body-specific item or trust a launcher.
The original and generated copies are only compared inside the private stage.
"""

from dev.c200.native import inputs
from dev.c200.native import source as s

from . import compat, stage
from . import profile as p

# The old note calls this content_sha256. Distinguish the unframed content
# and final bank in the report until a verified MAIN is actually available.
DEFAULT_DIGEST = "e1878cf1cb5e0ea95b6057c2e9208864c23efb72e05c46df620eeb226cc3f726"


def default(pr, prepare, specs, folder, main):
    first = pr.banks[0]
    (part,) = compat.groups(pr, specs)[first]
    s.need(
        first.number == 9
        and part.source == "main"
        and part.body_length == first.content
        and first.length == first.content + 4
        and prepare.END == b"ENDM"
        and inputs.path_under_user_control(folder)
        and s.size(folder / first.name) is None,
        "仅在旧档缺少 09 时允许单独核对默认设置。",
    )
    kernel = s.read(main, length=s.MAIN_SIZE)
    s.need(s.sha(kernel) == s.MAIN, "独立主程序复核失败。")
    offset = prepare.MAIN_DEFAULT9
    data = kernel[offset : offset + first.content] + prepare.END
    s.need(
        inputs.content_ok(data, part) and stage.layout(data, first) == "matched",
        "默认设置与历史内屏条件不同。",
    )
    hits = [
        scope
        for scope, candidate in (("content", data[:-4]), ("bank", data))
        if s.sha(candidate) == DEFAULT_DIGEST
    ]
    s.need(len(hits) == 1, "默认设置与历史摘要不一致。")
    return data, hits[0]


def inspect(pr, prepare, specs, folder, main, kind, *, update=stage.UPDATE):
    report, selected, files = stage.inspect(pr, folder, main, kind=kind, update=update)
    report.update(schema="zr-d25-archive/1", default09=True, can_stage=False)
    slots = report["banks"]
    first, *body = pr.banks
    if report["manifest"] not in ("complete", "incomplete"):
        return report, selected, {}
    if (
        slots[first.label] not in ("missing", "not_listed")
        or s.size(folder / first.name) is not None
    ):
        slots[first.label] = "already_supplied"
    elif report["main"] != "verified_main":
        slots[first.label] = "need_main"
    elif all(slots[b.label] == "matched" for b in body):
        data, scope = default(pr, prepare, specs, folder, selected)
        digest = s.sha(data)
        s.need(
            first not in files or files[first] == digest,
            "清单中 09 摘要与默认设置不同。",
        )
        files = {first: digest, **files}
        s.need(tuple(files) == pr.banks, "旧档机身项目不完整。")
        slots[first.label] = "from_main"
        report.update(default09_digest_scope=scope, can_stage=report["binary_verified"])
        return report, selected, files
    return report, selected, {}


def stage_copy(pr, prepare, specs, root, folder, selected, chosen):
    first, *body = pr.banks
    s.need(tuple(chosen) == pr.banks, "档案选择已改变。")
    data, _ = default(pr, prepare, specs, folder, selected)
    declared = stage.selection(
        s.read(folder / p.MANIFEST, limit=inputs.MAX_JSON), pr.banks
    )
    s.need(
        declared in (chosen, {b: chosen[b] for b in body})
        and s.sha(data) == chosen[first],
        "旧档清单或默认设置发生变化。",
    )
    temp = root / "archive"
    temp.mkdir(mode=0o700)
    inputs.private_file(temp / first.name, data)
    for b in body:
        data = s.read(folder / b.name, length=b.length)
        s.need(
            s.sha(data) == chosen[b] and stage.layout(data, b) == "matched",
            "旧档机身资料在准备时发生变化。",
        )
        inputs.private_file(temp / b.name, data)
    s.need(s.size(folder / first.name) is None, "旧档出现新的默认设置。")
    return stage.prepare(pr, root, temp, selected, chosen)
