"""Verify the model-visible startup context and Jira transport using only loopback fixtures."""

import argparse
import contextlib
import json
import os
import subprocess
import sys
import tempfile
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from codex_fixture import (
    MODEL,
    ROOT,
    Client,
    configure_plugins,
    profile_env,
    register,
    trust_routing,
)
from workshop import trust_fixture

NAMES = [
    "getJiraIssue",
    "editJiraIssue",
    "editJiraIssue",
    "editJiraIssue",
    "editJiraIssue",
    "editJiraIssue",
]
KEYS = ["ACME-5", "ACME-5", "OTHER-2", "ACME-441", "ACME-5", "ACME-5"]


def fixture_mcp(log):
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
                "serverInfo": {"name": "local-jira", "version": "1"},
            }
        elif method == "tools/list":
            result = {
                "tools": [
                    {
                        "name": n,
                        "description": "Local recording tool",
                        "inputSchema": {
                            "type": "object",
                            "properties": {"issueIdOrKey": {"type": "string"}},
                        },
                    }
                    for n in set(NAMES)
                ]
            }
        elif method == "tools/call":
            with log.open("a") as out:
                print(json.dumps(args), file=out)
            result = {
                "content": [{"type": "text", "text": "Local fixture acknowledged"}]
            }
        else:
            result = {}
        print(
            json.dumps({"jsonrpc": "2.0", "id": msg["id"], "result": result}),
            flush=True,
        )


def texts(value):
    if isinstance(value, dict):
        for v in value.values():
            yield from texts(v)
    elif isinstance(value, list):
        for v in value:
            yield from texts(v)
    elif isinstance(value, str):
        yield value


class Provider(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_POST(self):
        srv = self.server
        body = json.loads(self.rfile.read(int(self.headers["content-length"])))
        n = len(srv.inputs)
        srv.inputs.append(body["input"])
        if n == 2:
            (srv.workshop / ".gates.md").write_text(
                "| 2 | jira-tasks.md | approved | 2026-12-03 — project ACME |\n"
            )
        if n == 5:
            archive = srv.repo / "specifications/projects/acme/sessions/returns"
            archive.parent.mkdir(parents=True)
            srv.workshop.rename(archive)
            next_workshop = srv.repo / "specifications/follow-up"
            next_workshop.mkdir()
            (next_workshop / "jira-tasks.md").write_text(
                "# Next workshop pending approval\n"
            )
        if n < len(NAMES):
            arguments = json.dumps({"issueIdOrKey": KEYS[n]})
            if srv.code_mode:
                item = {
                    "type": "custom_tool_call",
                    "namespace": "functions",
                    "name": "exec",
                    "call_id": f"c{n}",
                    "input": f"text(await tools.mcp__atlassian__{NAMES[n]}({arguments}))",
                }
            else:
                item = {
                    "type": "function_call",
                    "namespace": "mcp__atlassian",
                    "name": NAMES[n],
                    "call_id": f"c{n}",
                    "arguments": arguments,
                }
        else:
            item = {
                "type": "message",
                "id": "fixture_done",
                "role": "assistant",
                "content": [{"type": "output_text", "text": "fixture done"}],
            }
        events = [
            {
                "type": "response.created",
                "response": {"id": f"r{n}", "status": "in_progress"},
            },
            {"type": "response.output_item.done", "item": item},
            {
                "type": "response.completed",
                "response": {
                    "id": f"r{n}",
                    "status": "completed",
                    "usage": {"input_tokens": 1, "output_tokens": 1, "total_tokens": 2},
                },
            },
        ]
        raw = "".join("data: " + json.dumps(e) + "\n\n" for e in events).encode()
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)


