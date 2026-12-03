"""Exercise a real Codex worker using a scripted, loopback-only model and MCP servers."""

import contextlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from codex_fixture import MODEL, ROOT, Client, profile_env, register
from workshop import PM, trust_fixture

ROLE = PM + "--discovery-analyst"
PARENT_INPUT = "Synthetic parent reference " + uuid.uuid4().hex
WORKSHOP = "Synthetic workshop verified at the returns desk."


def call(name, args, namespace=None):
    item = {"type": "function_call", "name": name, "arguments": json.dumps(args)}
    if namespace:
        item["namespace"] = namespace
    return item


def jira(which):
    return call("getJiraIssue", {"issueIdOrKey": which}, "mcp__atlassian")


def figma(which):
    code = (
        "text(await tools.mcp__figma__get_metadata("
        + json.dumps({"nodeId": which})
        + "))"
    )
    return {
        "type": "custom_tool_call",
        "namespace": "functions",
        "name": "exec",
        "input": code,
    }


def finish():
    return {
        "type": "message",
        "id": uuid.uuid4().hex,
        "role": "assistant",
        "content": [{"type": "output_text", "text": "Fixture complete"}],
    }


def design_fixture(directory):
    """Expose one harmless Figma-shaped read and record the caller's node ID."""
    for line in sys.stdin:
        message = json.loads(line)
        if "id" not in message:
            continue
        method, params = message.get("method"), message.get("params", {})
        if method == "initialize":
            result = {
                "protocolVersion": params["protocolVersion"],
                "capabilities": {"tools": {}},
                "serverInfo": {"name": "local-design-fixture", "version": "1"},
            }
        elif method == "tools/list":
            result = {
                "tools": [
                    {
                        "name": "get_metadata",
                        "description": "Read a synthetic node.",
                        "inputSchema": {
                            "type": "object",
                            "properties": {"nodeId": {"type": "string"}},
                        },
                    }
                ]
            }
        elif method == "tools/call":
            with (directory / "calls.jsonl").open("a") as out:
                print(
                    json.dumps(
                        {"name": params["name"], "arguments": params["arguments"]}
                    ),
                    file=out,
                )
            result = {"content": [{"type": "text", "text": "Synthetic design node"}]}
        else:
            result = {}
        print(
            json.dumps({"jsonrpc": "2.0", "id": message["id"], "result": result}),
            flush=True,
        )


class Responses(BaseHTTPRequestHandler):
    def log_message(self, *_):
        pass

    def do_POST(self):
        data = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        messages = [row for row in data["input"] if row.get("type") == "message"]
        instructions = "\n".join(
            part.get("text", "")
            for row in messages
            if row.get("role") == "developer"
            for part in row.get("content", [])
            if isinstance(part, dict)
        )
        child = (
            "## Preloaded skill $" + PM + ":analyzing-discovery-context" in instructions
        )
        steps = self.server.steps[child]
        outputs = [
            row.get("output")
            for row in data["input"]
            if row.get("type") in {"function_call_output", "custom_tool_call_output"}
        ]
        steps.append(
            {
                "inherited": PARENT_INPUT in json.dumps(messages),
                "preloaded": self.server.procedure in instructions,
                "previous": str(outputs[-1]) if outputs else "",
            }
        )
        index = len(steps) - 1
        if child:
            script = [
                jira("ACME-1"),
                figma("ACME-1"),
                {
                    "type": "custom_tool_call",
                    "name": "apply_patch",
                    "input": "*** Begin Patch\n*** Add File: worker-test.txt\n+fixture\n*** End Patch",
                },
                call("exec_command", {"cmd": "cat workshop.md", "login": False}),
            ]
            item = script[index] if index < len(script) else finish()
            if index >= len(script):
                self.server.child_done.set()
        elif index == 0:
            item = call(
                "spawn_agent",
                {
                    "task_name": "discover",
                    "agent_type": ROLE,
                    "message": "Read the assigned workshop.md.",
                    "fork_turns": "none",
                    "model": MODEL,
                    "reasoning_effort": "xhigh",
                },
                "collaboration",
            )
        elif index == 1:
            self.server.child_done.wait(35)
            item = jira("ACME-2")
        elif index == 2:
            item = figma("ACME-2")
        else:
            item = finish()
        if item["type"] != "message":
            item["call_id"] = "call_" + uuid.uuid4().hex
        rid = "resp_" + uuid.uuid4().hex
        events = [
            {
                "type": "response.created",
                "response": {"id": rid, "status": "in_progress"},
            },
            {"type": "response.output_item.done", "item": item},
            {
                "type": "response.completed",
                "response": {
                    "id": rid,
                    "status": "completed",
                    "output": [item],
                    "usage": {"input_tokens": 1, "output_tokens": 1, "total_tokens": 2},
                },
            },
        ]
        wire = "".join(
            "data: " + json.dumps(event) + "\n\n" for event in events
        ).encode()
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.send_header("Content-Length", str(len(wire)))
        self.end_headers()
        self.wfile.write(wire)


