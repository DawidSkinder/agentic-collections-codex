#!/usr/bin/env python3
"""Activate a TSH plugin and its workers together in a trusted Codex project."""
import argparse
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import threading
import time

from adapters.close_workshop import project_lock
from adapters.plugin_roles import apply_roles, plan_roles, read_text, replace, set_enabled

PORT = Path(__file__).resolve().parent


def inventory(repo, plugin, *, materialize=False):
    """Read the same project-scoped marketplace state the native session uses."""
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
                           for item in market["plugins"] if item["name"] == plugin}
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


def manage(repo, requested, action, *, skip_absent=False):
    repo = repo.resolve()
    with project_lock(repo / ".codex/config.toml"):
        activate(repo, requested, action, skip_absent)


def activate(repo, requested, action, skip_absent):
    root = subprocess.check_output(["git", "rev-parse", "--show-toplevel"], cwd=repo, text=True).strip()
    if Path(root).resolve() != repo:
        raise ValueError(f"Use the project root: {root}")
    plugin, _, market = requested.partition("@")
    if not re.fullmatch(r"tsh-[a-z0-9-]+", plugin) or not (PORT / "build/plugins" / plugin).is_dir():
        raise ValueError(f"Unknown TSH plugin: {plugin}")
    config = repo / ".codex/config.toml"
    before = read_text(config)
    entries = inventory(repo, plugin, materialize=action == "sync")
    if skip_absent and not entries and not any((repo / ".codex/agents").glob(plugin + "--*.toml")):
        return
    bindings = [key for key in entries if f"# TSH company package: {key}" in (before or "").splitlines()]
    if market:
        key = requested
    else:
        active_keys = [key for key, entry in entries.items() if entry["enabled"]]
        candidates = active_keys or bindings or list(entries)
        if len(candidates) > 1:
            raise ValueError("Select an exact package ID: " + ", ".join(sorted(candidates)))
        key = candidates[0] if candidates else requested
    if key not in entries:
        raise ValueError(f"{key} is absent from the trusted project's native inventory; worker files preserved")
    if action == "enable" and bindings and key not in bindings:
        raise ValueError(f"Project wiring uses {bindings[0]}; enable that source instead")
    if action == "enable" and any(k != key and v["enabled"] for k, v in entries.items()):
        raise ValueError(f"Another source of {plugin} is enabled; use that package ID or disable it first")
    after = before if action == "sync" else set_enabled(before or "", key, action == "enable")
    if before != after:
        replace(config, before, after)
    try:
        entries = inventory(repo, plugin, materialize=True) if action != "sync" else entries
        active = [entry for entry in entries.values() if entry["enabled"] and entry["name"] == plugin]
        if key not in entries or (action != "sync" and entries[key]["enabled"] != (action == "enable")):
            raise ValueError(f"Codex did not adopt the requested project setting for {key}; check trust and policy")
        if len(active) > 1:
            raise ValueError(f"Multiple sources enable {plugin}; re-run project wiring or disable one source by exact ID")
        package = installed_package(plugin, active[0]) if active else PORT / "build/plugins" / plugin
        changes = plan_roles(repo, package, bool(active))
        apply_roles(changes)
    except (OSError, ValueError, subprocess.SubprocessError):
        if before != after:
            replace(config, after, before)
        raise
    print(f"{key}: {'enabled' if entries.get(key, {}).get('enabled') else 'disabled'}; "
          f"{len(changes)} worker files updated. Start a fresh Codex session.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["enable", "disable", "sync"])
    parser.add_argument("plugin", help="TSH package name, optionally qualified with @marketplace")
    parser.add_argument("--project", type=Path, default=Path.cwd(), help="target Git project root")
    args = parser.parse_args()
    try:
        manage(args.project, args.plugin, args.action)
    except (ValueError, KeyError, OSError, subprocess.SubprocessError) as error:
        parser.exit(1, f"TSH plugin: {error}\n")
