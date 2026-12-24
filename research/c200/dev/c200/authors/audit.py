"""Reproduce the host and published-record checks without a camera guest."""

import json
import subprocess
import sys
from pathlib import Path

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from dev.c200.authors import controls, host_test, models
from dev.c200.authors import history as h
from dev.c200.native import source as s


def boot_record(log, guide):
    cases = log["cases"]
    screens = ("menu-ready.png", "menu-down.png", "menu-up.png")
    return {
        "source": h.LOG,
        "date": log["date"],
        "board": log["board_commit"],
        "tools": log["tools_commit"],
        "cases": [r["case"] for r in cases],
        "main_identities": len({r["main_sha256"] for r in cases}),
        "package_identities": len({r["package_sha256"] for r in cases}),
        "matching_guide_cases": [
            r["case"] for r in cases if r["main_sha256"].encode() in guide
        ],
        "runner_identities": len({r["evidence"]["runner.py"] for r in cases}),
        "menu_stage_identities": [
            len({r["menu_screens"][k] for r in cases}) for k in screens
        ],
        "distinct_menu_images_per_case": [
            len({r["menu_screens"][k] for k in screens}) for r in cases
        ],
        "first_ready_virtual_seconds": [
            r["first_ready_virtual_seconds"] for r in cases
        ],
        "same_model_inputs_reported": log["model_inputs_identical"],
        "all_menu_responses_reported": log["visual_menu_response_confirmed"] is True
        and all(r["status"] == "NATIVE_MENU_REACHED_AND_RESPONSIVE" for r in cases),
        "hardware_safety_established_in_log": log["hardware_safety_established"],
        "installation_tested_in_log": log["firmware_installation_tested"],
        "raw_screens_seen_in_this_run": False,
        "z8_guest_replayed": False,
    }


def release_record(doc):
    cases = doc["cases"]
    menus = [case["about_nfp_emulator"] for case in cases]
    return {
        "source": h.RELEASE,
        "version": doc["release"],
        "cases": len(cases),
        "startup_emulator": sum(r["startup"] == "emulator" for r in cases),
        "startup_camera": sum(r["startup"] == "camera" for r in cases),
        "about_nfp": {
            "english_only": sum(m["languages"] == ["en"] for m in menus),
            "en_zh_hans_zh_hant": sum(
                m["languages"] == ["en", "zh-Hans", "zh-Hant"] for m in menus
            ),
            "reported_passes": sum(m["result"] == "PASS" for m in menus),
            "steps_per_run": sorted({m["steps_per_run"] for m in menus}),
            "screens_per_run": sorted({m["screen_checks_per_run"] for m in menus}),
        },
    }


def run():
    s.need(sys.flags.isolated and sys.dont_write_bytecode, "需要隔离启动。")
    log = h.report(h.LOG, h.LOG_SHA)["boot_investigation_20261019"]
    guide = h.public(h.Z8, h.Z8_OLD, "docs/firmware.md", h.GUIDE_SHA)
    h.public(h.Z8, h.Z8_HEAD, "docs/firmware.md", h.GUIDE_SHA)
    s.need(
        log["board_commit"] == h.BOARD and log["tools_commit"] == h.Z8_OLD,
        "启动记录关联版本错误。",
    )
    return {
        "schema": "zr-public-boot/1",
        "zr_history": h.zr_history(),
        "stock_zr_path_test": controls.paths(),
        "z8_published_20261019": boot_record(log, guide),
        "z8_published_release": release_record(h.report(h.RELEASE, h.RELEASE_SHA)),
        "history_search": {
            h.NFP: h.history(h.NFP, (h.RELEASE,), log),
            h.Z8: h.history(h.Z8, h.Z8_HEADS, log),
        },
        "public_synthetic_models": models.check(),
        "historical_host_tests": host_test.check(),
        "camera_guest_executed": False,
        "native_menu_confirmed": False,
        "camera_features_verified": [],
    }


if __name__ == "__main__":
    try:
        data = run()
    except (s.Stop, OSError, ValueError, KeyError, subprocess.SubprocessError) as err:
        raise SystemExit(
            "作者记录复查未完成。请检查公开版本缓存和本机工具链。" + type(err).__name__
        ) from None
    print(json.dumps(data, ensure_ascii=False, sort_keys=True, indent=2))
