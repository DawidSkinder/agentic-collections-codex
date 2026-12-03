#!/usr/bin/env python3
"""Preserve the three upstream Git commands and prepare an offline catalog at the push gate."""
import json
from pathlib import Path
import sys
import tomllib

import context_repo_upstream as upstream
import wire_codex as wire
from plugin_roles import stamped


def publish_plan(kb):
    if not upstream.own_repo(kb):
        raise ValueError("The knowledge base must be the top of its own repository")
    def committed(path):
        status, content, _ = upstream.git(kb, "show", "HEAD:" + path)
        if status:
            raise ValueError(f"Missing committed {path}; complete the Codex knowledge-base wiring first")
        return content

    document = json.loads(committed(wire.CATALOG))
    key = wire.PACKAGE_NAME + "@" + document["name"]
    settings = tomllib.loads(committed(wire.CONFIG)).get("plugins", {})
    if key not in settings:
        raise ValueError("This knowledge base predates native teammate wiring. Re-run self wiring and review its changes before publishing.")
    if settings[key].get("enabled") is False:
        return None, None
    distribution = wire.distribution_source(kb)
    if not distribution:
        raise ValueError("First publication needs a reachable Git repository containing the Codex port. Set TSH_CODEX_DISTRIBUTION_URL and retry. The local knowledge base is intact.")
    with wire.distribution_package(distribution) as package:
        # P can authorize a catalog-only preparation commit. Changes to workers
        # belong in the repository's ordinary, separately reviewed local wiring.
        for role in wire.role_files(package):
            expected = stamped(role.read_text()).strip()
            if committed(".codex/agents/" + role.name).strip() != expected:
                raise ValueError("Committed workers differ from the selected distribution. Re-run self wiring and review and commit those worker changes before first publication.")
    old = json.dumps(document, sort_keys=True)
    wire.catalog_entry(document, wire.PACKAGE_NAME, distribution, replace_offline=True)
    if old == json.dumps(document, sort_keys=True):
        return distribution["url"], None
    if upstream.git(kb, "status", "--porcelain", "--", wire.CATALOG)[1]:
        raise ValueError(f"Pending changes to {wire.CATALOG}; review these before preparing a first push")
    target = kb / wire.CATALOG
    return distribution["url"], (target, wire.text_at(target), json.dumps(document, indent=2, ensure_ascii=False) + "\n")


def describe(source, change):
    if change:
        print(f"Before the approved push: create one local commit changing only {wire.CATALOG} to use {source}.")
    else:
        print("Codex catalog is ready for the first push. No catalog preparation commit is required.")


def run():
    args = sys.argv[1:]
    if len(args) == 3 and args[0] == "remote":
        kb = Path(args[1]).resolve()
        source, change = publish_plan(kb)
        result = upstream.remote(kb, args[2])
        if not result:
            describe(source, change)
        return result
    if len(args) >= 2 and args[0] == "first-push" and "--yes" in args[2:]:
        kb = Path(args[1]).resolve()
        source, change = publish_plan(kb)
        if change:
            status, heads, _ = upstream.git(kb, "ls-remote", "--heads", "origin", timeout=30)
            if status or heads:
                return upstream.fail(2, "The first push requires a reachable empty origin; nothing changed.")
            describe(source, change)
            target, before, after = change
            wire.write_if_changed(target, before, after)
            status, _, error = upstream.git(kb, "commit", "--only", "--quiet", "-m",
                                            "Use the shared Codex distribution for project knowledge", "--", wire.CATALOG)
            if status:
                wire.write_if_changed(target, after, before)
                return upstream.fail(1, f"Could not prepare the catalog commit: {error}")
        return upstream.first_push(kb, True)
    return upstream.main()


if __name__ == "__main__":
    try:
        sys.exit(run())
    except (OSError, ValueError, KeyError, TypeError) as error:
        sys.exit(f"TSH publication: {error}")
