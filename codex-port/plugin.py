#!/usr/bin/env python3
"""Activate a TSH plugin and its workers together in a trusted Codex project."""
import argparse
import copy
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tomllib

from adapters.close_workshop import project_lock
from adapters.plugin_roles import apply_roles, plan_roles, read_text, replace

PORT = Path(__file__).resolve().parent
MARKET = "tsh-agentic-collections-codex"


def inventory(repo):
    result = subprocess.run(["codex", "plugin", "list", "--available", "--json"], cwd=repo,
                            capture_output=True, text=True, check=True, timeout=60)
    data = json.loads(result.stdout)
    return {entry["pluginId"]: entry for entry in data["available"] + data["installed"]}


def set_enabled(before, key, enable):
    """Edit a native plugin section while preserving everything the user wrote."""
    original = tomllib.loads(before)
    expected = copy.deepcopy(original)
    expected.setdefault("plugins", {}).setdefault(key, {})["enabled"] = enable
    if original == expected:
        return before
    newline = "\r\n" if "\r\n" in before else "\n"
    value = str(enable).lower()
    lines = before.splitlines(keepends=True)
    in_section = False
    start = None
    for i, line in enumerate(lines):
        if line.lstrip().startswith("["):
            in_section = False
            try:
                header = tomllib.loads(line)
            except ValueError:
                continue
            if header.get("plugins", {}).get(key) == {}:
                start, in_section = i, True
        elif in_section:
            changed, count = re.subn(r"^(\s*enabled\s*=\s*)(?:true|false)([ \t]*(?:#[^\r\n]*)?)(\r?\n)?$",
                                     lambda match: match[1] + value + match[2] + (match[3] or ""), line)
            if count:
                lines[i] = changed
                break
    else:
        if start is None:
            lines += [newline if before and not before.endswith("\n") else "",
                      f'[plugins.{json.dumps(key)}]{newline}', f"enabled = {value}{newline}"]
        else:
            if not lines[start].endswith("\n"):
                lines[start] += newline
            lines.insert(start + 1, f"enabled = {value}{newline}")
    after = "".join(lines)
    try:
        if tomllib.loads(after) == expected:
            return after
    except ValueError:
        pass
    raise ValueError(f"Cannot safely edit the layout of plugins.{key}; update its enabled setting and run sync")


def installed_package(plugin, entry):
    version = entry.get("version")
    cache = Path(os.environ.get("CODEX_HOME") or Path.home() / ".codex") / "plugins/cache"
    candidates = []
    if version and "/" not in version and "\\" not in version:
        candidates.append(cache / entry["marketplaceName"] / plugin / version)
    source = entry.get("source") or {}
    if source.get("source") == "local" and source.get("path"):
        candidates.append(Path(source["path"]))
    candidates.append(PORT / "build/plugins" / plugin)
    for path in candidates:
        manifest = path / ".codex-plugin/plugin.json"
        if manifest.is_file():
            spec = json.loads(manifest.read_text())
            if spec["name"] == plugin and spec["version"] == version:
                if (path / "agents").is_dir() and not (path / "shared/codex/roles").is_dir():
                    raise ValueError(f"Update {plugin} to a release with bundled Codex roles")
                return path.resolve()
    raise ValueError(f"Open this trusted project in Codex to install {plugin} {version}, then retry")


def manage(repo, requested, action):
    repo = repo.resolve()
    with project_lock(repo / ".codex/config.toml"):
        activate(repo, requested, action)


def activate(repo, requested, action):
    root = subprocess.check_output(["git", "rev-parse", "--show-toplevel"], cwd=repo, text=True).strip()
    if Path(root).resolve() != repo:
        raise ValueError(f"Use the project root: {root}")
    plugin, _, market = requested.partition("@")
    if not re.fullmatch(r"tsh-[a-z0-9-]+", plugin) or not (PORT / "build/plugins" / plugin).is_dir():
        raise ValueError(f"Unknown TSH plugin: {plugin}")
    entries = inventory(repo)
    alternatives = [key for key, entry in entries.items() if entry["name"] == plugin]
    if not market:
        if len(alternatives) > 1:
            raise ValueError("Select an exact package ID: " + ", ".join(sorted(alternatives)))
        key = alternatives[0] if alternatives else plugin + "@" + MARKET
    else:
        key = requested
    if action == "enable" and key not in entries:
        raise ValueError(f"{key} is absent from this project's native marketplaces")
    config = repo / ".codex/config.toml"
    before = read_text(config)
    after = before if action == "sync" else set_enabled(before or "", key, action == "enable")
    if before != after:
        replace(config, before, after)
    try:
        entries = inventory(repo) if before != after else entries
        active = [entry for entry in entries.values() if entry["enabled"] and entry["name"] == plugin]
        if action != "sync" and bool(entries.get(key, {}).get("enabled")) != (action == "enable"):
            raise ValueError(f"Codex did not adopt the requested project setting for {key}; check trust and policy")
        if len({entry.get("version") for entry in active}) > 1:
            raise ValueError(f"Two active releases supply the same qualified workers for {plugin}")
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
