"""Small JSON-RPC client for local Codex acceptance fixtures."""

import contextlib
import json
import os
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MARKET = "tsh-agentic-collections-codex"
MODEL = "gpt-6.2-sol"


class Client:
    def __init__(self, cwd, env, log):
        self.log = log.open("a")
        self.proc = subprocess.Popen(
            ["codex", "app-server"],
            cwd=cwd,
            env=env,
            stdin=-1,
            stdout=-1,
            stderr=self.log,
            text=True,
            bufsize=1,
        )
        self.sequence = 0
        self.call(
            "initialize",
            {
                "clientInfo": {"name": "tsh_acceptance", "version": "1"},
                "capabilities": {"experimentalApi": True},
            },
        )
        self.send({"method": "initialized"})

    def send(self, payload):
        self.proc.stdin.write(json.dumps(payload) + "\n")
        self.proc.stdin.flush()

    def read(self):
        line = self.proc.stdout.readline()
        if not line:
            raise OSError("Codex app-server ended before replying")
        return json.loads(line)

    def call(self, method, params):
        self.sequence += 1
        self.send({"id": self.sequence, "method": method, "params": params})
        while True:
            msg = self.read()
            if "method" not in msg and msg.get("id") == self.sequence:
                if "error" in msg:
                    raise RuntimeError(f"{method}: {msg['error']}")
                return msg["result"]

    def close(self):
        self.proc.terminate()
        try:
            self.proc.wait(8)
        except subprocess.TimeoutExpired:
            self.proc.kill()
            self.proc.wait()
        self.log.close()


def profile_env(base):
    profile = base / "profile"
    profile.mkdir(mode=0o700, exist_ok=True)
    env = {
        "HOME": str(base),
        "CODEX_HOME": str(profile),
        "PATH": os.environ["PATH"],
        "PYTHONDONTWRITEBYTECODE": "1",
    }
    return profile, env


def bundled_model_catalog(profile, env):
    """Use the installed CLI's offline tool definitions for a scripted provider."""
    catalog = profile / "fixture-model-catalog.json"
    with catalog.open("w") as out:
        subprocess.run(
            ["codex", "debug", "models", "--bundled"],
            cwd=profile, env=env, stdout=out, check=True, timeout=30,
        )
    return catalog


def configure_plugins(repo, selected, all_names):
    directory = repo / ".codex"
    directory.mkdir(exist_ok=True)
    lines = []
    for name in all_names:
        key = json.dumps(f"{name}@{MARKET}")
        lines.extend([f"[plugins.{key}]", f"enabled = {str(name in selected).lower()}"])
        manifest = ROOT / "codex-port/build/plugins" / name / ".mcp.json"
        if manifest.is_file():
            for server in json.loads(manifest.read_text())["mcpServers"]:
                lines.extend(
                    [
                        f"[plugins.{key}.mcp_servers.{json.dumps(server)}]",
                        "enabled = false",
                    ]
                )
    (directory / "config.toml").write_text("\n".join(lines) + "\n")


def register(profile, env, names, cwd):
    for arguments in [["marketplace", "add", str(ROOT)]] + [
        ["add", f"{name}@{MARKET}"] for name in names
    ]:
        subprocess.run(
            ["codex", "plugin", *arguments],
            cwd=cwd,
            env=env,
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE,
            text=True,
        )


def grant_fixture_login(profile):
    source = Path(os.environ.get("CODEX_HOME") or Path.home() / ".codex") / "auth.json"
    if not source.is_file():
        raise RuntimeError(
            "The isolated real-model test requires an existing Codex file login"
        )
    target = profile / "auth.json"
    target.symlink_to(source)
    return target


def trust_routing(profile, env, repos, log):
    """Trust only the bundled, read-only routing records in a disposable profile."""
    if (
        Path(env["CODEX_HOME"]).resolve() != profile.resolve()
        or profile.resolve() == (Path.home() / ".codex").resolve()
    ):
        raise ValueError("This test helper requires an isolated profile")
    with contextlib.closing(Client(repos[0], env, log)) as client:
        records = client.call("hooks/list", {"cwds": [str(r) for r in repos]})["data"]
        entries = {}
        for record in records:
            for hook in record["hooks"]:
                if (hook.get("pluginId") or "").endswith("@" + MARKET) and hook[
                    "command"
                ] == 'cat "$PLUGIN_ROOT/hooks/routing-context.json"':
                    entries[hook["key"]] = hook
        edits = []
        for hook in entries.values():
            key = "hooks.state." + json.dumps(hook["key"])
            for field, value in zip(
                ["trusted_hash", "trusted_content_hash"], hook["currentHash"].split("/")
            ):
                edits.append(
                    {
                        "keyPath": key + "." + field,
                        "mergeStrategy": "replace",
                        "value": value,
                    }
                )
        if not edits:
            raise ValueError("No project routing records found")
        client.call("config/batchWrite", {"edits": edits, "reloadUserConfig": False})
        return len(entries)
