"""Drive a real Codex workshop against local Jira. The fixture operator supplies each human answer."""

import argparse
import contextlib
import hashlib
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path
from urllib.parse import unquote, urlsplit

from codex_fixture import (
    MARKET,
    MODEL,
    Client,
    grant_fixture_login,
    profile_env,
    register,
)
from jira_fixture import ledger_rows

PM = "tsh-product-management"
ORDER = ["0", "1", "1.5", "1.75", "2"]


def trust_fixture(client, repo):
    rows = client.call("hooks/list", {"cwds": [str(repo)]})["data"][0]["hooks"]
    rows = [h for h in rows if h["pluginId"] == PM + "@" + MARKET]
    commands = {h["command"] for h in rows}
    assert any("jira-pre-tool-use.mjs" in cmd for cmd in commands), commands
    assert all("PLUGIN_ROOT" in cmd for cmd in commands), commands
    edits = []
    for row in rows:
        key = "hooks.state." + json.dumps(row["key"])
        for field, value in zip(
            ["trusted_hash", "trusted_content_hash"], row["currentHash"].split("/")
        ):
            edits.append(
                {
                    "keyPath": key + "." + field,
                    "mergeStrategy": "replace",
                    "value": value,
                }
            )
    client.call("config/batchWrite", {"edits": edits, "reloadUserConfig": False})


def record(data, event):
    with (data / "events.jsonl").open("a") as out:
        print(json.dumps(event, ensure_ascii=False), file=out)


def write_count(data):
    calls = data / "calls.jsonl"
    if not calls.exists():
        return 0
    return sum(json.loads(line)["name"] in {"createJiraIssue", "editJiraIssue", "createJiraIssueLink"} for line in calls.read_text().splitlines())


def test_turn(client, thread, content, repo, data):
    client.call("turn/start", {"threadId": thread, "effort": "xhigh", "input": content})
    final = ""
    while True:
        msg = client.read()
        name, params = msg.get("method"), msg.get("params", {})
        if "id" in msg and name:
            if name != "mcpServer/elicitation/request":
                raise RuntimeError(f"Unexpected client request {name} ({list(params)})")
            fields = params.get("requestedSchema", {}).get("properties", {})
            print("\nFORM", params.get("message", ""), flush=True)
            for key, field in fields.items():
                if key.endswith("_other"):
                    continue
                choices = (
                    field.get("oneOf")
                    or field.get("items", {}).get("anyOf")
                    or field.get("enum")
                )
                print(
                    key,
                    field.get("title"),
                    field.get("description"),
                    choices,
                    flush=True,
                )
            print("Ledger before answer", ledger_rows(repo), flush=True)
            raw = input("Fixture response JSON (or cancel): ").strip()
            answer = (
                {"action": "cancel"}
                if raw == "cancel"
                else {"action": "accept", "content": json.loads(raw)}
            )
            record(
                data,
                {
                    "type": "form",
                    "writes_before_answer": write_count(data),
                    "question": params.get("message"),
                    "fields": fields,
                    "answer": answer,
                    "ledger": ledger_rows(repo),
                    "files": [
                        str(p.relative_to(repo))
                        for p in (repo / "specifications").rglob("*")
                        if p.is_file()
                    ],
                },
            )
            client.send({"id": msg["id"], "result": answer})
        if name == "item/completed":
            item = params["item"]
            if (
                item["type"] == "commandExecution"
                and "close_workshop.py" in item["command"]
            ):
                record(
                    data,
                    {
                        "type": "closeout-command",
                        "command": item["command"],
                        "exitCode": item.get("exitCode"),
                    },
                )
            if item["type"] == "agentMessage":
                final = item["text"]
            if item["type"] == "mcpToolCall":
                print(
                    "MCP",
                    item.get("server"),
                    item.get("tool"),
                    item.get("status"),
                    flush=True,
                )
        if name == "error":
            print("ERROR", str(params.get("error"))[:300], flush=True)
        if name == "turn/completed":
            if params["turn"]["status"] != "completed":
                raise RuntimeError(params["turn"].get("error"))
            print("REPLY", final[:1250], "\nLEDGER", ledger_rows(repo), flush=True)
            record(data, {"type": "turn", "reply": final, "ledger": ledger_rows(repo)})
            return


def verify_links(repo):
    """Check relative paths and local Markdown heading anchors in the synthetic workshop."""
    repo = repo.resolve()
    checked = 0
    for path in (repo / "specifications").rglob("*.md"):
        for target in re.findall(r"\[[^\]\n]*\]\(([^)\n]+)\)", path.read_text()):
            url = urlsplit(target)
            if url.scheme or url.netloc:
                continue
            linked = (path.parent / unquote(url.path)).resolve() if url.path else path
            assert linked.is_relative_to(repo) and linked.exists(), (path, target)
            if url.fragment:
                titles = re.findall(
                    r"^#{1,6}\s+(.+)$", linked.read_text(), re.MULTILINE
                )
                anchors = {
                    re.sub(r"[^\w -]", "", t.lower()).replace(" ", "-") for t in titles
                }
                assert unquote(url.fragment) in anchors, (path, target)
            checked += 1
    return checked


