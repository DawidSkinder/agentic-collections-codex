"""Synchronize managed roles before a fresh Codex session can use stale definitions."""
import json
import os
from pathlib import Path
import subprocess
import sys
import threading
import time

if __package__:
    from .plugin_roles import apply_roles, plan_owned_roles, plan_roles, require_private
    from .project_lock import project_lock
else:
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from plugin_roles import apply_roles, plan_owned_roles, plan_roles, require_private
    from project_lock import project_lock


def inventory(repo, plugin, *, materialize=False):
    """Read the same project-scoped marketplace state the native session uses."""
    selected = {plugin} if isinstance(plugin, str) else set(plugin)
    with subprocess.Popen(["codex", "app-server"], cwd=repo, text=True, stdin=subprocess.PIPE,
                          stdout=subprocess.PIPE, stderr=subprocess.DEVNULL) as process:
        timer = threading.Timer(45, process.kill)
        timer.start()

        def request(seq, method, params):
            process.stdin.write(json.dumps({"id": seq, "method": method, "params": params}) + "\n")
            process.stdin.flush()
            for line in process.stdout:
                message = json.loads(line)
                if message.get("id") == seq and "method" not in message:
                    if "error" in message:
                        raise ValueError(f"Codex could not read project inventory: {message['error']}")
                    return message["result"]
            raise ValueError("Codex did not return this project's plugin inventory")

        try:
            request(1, "initialize", {"clientInfo": {"name": "tsh-project-plugins", "version": "1"},
                                      "capabilities": {"experimentalApi": True}})
            process.stdin.write('{"method":"initialized"}\n')
            for seq in range(2, 102):
                data = request(seq, "plugin/list", {"cwds": [str(repo)], "marketplaceKinds": ["local"]})
                if data.get("marketplaceLoadErrors"):
                    raise ValueError("Codex could not load every local marketplace. Resolve its catalog errors and retry.")
                entries = {item["id"]: item for market in data["marketplaces"]
                           for item in market["plugins"] if item["name"] in selected}
                if not materialize or all(not item["enabled"] or item["installed"] for item in entries.values()):
                    return entries
                time.sleep(.2)
            raise ValueError(f"Codex has not installed the enabled {plugin} in this project; retry after reconciliation")
        finally:
            timer.cancel()
            process.kill()


def installed_package(plugin, entry):
    version = entry.get("localVersion") or entry.get("version")
    cache = Path(os.environ.get("CODEX_HOME") or Path.home() / ".codex") / "plugins/cache"
    candidates = []
    if version and "/" not in version and "\\" not in version:
        candidates.append(cache / entry["id"].partition("@")[2] / plugin / version)
    source = entry.get("source") or {}
    if source.get("type") == "local" and source.get("path"):
        candidates.append(Path(source["path"]))
    for path in candidates:
        manifest = path / ".codex-plugin/plugin.json"
        if manifest.is_file():
            spec = json.loads(manifest.read_text())
            if spec["name"] == plugin and spec["version"] == version:
                if (path / "agents").is_dir() and not (path / "shared/codex/roles").is_dir():
                    raise ValueError(f"Update {plugin} to a release with bundled Codex roles")
                return path.resolve()
    raise ValueError(f"Open this trusted project in Codex to install {plugin} {version}, then retry")


def reconcile(repo, owners):
    with project_lock(repo / ".codex/config.toml"):
        scopes = {token.removeprefix("local:"): token.startswith("local:") for token in owners}
        entries = inventory(repo, scopes, materialize=True)
        changes = []
        for owner, private in scopes.items():
            active = [entry for entry in entries.values() if entry["name"] == owner and entry["enabled"]]
            if len(active) > 1:
                raise ValueError(f"Multiple enabled sources for {owner}; select one before starting a session")
            planned = (plan_roles(repo, installed_package(owner, active[0]), True) if active
                       else plan_owned_roles(repo, owner, {}, False))
            if private:
                require_private(repo, planned)
            changes.extend(planned)
        apply_roles(changes)
        return bool(changes)


if __name__ == "__main__":
    root = Path(__file__).resolve().parents[2]
    try:
        changed = reconcile(root, sys.argv[1:])
    except (OSError, ValueError, KeyError, subprocess.SubprocessError) as error:
        print(json.dumps({"continue": False, "stopReason": f"TSH workers could not be synchronized. {error}"}))
    else:
        if changed:
            print(json.dumps({"continue": False, "stopReason": "TSH synchronized this project’s workers with the enabled plugins. Open a fresh chat to load the updated role list."}))
