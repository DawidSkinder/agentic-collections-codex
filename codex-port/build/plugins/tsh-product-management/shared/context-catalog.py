#!/usr/bin/env python3
"""Adapt a TSH knowledge base's plugin catalog for native Codex discovery."""

import argparse
import json
import re
from urllib.parse import urlsplit
from pathlib import Path


NAME = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
CONTEXT_INSTRUCTIONS = """# TSH project knowledge base

Read this repository's `CLAUDE.md` before using or changing the knowledge base.
For a workspace, also read the nearest workspace `CLAUDE.md` under `docs/` for
its owner, scope and rules. The same source documents guide both clients.
Apply the project-context skill's ownership and branch, commit and push approvals.
"""


def prepare(context, *, check):
    source = context / ".claude-plugin/marketplace.json"
    original = json.loads(source.read_text(encoding="utf-8"))
    name = original["name"]
    if not NAME.fullmatch(name) or not name.endswith("-context"):
        raise ValueError(f"{source}: expected a TSH project context marketplace")

    entries = []
    for entry in original["plugins"]:
        plugin = entry["name"]
        relative = f"./plugins/{plugin}"
        if not NAME.fullmatch(plugin) or entry["source"] != relative:
            raise ValueError(f"{source}: expected a bundled local plugin for {plugin}")
        directory = context / relative
        if not directory.resolve().is_relative_to(context):
            raise ValueError(f"{directory}: plugin path leaves this knowledge base")
        manifest_path = directory / ".claude-plugin/plugin.json"
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        if manifest["name"] != plugin or not manifest["version"] or not manifest["description"]:
            raise ValueError(f"{manifest_path}: incorrect name or missing metadata")
        entries.append({"name": plugin, "source": {"source": "local", "path": relative}})
    if not entries:
        raise ValueError(f"{source}: no entries")

    catalog = {"name": name, "plugins": entries}
    target = context / ".agents/plugins/marketplace.json"
    if target.resolve() != target:
        raise ValueError(f"{target}: refusing to write through a symlink")
    if target.exists():
        existing = json.loads(target.read_text(encoding="utf-8"))
        # The attachment adds one company package to this data-only marketplace.
        company = [p for p in existing["plugins"] if p["name"] == "tsh-product-management"]
        if len(company) == 1:
            source = company[0].get("source", {})
            path = source.get("path", "")
            url = source.get("url", "")
            offline = source.get("source") == "local" and re.fullmatch(
                r"\./\.git/tsh-codex/tsh-product-management/[a-zA-Z0-9+.\-]+", path)
            remote = (source.get("source") == "git-subdir"
                      and path == "codex-port/build/plugins/tsh-product-management"
                      and (urlsplit(url).scheme in {"https", "ssh"} or url.startswith("git@")))
            if remote or offline or source == {"source": "local", "path": "./.agents/packages/tsh-product-management"}:
                existing["plugins"].remove(company[0])
        if existing != catalog:
            raise ValueError(f"{target}: existing Codex catalog differs, left untouched")
    elif check:
        raise ValueError(f"{target}: Codex catalog is missing")
    if not target.exists():
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open("x", encoding="utf-8") as file:
            file.write(json.dumps(catalog, indent=2) + "\n")
    instructions = context / "AGENTS.md"
    if not check and (context / "CLAUDE.md").is_file() and not instructions.exists() and not instructions.is_symlink():
        with instructions.open("x", encoding="utf-8") as file:
            file.write(CONTEXT_INSTRUCTIONS)
    return target


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("context", type=Path)
    parser.add_argument("--check", action="store_true", help="validate without writing")
    args = parser.parse_args()
    try:
        print(prepare(args.context.resolve(), check=args.check))
    except (OSError, KeyError, TypeError, ValueError) as error:
        parser.exit(2, f"{error}\n")
