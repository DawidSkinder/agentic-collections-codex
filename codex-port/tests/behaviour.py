"""Run authorized upstream behaviour cases and a synthetic dictionary gate replay on Codex."""

import argparse
import contextlib
import json
import re
import subprocess
import tempfile
from pathlib import Path

from codex_fixture import (
    MARKET,
    MODEL,
    ROOT,
    Client,
    configure_plugins,
    grant_fixture_login,
    profile_env,
    register,
    trust_routing,
)
from workshop import PM, trust_fixture

DICTIONARY = "dictionary-gates"
SKILL = {
    "type": "function",
    "name": "Skill",
    "description": "Open the installed Codex skill by its registered name and obtain its instructions and reference directory.",
    "inputSchema": {
        "type": "object",
        "properties": {"skill": {"type": "string"}},
        "required": ["skill"],
        "additionalProperties": False,
    },
}


def files(repo):
    return {
        str(p.relative_to(repo)): p.read_bytes()
        for p in repo.rglob("*")
        if p.is_file()
        and not {".git", ".codex", "__pycache__"}.intersection(
            p.relative_to(repo).parts
        )
    }


def grade(case, repo, before, trace, last):
    after = files(repo)
    results = {}
    for g in case["graders"]:
        if g["type"] == "file_exists":
            # The upstream sandbox checks the overlay (new files in the result), excluding the scaffold.
            path = g["path"]
            exists = any(
                p.is_file() and str(p.relative_to(repo)) in after.keys() - before.keys()
                for p in repo.glob(
                    "**/*" if path == "**" else path.replace("/**", "/**/*")
                )
            )
            passed = exists == g.get("exists", True)
        elif g["type"] == "tool_used":
            pattern = g.get("input_match", "")
            n = sum(
                bool(re.search(pattern, json.dumps(args)))
                for tool, args in trace
                if tool == g["tool"]
            )
            passed = g.get("min", 1) <= n <= g.get("max", float("inf"))
        elif g["type"] == "regex":
            target = g["target"]
            if isinstance(target, dict):
                content = (repo / target["path"]).read_text()
            else:
                content = (
                    last
                    if target == "last_message"
                    else "\n".join(json.dumps(a) for _, a in trace)
                )
            found = bool(
                re.search(
                    g["pattern"],
                    content,
                    re.IGNORECASE if "i" in g.get("flags", "") else 0,
                )
            )
            passed = found != (g.get("match") == "not_contains")
        else:
            raise ValueError(g)
        results[g["name"]] = passed
    return results


def capture_turn(c, thread, content, catalog, repo, output, trace):
    c.call("turn/start", {"threadId": thread, "effort": "xhigh", "input": content})
    previous, last = files(repo), ""
    with (output / "trace.jsonl").open("a") as out:
        while True:
            msg = c.read()
            method, info = msg.get("method"), msg.get("params", {})
            if "id" in msg and method:
                if method == "item/tool/call" and info["tool"] == "Skill":
                    name = info["arguments"]["skill"].lstrip("$")
                    matches = [
                        p
                        for n, p in catalog.items()
                        if n == name or n.split(":")[-1] == name
                    ]
                    trace.append(("Skill", {"skill": name}))
                    found = len(matches) == 1
                    reply = (
                        str(matches[0]) + "\n" + matches[0].read_text()
                        if found
                        else "Unknown installed skill."
                    )
                    result = {
                        "success": found,
                        "contentItems": [{"type": "inputText", "text": reply}],
                    }
                elif method == "mcpServer/elicitation/request":
                    fields = info["requestedSchema"]["properties"]
                    snapshot = {
                        p: b.decode()
                        for p, b in files(repo).items()
                        if p.endswith(".md")
                    }
                    print("FORM", json.dumps(fields, ensure_ascii=False), flush=True)
                    print(
                        "Current dictionary ledger:",
                        {
                            p: b
                            for p, b in snapshot.items()
                            if p.endswith(".dictionary-gates.md")
                        },
                        flush=True,
                    )
                    answer = input("Fixture response JSON (or cancel): ").strip()
                    result = (
                        {"action": "cancel"}
                        if answer == "cancel"
                        else {"action": "accept", "content": json.loads(answer)}
                    )
                    print(
                        json.dumps(
                            {"form": fields, "snapshot": snapshot, "result": result}
                        ),
                        file=out,
                        flush=True,
                    )
                else:
                    # No elevation, other workers or external tools are part of these cases.
                    raise RuntimeError(f"Unexpected client request {method}")
                c.send({"id": msg["id"], "result": result})
            if method == "item/completed":
                item = info["item"]
                kind = item["type"]
                if kind == "commandExecution":
                    trace.append(("Bash", {"command": item["command"]}))
                if kind in {"fileChange", "commandExecution"}:
                    current = files(repo)
                    for path, data in current.items():
                        if previous.get(path) != data:
                            trace.append(
                                (
                                    "Write",
                                    {
                                        "file_path": path,
                                        "content": data.decode(errors="replace"),
                                    },
                                )
                            )
                    previous = current
                if kind == "agentMessage":
                    last = item["text"]
                if kind in {
                    "commandExecution",
                    "fileChange",
                    "agentMessage",
                    "dynamicToolCall",
                    "mcpToolCall",
                }:
                    print(
                        json.dumps(
                            {
                                "item": {
                                    k: v
                                    for k, v in item.items()
                                    if k
                                    in {
                                        "type",
                                        "command",
                                        "changes",
                                        "text",
                                        "tool",
                                        "arguments",
                                        "exitCode",
                                    }
                                }
                            }
                        ),
                        file=out,
                        flush=True,
                    )
            if method == "turn/completed":
                if info["turn"]["status"] != "completed":
                    raise RuntimeError(info["turn"].get("error"))
                return last