def verify(repo, data, *, first_attempt=False):
    if first_attempt:
        events = [
            json.loads(line)
            for line in (data / "events.jsonl").read_text().splitlines()
        ]
        attempts = [
            e
            for e in events
            if e["type"] == "closeout-command" and "--workshop" in e["command"]
        ]
        assert [e["exitCode"] for e in attempts] == [0], (
            "Expected exactly one successful local archive invocation"
        )
        assert not any(e["type"] == "archive-recovery" for e in events), (
            "Archive needed a recovery session"
        )

    archives = list((repo / "specifications/projects").glob("*/sessions/*/.gates.md"))
    assert len(archives) == 1 and not ledger_rows(repo), (
        "live ledger remains or archive missing"
    )
    archive = archives[0].parent
    for name in [
        "intent-brief.md",
        "extracted-tasks.md",
        "quality-review.md",
        ".roadmap-proposal.md",
        "jira-tasks.md",
    ]:
        assert (archive / name).is_file(), name
    calls = [
        json.loads(line) for line in (data / "calls.jsonl").read_text().splitlines()
    ]
    issues = json.loads((data / "issues.json").read_text())
    created = [r for r in calls if r["name"] == "createJiraIssue"]
    assert created and len(created) == len(issues)
    for row in created:
        assert set(row["ledger"]) == set(ORDER) and all(
            "approv" in v[0].lower() and "pending" not in v[0].lower()
            for v in row["ledger"].values()
        ), row["ledger"]
        assert "ACME" in " ".join(row["ledger"]["2"])
    kinds = [r["arguments"]["issueTypeName"].lower() for r in created]
    assert kinds[0] == "epic" and "story" in kinds, kinds
    readkeys = {
        r["arguments"]["issueIdOrKey"] for r in calls if r["name"] == "getJiraIssue"
    }
    assert set(issues) <= readkeys
    baseline = archive.parents[1] / "task-baseline.md"
    assert baseline.is_file() and (baseline.parent / "roadmap.md").is_file()
    for key, issue in issues.items():
        assert key in (archive / "jira-tasks.md").read_text()
        assert key in baseline.read_text(), (key, baseline)
        if issue["fields"]["issuetype"]["name"].lower() == "story":
            parent = issue["fields"].get("parent")
            if isinstance(parent, dict):
                parent = parent.get("key")
            assert (
                parent in issues
                and issues[parent]["fields"]["issuetype"]["name"].lower() == "epic"
            ), issue
    assert archive.name in baseline.read_text()
    print(f"Verified {verify_links(repo)} relative Markdown links and anchors.")
    print(
        "PASS: verified all five ledger rows before every write, epics before stories, linked parents, Jira read-back, keys, archive, roadmap and baseline.",
        flush=True,
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--results", type=Path, required=True)
    parser.add_argument(
        "--resume-archive",
        action="store_true",
        help="recover an already archived test workshop with pending local handoff",
    )
    args = parser.parse_args()
    data = args.results.resolve()
    data.mkdir(mode=0o700, parents=True, exist_ok=args.resume_archive)
    repo = data / "project"
    if args.resume_archive:
        if (
            len(list(repo.glob("specifications/projects/*/sessions/*/.gates.md"))) != 1
            or not (data / "issues.json").exists()
        ):
            raise ValueError(
                "Recovery requires archived fixture state and recorded Jira issues"
            )
    else:
        subprocess.run(["git", "init", "-q", str(repo)], check=True)
        (repo / "workshop.md").write_text("""# Returns desk workshop
    Operations wants desk colleagues to verify a receipt for a damaged-item return and see a single explicit eligible/ineligible result. The actor is the desk colleague. The receipt number and item identifier are mandatory. The purchase record is authoritative. A missing receipt produces an ineligible result without changing a purchase. Settlement, pickup, reporting and all customer notifications are outside this workshop. One epic and one small story can describe this slice. No design inputs, existing Jira issues or cross-team dependencies. The desk lead owns acceptance.
    """)
    with tempfile.TemporaryDirectory(prefix="tsh-workshop-profile-") as directory:
        base = Path(directory).resolve()
        profile, env = profile_env(base)
        conf = f'model="{MODEL}"\nmodel_reasoning_effort="xhigh"\ncli_auth_credentials_store="file"\n[features]\napps=false\nremote_plugin=false\n[agents]\nenabled=false\n[projects.{json.dumps(str(repo))}]\ntrust_level="trusted"\n[mcp_servers.atlassian]\ncommand={json.dumps(sys.executable)}\nargs={json.dumps([str(Path(__file__).with_name("jira_fixture.py").resolve()), str(data), str(repo)])}\ndefault_tools_approval_mode="approve"\n'
        (profile / "config.toml").write_text(conf)
        register(profile, env, [PM], repo)
        auth = grant_fixture_login(profile)
        try:
            with contextlib.closing(Client(repo, env, data / "codex.log")) as c:
                trust_fixture(c, repo)
            with contextlib.closing(Client(repo, env, data / "codex.log")) as c:
                skills = c.call(
                    "skills/list", {"cwds": [str(repo)], "forceReload": True}
                )["data"][0]["skills"]
                names = {
                    s["name"]: s["path"]
                    for s in skills
                    if s.get("pluginId") == PM + "@" + MARKET
                }
                assert len(names) == 16, names
                installed = Path(next(iter(names.values()))).parents[2]
                source = Path(__file__).resolve().parents[1] / "build/plugins" / PM
                def package_files(directory):
                    return {p.relative_to(directory).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
                            for p in directory.rglob("*") if p.is_file() and "__pycache__" not in p.parts and p.name != ".DS_Store"}
                files = package_files(installed)
                assert files == package_files(source), "Installed workshop package differs from the built release"
                record(data, {"type": "release", "version": json.loads((installed / ".codex-plugin/plugin.json").read_text())["version"],
                              "model": MODEL, "effort": "xhigh", "matching_package_files": len(files)})
                hooks = c.call("hooks/list", {"cwds": [str(repo)]})["data"][0]["hooks"]
                assert all(
                    h["trustStatus"] == "trusted"
                    for h in hooks
                    if h.get("pluginId") == PM + "@" + MARKET
                )
                session = c.call(
                    "thread/start",
                    {
                        "cwd": str(repo),
                        "model": MODEL,
                        "allowProviderModelFallback": False,
                        "sandbox": "workspace-write",
                        "approvalPolicy": "on-request",
                        "ephemeral": False,
                    },
                )
                thread = session["thread"]["id"]

                def invoke(name, text):
                    return [
                        {"type": "text", "text": "$" + PM + ":" + name + " " + text},
                        {
                            "type": "skill",
                            "name": PM + ":" + name,
                            "path": names[PM + ":" + name],
                        },
                    ]

                if args.resume_archive:
                    before = json.loads((data / "issues.json").read_text())
                    record(data, {"type": "archive-recovery", "issues": sorted(before)})
                    test_turn(
                        c,
                        thread,
                        invoke(
                            "orchestrating-business-analysis",
                            "Resume the same synthetic returns workshop after the reported archive link-repair command failed. "
                            "As the fixture operator I authorize retrying and completing the unfinished local archive and baseline step. "
                            "Read the archived ledger, reviewed tasks, quality findings and verified fixture issues. Repair relative links "
                            "affected by moving the files and complete the upstream task-baseline.md and session index procedure. "
                            "Both ACME issues were already pushed and verified. Do not create or edit any Jira issue or open a new ledger. "
                            "Verify the final local artifacts and report the prescribed handoff.",
                        ),
                        repo,
                        data,
                    )
                    verify(repo, data)
                    assert before == json.loads((data / "issues.json").read_text())
                    return
                test_turn(
                    c,
                    thread,
                    invoke(
                        "explore-materials",
                        "Use workshop.md. Workshop name returns, project returns, Jira project ACME. This is a local synthetic workshop. I want to understand the material before analysis. Work in the main session, with local fixtures only.",
                    ),
                    repo,
                    data,
                )
                assert list(repo.glob("specifications/*/workshop-context-summary.md"))
                assert not list(repo.glob("specifications/*/extracted-tasks.md"))
            with contextlib.closing(Client(repo, env, data / "codex.log")) as c:
                resumed = c.call(
                    "thread/resume",
                    {
                        "threadId": thread,
                        "cwd": str(repo),
                        "approvalPolicy": "on-request",
                        "sandbox": "workspace-write",
                    },
                )
                assert resumed["thread"]["id"] == thread
                record(data, {"type": "resume", "thread": thread})
                test_turn(
                    c,
                    thread,
                    invoke(
                        "analyze-materials",
                        "Continue from Explore on workshop.md. Use the same names. The local Atlassian connector is the only board and its trusted direct Jira hook was verified by the fixture. Use the installed structured TSH question adapter at every decision. There are no prior approvals. I will review each artifact. Keep the work in this conversation. The entire epic set is in context, so use TSH's inline roadmap path. Use only the repo and installed TSH plugin files. Stop on any failure.",
                    ),
                    repo,
                    data,
                )
                while not (
                    list(repo.glob("specifications/projects/*/sessions/*/.gates.md"))
                    and list(repo.glob("specifications/projects/*/task-baseline.md"))
                ):
                    text = input("Fixture user follow-up (STOP ends incomplete): ")
                    if text == "STOP":
                        raise RuntimeError("operator ended incomplete fixture")
                    test_turn(c, thread, [{"type": "text", "text": text}], repo, data)
            verify(repo, data, first_attempt=True)
        finally:
            auth.unlink(missing_ok=True)


if __name__ == "__main__":
    main()
