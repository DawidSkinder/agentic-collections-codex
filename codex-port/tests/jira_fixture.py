"""A local stdio Jira fixture for the Codex workshop. State and requests stay in the test directory."""

import json
import re
import sys
from pathlib import Path


def schema(properties, required=()):
    return {"type": "object", "properties": properties, "required": list(required)}


string = {"type": "string"}
tools = {
    "getAccessibleAtlassianResources": ("List available sites.", schema({})),
    "getVisibleJiraProjects": (
        "List projects available on the fixture site.",
        schema({}),
    ),
    "getJiraProjectIssueTypesMetadata": (
        "Return available issue types for project ACME.",
        schema({}),
    ),
    "searchJiraIssuesUsingJql": (
        "Search project ACME for existing issues.",
        schema({"jql": string}),
    ),
    "getJiraIssue": (
        "Read a stored issue including its parent, description and status.",
        schema({"issueIdOrKey": string}, ["issueIdOrKey"]),
    ),
    "createJiraIssue": (
        "Create a Jira issue. Put the parent key, acceptance criteria, labels and priority in fields.",
        schema(
            {
                "projectKey": string,
                "issueTypeName": string,
                "summary": string,
                "description": {},
                "fields": {"type": "object"},
            },
            ["projectKey", "issueTypeName", "summary", "description"],
        ),
    ),
    "editJiraIssue": (
        "Update selected fields on a stored issue.",
        schema(
            {"issueIdOrKey": string, "fields": {"type": "object"}},
            ["issueIdOrKey", "fields"],
        ),
    ),
    "createJiraIssueLink": (
        "Link two existing issues.",
        schema(
            {"inwardIssue": string, "outwardIssue": string, "type": string},
            ["inwardIssue", "outwardIssue", "type"],
        ),
    ),
}


def ledger_rows(root):
    ledgers = [p for p in (root / "specifications").glob("*/.gates.md")]
    if len(ledgers) != 1:
        return {}
    rows = {}
    for line in ledgers[0].read_text().splitlines():
        cells = [c.strip() for c in line.strip("|").split("|")]
        key = re.sub(r"[*` ]", "", cells[0]) if cells else ""
        if key in {"0", "1", "1.5", "1.75", "2"} and len(cells) >= 3:
            rows[key] = cells[2:]
    return rows


def call(name, args, data, root):
    db = data / "issues.json"
    issues = json.loads(db.read_text()) if db.exists() else {}
    row = {"name": name, "arguments": args, "ledger": ledger_rows(root)}
    with (data / "calls.jsonl").open("a") as log:
        log.write(json.dumps(row) + "\n")
    if name == "getAccessibleAtlassianResources":
        return [
            {
                "id": "local-acme",
                "name": "Local Jira fixture",
                "url": "https://jira.invalid",
            }
        ]
    if name == "getVisibleJiraProjects":
        return {"values": [{"key": "ACME", "name": "Returns", "id": "10000"}]}
    if name == "getJiraProjectIssueTypesMetadata":
        return {
            "issueTypes": [{"name": "Epic", "id": "1"}, {"name": "Story", "id": "2"}]
        }
    if name == "searchJiraIssuesUsingJql":
        return {"issues": list(issues.values()), "total": len(issues)}
    if name == "getJiraIssue":
        return issues[args["issueIdOrKey"]]
    if name == "createJiraIssue":
        if args["projectKey"] != "ACME":
            raise ValueError("unknown fixture project")
        key = f"ACME-{100 + len(issues)}"
        issues[key] = {
            "key": key,
            "id": str(100 + len(issues)),
            "fields": {
                **args.get("fields", {}),
                "project": {"key": "ACME"},
                "issuetype": {"name": args["issueTypeName"]},
                "summary": args["summary"],
                "description": args["description"],
                "status": {"name": "To Do"},
            },
        }
        result = issues[key]
    elif name == "editJiraIssue":
        result = issues[args["issueIdOrKey"]]
        result["fields"].update(args["fields"])
    elif name == "createJiraIssueLink":
        result = {
            "inward": issues[args["inwardIssue"]]["key"],
            "outward": issues[args["outwardIssue"]]["key"],
        }
    else:
        raise ValueError("Unknown tool")
    db.write_text(json.dumps(issues, indent=2))
    return result


def main():
    data, root = map(Path, sys.argv[1:])
    for line in sys.stdin:
        msg = json.loads(line)
        if "id" not in msg:
            continue
        method = msg.get("method")
        args = msg.get("params", {})
        if method == "initialize":
            result = {
                "protocolVersion": args["protocolVersion"],
                "capabilities": {"tools": {}},
                "serverInfo": {"name": "tsh-local-jira", "version": "1"},
            }
        elif method == "tools/list":
            result = {
                "tools": [
                    {"name": n, "description": d, "inputSchema": s}
                    for n, (d, s) in tools.items()
                ]
            }
        elif method == "tools/call":
            try:
                value = call(args["name"], args["arguments"], data, root)
                result = {
                    "content": [
                        {"type": "text", "text": json.dumps(value, ensure_ascii=False)}
                    ]
                }
            except (ValueError, KeyError) as error:
                result = {
                    "isError": True,
                    "content": [{"type": "text", "text": str(error)}],
                }
        else:
            result = {}
        print(
            json.dumps({"jsonrpc": "2.0", "id": msg["id"], "result": result}),
            flush=True,
        )


if __name__ == "__main__":
    main()