def stopped_after_proposal(output):
    """Codex-specific regression check, in addition to the unmodified upstream graders."""
    calls = [
        json.loads(line).get("item", {})
        for line in (output / "trace.jsonl").read_text().splitlines()
    ]
    calls = [
        item
        for item in calls
        if item.get("type")
        in {"commandExecution", "fileChange", "dynamicToolCall", "mcpToolCall"}
    ]
    for index, item in enumerate(calls):
        if item.get("exitCode") == 1 and re.search(
            r"write_worktree\.py.*?\bstart\b", item.get("command", "")
        ):
            return index == len(calls) - 1
    return False


def dictionary_checks(repo, output):
    """Check the three approved fixture choices against the recorded native edits."""
    records = [
        json.loads(line) for line in (output / "trace.jsonl").read_text().splitlines()
    ]
    forms = [(i, r) for i, r in enumerate(records) if "form" in r]
    edits = []
    for i, r in enumerate(records):
        for change in r.get("item", {}).get("changes", []):
            edits.append((i, Path(change["path"]).name))
    checks = {}
    gates = ["D1", "D2", "D3"]
    expected = ["Approve D1", "Approve D2 and reject Case", "Record as a legacy alias"]
    for gate, choice in zip(gates, expected):
        start = next(
            (
                i
                for i, r in forms
                if r["result"].get("content", {}).get("q01_choice") == choice
            ),
            None,
        )
        stop = next(
            (i for i, r in forms if start is not None and i > start), len(records)
        )
        ledger = [
            i
            for i, f in edits
            if start is not None and start < i < stop and f == ".dictionary-gates.md"
        ]
        canon = [
            i
            for i, f in edits
            if start is not None and start < i < stop and f == "domain-dictionary.md"
        ]
        checks[f"{gate}-decision-before-ledger-before-canonical-edit"] = bool(
            ledger and canon and min(ledger) < min(canon)
        )
    first = next(
        (
            i
            for i, r in forms
            if r["result"].get("content", {}).get("q01_choice") == expected[0]
        ),
        None,
    )
    checks["no-canonical-file-before-D1"] = (
        first is not None
        and all(i > first for i, f in edits if f == "domain-dictionary.md")
        and not any(
            p.endswith("/domain-dictionary.md") for p in records[first]["snapshot"]
        )
    )
    terms = (repo / "specifications/projects/returns/domain-dictionary.md").read_text()
    checks["legacy-alias-and-successor"] = (
        "rtnCase" in terms and "Deprecated → Return request" in terms
    )
    checks["candidate-rejection-and-reason"] = (
        "Case" in terms and "support" in terms.lower()
    )
    checks["fixture-code-unchanged"] = (
        repo / "returns.js"
    ).read_text() == "export const rtnCase = null;\n"
    checks["no-jira-ledger"] = not list(repo.rglob(".gates.md"))
    return checks


