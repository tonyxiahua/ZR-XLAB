"""Public repository and CI metadata only. No logs, artifacts, or messages."""

import json
import sys
from datetime import UTC, datetime
from pathlib import Path

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from dev.c200.before import timeline
from dev.c200.d25.verify import exact
from dev.c200.main_source import author as a
from dev.c200.main_source import author_accounts as accounts
from dev.c200.main_source import upstream_history as history
from dev.c200.native import source as s

PR_RUN = 46116752882
TIP_RUN = 39888464225


def page(name):
    return timeline.api(f"{accounts.ORIGIN}/{name}")


def listing(route):
    data = page(route + "?per_page=100")
    s.need(type(data) is list and len(data) < 100, "需要重新核对元数据分页。")
    return data


def run_record(item):
    return {
        k: item[k]
        for k in (
            "id",
            "event",
            "head_sha",
            "created_at",
            "conclusion",
            "run_attempt",
            "path",
        )
    }


def jobs(run):
    data = page(f"actions/runs/{run}/jobs?per_page=100")
    exact(data["total_count"], len(data["jobs"]))
    return {
        "count": data["total_count"],
        "steps": [
            [k["name"], k["conclusion"]] for job in data["jobs"] for k in job["steps"]
        ],
        "artifacts": page(f"actions/runs/{run}/artifacts?per_page=1")["total_count"],
    }


def online():
    pr = page("pulls/2")
    exact([pr["base"]["sha"], pr["head"]["sha"]], [a.PARENT, history.PR])
    runs = page("actions/runs?per_page=100")
    exact(runs["total_count"], len(runs["workflow_runs"]))
    rows = sorted((run_record(r) for r in runs["workflow_runs"]), key=lambda x: x["id"])
    notes = listing("issues/1/comments")
    owner = timeline.PARENT.partition("/")[0].casefold()
    return {
        "schema": "zr-upstream-ci/1",
        "checked_utc": datetime.now(UTC).date().isoformat(),
        "pull_2": {
            k: pr[k]
            for k in ("created_at", "state", "merged_at", "commits", "changed_files")
        }
        | {"base": pr["base"]["sha"], "head": pr["head"]["sha"]},
        "issue_1": [
            {
                "created_at": item["created_at"],
                "id": item["id"],
                "same_public_account_as_parent": item["user"]["login"].casefold()
                == owner,
                "same_public_account_as_pr": item["user"]["id"] == pr["user"]["id"],
            }
            for item in notes
        ],
        "branches": {b["name"]: b["commit"]["sha"] for b in listing("branches")},
        "tags": len(listing("tags")),
        "releases": len(listing("releases")),
        "artifacts": page("actions/artifacts?per_page=1")["total_count"],
        "forks": [
            {
                "is_gui": f["full_name"] == accounts.GUI,
                "is_pr_source": f["full_name"] == pr["head"]["repo"]["full_name"],
                "created_at": f["created_at"],
                "pushed_at": f["pushed_at"],
            }
            for f in listing("forks")
        ],
        "runs": rows,
        "pull_request": jobs(PR_RUN),
        "main_tip": jobs(TIP_RUN),
    }


if __name__ == "__main__":
    print(json.dumps(online(), ensure_ascii=False, indent=2, sort_keys=True))