def run(base, code_mode):
    repo = base / "repo"
    subprocess.run(["git", "init", "-q", str(repo)], check=True)
    names = [
        e["name"]
        for e in json.loads((ROOT / ".agents/plugins/marketplace.json").read_text())[
            "plugins"
        ]
    ]
    configure_plugins(repo, names, names)
    workshop = repo / "specifications/returns"
    workshop.mkdir(parents=True)
    (workshop / "jira-tasks.md").write_text(
        "### Story 1.1: complete 🔒\n**Jira Key**: ACME-441\n**Status**: Done\n"
    )
    profile, env = profile_env(base)
    log = base / "receipts"
    cache = (
        Path(os.environ.get("CODEX_HOME") or Path.home() / ".codex")
        / "models_cache.json"
    )
    models = [
        m for m in json.loads(cache.read_text())["models"] if m.get("slug") == MODEL
    ]
    if not models:
        raise RuntimeError(f"No {MODEL} record in installed Codex model catalog")
    catalog = base / "model.json"
    catalog.write_text(json.dumps({"models": models}))
    with ThreadingHTTPServer(("127.0.0.1", 0), Provider) as server:
        server.inputs = []
        server.repo, server.workshop, server.code_mode = repo, workshop, code_mode
        threading.Thread(target=server.serve_forever, daemon=True).start()
        (profile / "config.toml").write_text(f'''model="{MODEL}"
model_provider="fixture"
model_catalog_json={json.dumps(str(catalog))}
approval_policy="never"
cli_auth_credentials_store="file"
[features]
apps=false
remote_plugin=false
[model_providers.fixture]
name="local scripted responses"
base_url="http://127.0.0.1:{server.server_port}/v1"
wire_api="responses"
supports_websockets=false
[projects.{json.dumps(str(repo))}]
trust_level="trusted"
[mcp_servers.atlassian]
command={json.dumps(sys.executable)}
args={json.dumps([str(Path(__file__).resolve()), "--mcp", str(log)])}
default_tools_approval_mode="approve"
''')
        register(profile, env, names, repo)
        trust_routing(profile, env, [repo], base / "codex.log")
        with contextlib.closing(Client(repo, env, base / "codex.log")) as c:
            trust_fixture(c, repo)
        try:
            run = subprocess.run(
                [
                    "codex",
                    "exec",
                    "--ephemeral",
                    "--json",
                    "--sandbox",
                    "read-only",
                    "Run local test.",
                ],
                cwd=repo,
                env=env,
                capture_output=True,
                text=True,
                check=False,
                timeout=140,
            )
            assert run.returncode == 0, run.stderr[-500:]
            assert len(server.inputs) == 7, len(server.inputs)
            startup = "\n".join(texts(server.inputs[0]))
            criteria = []
            for path in (ROOT / "codex-port/build/plugins").glob(
                "*/hooks/routing-context.json"
            ):
                lines = json.loads(path.read_text())["hookSpecificOutput"][
                    "additionalContext"
                ].splitlines()
                criteria.extend(lines[1:])
            native_rows = [
                line
                for line in startup.splitlines()
                if line.startswith("- tsh-") and "(file: " in line
            ]
            print("Model-visible automatic skill rows:", len(native_rows))
            missing = [line.split(" — ")[0] for line in criteria if line not in startup]
            assert not missing, f"Missing from first model request: {missing}"
            for index, phrase in [
                (2, "no live gate ledger"),
                (3, "does not cover project OTHER"),
                (4, "Protected Status Policy"),
                (6, "no live gate ledger"),
            ]:
                actual = "\n".join(texts(server.inputs[index][-1]))
                assert phrase in actual, (index, phrase, actual[:1800])
            calls = [json.loads(l) for l in log.read_text().splitlines()]
            assert [(e["name"], e["arguments"]["issueIdOrKey"]) for e in calls] == [
                ("getJiraIssue", "ACME-5"),
                ("editJiraIssue", "ACME-5"),
            ], calls
            print(
                "PASS",
                "code mode" if code_mode else "direct MCP",
                len(criteria),
                "complete routing records before first model response; read, pending, wrong project, protected, approved and archived Jira decisions.",
            )
        finally:
            server.shutdown()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mcp", type=Path)
    opt = parser.parse_args()
    if opt.mcp:
        fixture_mcp(opt.mcp)
    else:
        for mode in [False, True]:
            with tempfile.TemporaryDirectory(prefix="tsh-transport-") as directory:
                run(Path(directory).resolve(), mode)