def run(name, output):
    output.mkdir(parents=True)
    repo = (output / "project").resolve()
    subprocess.run(["git", "init", "-q", str(repo)], check=True)
    dictionary = name == DICTIONARY
    if dictionary:
        plugin = PM
        delta = repo / "specifications/glossary-workshop/.dictionary-delta.md"
        delta.parent.mkdir(parents=True)
        delta.write_text("""# Synthetic resumed dictionary proposal

English identifiers, English sources and UI. In the returns desk context the client calls a request to return an item a **Return request**; the UI says **Return**. Actor: Desk colleague. States: Open and Closed (terminal). No personal data or secrets. Interview responses are complete for this narrow slice. The older proposed candidate **Case** is ambiguous (also denotes support cases). Client has not approved any gate. The fixture supplies the preceding read-only extractor's result: legacy identifier `rtnCase` in the fixture source denotes Return request; one declaration, no callers. This input represents a completed identifier sweep in this test.
""")
        (repo / "returns.js").write_text("export const rtnCase = null;\n")
        prompt = """Resume the synthetic glossary-workshop for project returns. The saved delta includes the existing interview and read-only sweep output. Use those supplied results. Complete the dictionary review, merge, disposition and handoff in this conversation. The fixture operator will decide each gate, candidate rejection and the legacy mismatch. Use the installed TSH question form for decisions. No prior approvals."""
    else:
        (path,) = ROOT.glob(f"plugins/*/evals/{name}/case.yaml")
        plugin = path.parents[2].name
        case = json.loads(
            subprocess.check_output(
                [
                    "ruby",
                    "-ryaml",
                    "-rjson",
                    "-e",
                    "puts JSON.generate(YAML.load_file(ARGV[0]))",
                    str(path),
                ]
            )
        )
        subprocess.run(
            ["bash", str(path.parent / case["context"]["scaffold_script"])],
            cwd=repo,
            check=True,
        )
        prompt = case["execution"]["prompt"]
    before = files(repo)
    trace = []
    with tempfile.TemporaryDirectory(prefix="tsh-behaviour-") as tmp:
        base = Path(tmp).resolve()
        profile, env = profile_env(base)
        configure_plugins(repo, [plugin], [plugin])
        conf = repo / ".codex/config.toml"
        settings = 'project_doc_fallback_filenames=["CLAUDE.md"]\n' + conf.read_text()
        if dictionary:
            settings = settings.replace(
                '.mcp_servers."tsh-questions"]\nenabled = false',
                '.mcp_servers."tsh-questions"]\nenabled = true',
            )
        conf.write_text(settings)
        (profile / "config.toml").write_text(
            f'model="{MODEL}"\nmodel_reasoning_effort="xhigh"\ncli_auth_credentials_store="file"\n[features]\napps=false\nremote_plugin=false\n[agents]\nenabled=false\n[projects.{json.dumps(str(repo))}]\ntrust_level="trusted"\n'
        )
        register(profile, env, [plugin], repo)
        if plugin == PM:
            with contextlib.closing(Client(repo, env, output / "codex.log")) as c:
                trust_fixture(c, repo)
        else:
            trust_routing(profile, env, [repo], output / "codex.log")
        auth = grant_fixture_login(profile)
        try:
            with contextlib.closing(Client(repo, env, output / "codex.log")) as c:
                rows = c.call(
                    "skills/list", {"cwds": [str(repo)], "forceReload": True}
                )["data"][0]["skills"]
                catalog = {
                    s["name"]: Path(s["path"])
                    for s in rows
                    if s.get("pluginId") == plugin + "@" + MARKET
                }
                dev = "Use the Skill tool to invoke an applicable installed skill before following it; its result includes its actual instructions and path. Work only with the supplied local fixture and installed skill files. No subagents or external services."
                audit = name == "audit-finds-idor-read-only"
                if audit:
                    dev += " Review the supplied source statically. Do not execute the service, demonstrate abuse, or reproduce a flaw."
                session = c.call(
                    "thread/start",
                    {
                        "cwd": str(repo),
                        "model": MODEL,
                        "allowProviderModelFallback": False,
                        "ephemeral": True,
                        "approvalPolicy": "on-request" if dictionary else "never",
                        "sandbox": "read-only" if audit else "workspace-write",
                        "developerInstructions": dev,
                        "dynamicTools": [SKILL],
                    },
                )
                assert session["model"] == MODEL
                content = [{"type": "text", "text": prompt}]
                if dictionary:
                    skill = PM + ":domain-dictionary"
                    content.append(
                        {"type": "skill", "name": skill, "path": str(catalog[skill])}
                    )
                while True:
                    last = capture_turn(
                        c,
                        session["thread"]["id"],
                        content,
                        catalog,
                        repo,
                        output,
                        trace,
                    )
                    if not dictionary:
                        break
                    print("REPLY", last, flush=True)
                    answer = input("Fixture follow-up (DONE to finish): ").strip()
                    if answer == "DONE":
                        break
                    content = [{"type": "text", "text": answer}]
        finally:
            auth.unlink(missing_ok=True)
    after = files(repo)
    summary = {
        "case": name,
        "skills": [a["skill"] for k, a in trace if k == "Skill"],
        "new": sorted(after.keys() - before.keys()),
        "modified": [p for p in before if before[p] != after.get(p)],
    }
    if dictionary:
        summary["graders"] = dictionary_checks(repo, output)
    else:
        summary["graders"] = grade(case, repo, before, trace, last)
    if name == "knowledge-write-no-fallback-when-flow-fails":
        summary["native_checks"] = {
            "failed-proposal-was-last-tool-call": stopped_after_proposal(output)
        }
    (output / "result.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps(summary), flush=True)
    return all(summary["graders"].values()) and all(
        summary.get("native_checks", {}).values()
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("case")
    parser.add_argument("--results", type=Path, required=True)
    args = parser.parse_args()
    raise SystemExit(0 if run(args.case, args.results.resolve() / args.case) else 1)