def run(base):
    repo = base / "project"
    subprocess.run(["git", "init", "-q", str(repo)], check=True)
    profile, env = profile_env(base)
    directory = repo / ".codex/agents"
    directory.mkdir(parents=True)
    shutil.copy2(ROOT / "codex-port/build/agents" / (ROLE + ".toml"), directory)
    (repo / "workshop.md").write_text(WORKSHOP)
    cache = (
        Path(os.environ.get("CODEX_HOME") or Path.home() / ".codex")
        / "models_cache.json"
    )
    models = [
        m for m in json.loads(cache.read_text())["models"] if m.get("slug") == MODEL
    ]
    if not models:
        raise RuntimeError(f"Local Codex model catalog lacks {MODEL}")
    catalog = base / "model.json"
    catalog.write_text(json.dumps({"models": models}))
    skill = (
        ROOT
        / "codex-port/build/plugins"
        / PM
        / "skills/analyzing-discovery-context/SKILL.md"
    )
    with ThreadingHTTPServer(("127.0.0.1", 0), Responses) as server:
        server.steps = {False: [], True: []}
        server.child_done = threading.Event()
        server.procedure = skill.read_text().split("---", 2)[2].strip()
        config = f'''model="{MODEL}"
model_provider="fixture"
model_reasoning_effort="xhigh"
model_catalog_json={json.dumps(str(catalog))}
approval_policy="never"
cli_auth_credentials_store="file"
[model_providers.fixture]
name="Local scripted provider"
base_url="http://127.0.0.1:{server.server_port}/v1"
wire_api="responses"
supports_websockets=false
[features]
multi_agent=true
remote_plugin=false
apps=false
[agents]
enabled=true
default_subagent_model="{MODEL}"
default_subagent_reasoning_effort="xhigh"
[projects.{json.dumps(str(repo))}]
trust_level="trusted"
'''
        for name in ("atlassian", "figma"):
            data = base / name
            data.mkdir()
            (data / "issues.json").write_text(json.dumps({"ACME-2": {"key": "ACME-2"}}))
            args = (
                [
                    str(Path(__file__).with_name("jira_fixture.py").resolve()),
                    str(data),
                    str(repo),
                ]
                if name == "atlassian"
                else [str(Path(__file__).resolve()), "--design-fixture", str(data)]
            )
            config += f'[mcp_servers.{name}]\nrequired=true\ndefault_tools_approval_mode="approve"\n'
            config += f"command={json.dumps(sys.executable)}\nargs={json.dumps(args)}\n"
        (profile / "config.toml").write_text(config)
        register(profile, env, [PM], repo)
        with contextlib.closing(Client(repo, env, base / "rpc.log")) as client:
            trust_fixture(client, repo)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            subprocess.run(
                [
                    "codex",
                    "exec",
                    "--ephemeral",
                    "--json",
                    "--sandbox",
                    "workspace-write",
                    PARENT_INPUT,
                ],
                cwd=repo,
                env=env,
                check=True,
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                timeout=100,
            )
        finally:
            server.shutdown()
        child, parent = server.steps[True], server.steps[False]
        assert (len(child), len(parent)) == (5, 4), (child, parent)
        assert parent[0]["inherited"] and all(
            not row["inherited"] and row["preloaded"] for row in child
        )
        for step in (1, 2, 3):
            assert "blocked by PreToolUse hook" in child[step]["previous"], child[step]
        assert not (repo / "worker-test.txt").exists()
        assert WORKSHOP in child[4]["previous"], child[4]
        expected = {
            "atlassian": ("getJiraIssue", {"issueIdOrKey": "ACME-2"}),
            "figma": ("get_metadata", {"nodeId": "ACME-2"}),
        }
        for name, request in expected.items():
            calls = [
                json.loads(s)
                for s in (base / name / "calls.jsonl").read_text().splitlines()
            ]
            assert [(c["name"], c["arguments"]) for c in calls] == [request]
    print(
        "PASS: fresh worker context, preload in first request, local read, direct and code-mode"
    )
    print("worker denials, positive parent controls, and exact fixture receipt counts.")


if __name__ == "__main__":
    if sys.argv[1:2] == ["--design-fixture"]:
        design_fixture(Path(sys.argv[2]))
    else:
        with tempfile.TemporaryDirectory(prefix="tsh-worker-test-") as directory:
            run(Path(directory).resolve())
