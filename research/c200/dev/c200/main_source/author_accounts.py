"""Read-only GitHub attribution for two specific repository histories.

Only public repository metadata, timestamps and equality checks leave this
module. Never export commenter identities, profile data or message text.
"""

from datetime import UTC, datetime

from dev.c200.before.timeline import api
from dev.c200.d25 import comparison
from dev.c200.d25.verify import exact
from dev.c200.main_source import author as a
from dev.c200.native import source as s

GUI = "kaconAh/zr-gui"
ORIGIN = "WonderLantern/zr-qemu"
XLAB = "tonyxiahua/ZR-XLAB"


def same(user):
    login = (user or {}).get("login")
    return login.casefold() == GUI.partition("/")[0].casefold() if login else None


def credit(item):
    info = item["commit"]
    return {
        "revision": item["sha"],
        "tree": info["tree"]["sha"],
        "parents": [x["sha"] for x in item["parents"]],
        "authored_utc": info["author"]["date"],
        "committed_utc": info["committer"]["date"],
        "github_author_is_gui_account": same(item["author"]),
        "github_committer_is_gui_account": same(item["committer"]),
    }


def threads(row):
    return {
        "created_at": row["created_at"],
        "updated_at": row["updated_at"],
        "author_is_gui_account": same(row["user"]),
    }


def events(items):
    return [
        {"id": item["id"], "created_at": item["created_at"]}
        for item in items
        if item["type"] == "ForkEvent"
        and same(item["actor"])
        and item["repo"]["name"] == ORIGIN
        and item["payload"]["forkee"]["full_name"] == GUI
    ]


def online():
    def page(repo, route):
        sep = "&" if "?" in route else "?"
        rows = api(f"{repo}/{route}{sep}per_page=100")
        s.need(type(rows) is list and len(rows) < 100, "公开列表需要重新核对分页。")
        return rows

    repo = api(GUI)
    exact(
        [repo["full_name"], repo["fork"], repo["parent"]["full_name"]],
        [GUI, True, ORIGIN],
    )
    branches = page(GUI, "branches")
    commits = page(GUI, "commits?sha=" + s.COMMIT)
    exact([item["sha"] for item in commits[:3]], [s.COMMIT, a.FIRST, a.PARENT])
    notes = page(XLAB, "commits?sha=" + a.XLAB)
    exact([item["sha"] for item in notes], comparison.REVISIONS)
    listings = {
        key: len(page(GUI, key))
        for key in ("releases", "tags", "issues?state=all", "forks")
    }
    for key in ("actions/artifacts", "actions/runs"):
        listings[key] = api(f"{GUI}/{key}?per_page=1")["total_count"]
    conversations = page(ORIGIN, "issues?state=all")
    comments = page(ORIGIN, "issues/1/comments")
    return {
        "schema": "zr-gui-accounts/1",
        "checked_utc": datetime.now(UTC).date().isoformat(),
        "public_fork": {
            key: repo[key]
            for key in (
                "created_at",
                "pushed_at",
                "default_branch",
                "has_pages",
                "has_discussions",
                "fork",
            )
        }
        | {"parent": ORIGIN},
        "current_head_matches": any(
            b["name"] == repo["default_branch"] and b["commit"]["sha"] == s.COMMIT
            for b in branches
        ),
        "fork_events": {name: events(page(name, "events")) for name in (ORIGIN, GUI)},
        "gui_public_counts": listings
        | {"branches": len(branches), "pinned_commits": len(commits)},
        "commits": [credit(x) for x in reversed(commits[:3])],
        "matching_gui_commit_authors": [x["sha"] for x in commits if same(x["author"])],
        "xlab_snapshots": [credit(x) for x in reversed(notes)],
        "upstream_conversations": [
            threads(x)
            | {
                "number": x["number"],
                "comment_count": x["comments"],
                "type": "pr" if "pull_request" in x else "issue",
            }
            for x in conversations
        ],
        "upstream_issue_1_comments": [
            threads(x) | {"comment_id": x["id"]} for x in comments
        ],
        "attribution_of_november_notes_to_gui_account_established": False,
        "native_menu_confirmed": False,
    }
