#!/usr/bin/env python3
"""Activate a TSH plugin and its workers together in a trusted Codex project."""
import argparse
import tomllib
from pathlib import Path
import re
import subprocess

from adapters.role_lifecycle import inventory, installed_package
from adapters.project_lock import project_lock
from adapters.plugin_roles import HOOK_PREFIX, apply_roles, lifecycle_files, plan_roles, read_text, replace, require_private, set_enabled

PORT = Path(__file__).resolve().parent


def manage(repo, requested, action, *, skip_absent=False):
    repo = repo.resolve()
    with project_lock(repo / ".codex/config.toml"):
        activate(repo, requested, action, skip_absent)


def private_attachment(config, plugin):
    entries = tomllib.loads(config or "").get("hooks", {}).get("SessionStart", [])
    return any(hook.get("command") == HOOK_PREFIX + "local:" + plugin
               for entry in entries for hook in entry.get("hooks", []))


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
    private = private_attachment(before, plugin)
    if before != after:
        if private:
            require_private(repo, [(config, before, after)])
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
        if any((package / "shared/codex/roles").glob("*.toml")):
            changes += lifecycle_files(repo, plugin, local=private)
        if private:
            require_private(repo, changes)
        apply_roles(changes)
    except (OSError, ValueError, subprocess.SubprocessError):
        if before != after:
            replace(config, after, before)
        raise
    print(f"{key}: {'enabled' if entries.get(key, {}).get('enabled') else 'disabled'}; "
          f"{len(changes)} project files updated. Start a fresh Codex session.")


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
