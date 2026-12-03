#!/usr/bin/env python3
"""Run the original knowledge-base wirer with a project-scoped Codex installer."""
import argparse
import json
import os
from pathlib import Path
import re
import sys
import tempfile
import tomllib

import wire_repos as upstream

COMPANY = "tsh-product-management@tsh-agentic-collections-codex"
CONFIG = ".codex/config.toml"
CATALOG = ".agents/plugins/marketplace.json"


def text_at(path):
    if path.resolve() != path:
        raise ValueError(f"{path}: refusing to change a symlink")
    return path.read_text(encoding="utf-8") if path.exists() else ""


def write_if_changed(path, before, after):
    if before == after:
        return
    if text_at(path) != before:
        raise ValueError(f"{path}: changed during attachment; retry with the current file")
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, delete=False) as f:
        tmp = Path(f.name)
        f.write(after)
    try:
        if path.exists():
            tmp.chmod(path.stat().st_mode & 0o777)
        os.replace(tmp, path)
    finally:
        tmp.unlink(missing_ok=True)



def owned_block(text, slug, body):
    start, end = f"# TSH {slug}-context begin", f"# TSH {slug}-context end"
    pattern = rf"^{re.escape(start)}\n.*?^{re.escape(end)}(?:\n|$)"
    clean, count = re.subn(pattern, "", text, flags=re.MULTILINE | re.DOTALL)
    if count > 1 or start in clean or end in clean:
        raise ValueError(f"Unrecognized managed config block for {slug}")
    if not body:
        return clean
    sep = "" if not clean or clean.endswith("\n") else "\n"
    return f"{clean}{sep}{start}\n{body.rstrip()}\n{end}\n"


def tracked(repo, path):
    return upstream.git("ls-files", "--error-unmatch", "--", path, cwd=repo)[0] == 0


def plan(repo, kb, slug, url, mode):
    market, plugin = slug + "-context", slug + "-shared"
    changes = []
    if mode == "commit":
        path = repo / CATALOG
        before = text_at(path)
        doc = json.loads(before) if before else {"name": market, "plugins": []}
        market = doc["name"]
        if not isinstance(market, str) or not re.fullmatch(r"[a-z0-9][a-z0-9-]*", market):
            raise ValueError(f"{path}: invalid marketplace name")
        source = {"source": "git-subdir", "url": url, "path": f"plugins/{plugin}"}
        candidates = [p for p in doc["plugins"] if p["name"] == plugin]
        if candidates and (len(candidates) != 1 or candidates[0]["source"] != source):
            raise ValueError(f"{path}: a different source already supplies {plugin}; left untouched")
        if not candidates:
            doc["plugins"].append({"name": plugin, "source": source})
            changes.append((path, before, json.dumps(doc, ensure_ascii=False, indent=2) + "\n"))
    path = repo / CONFIG
    before = text_at(path)
    clean = owned_block(before, slug, "")
    config = tomllib.loads(clean)
    blocks = []
    if mode == "local":
        source = {"source_type": "local", "source": str(kb)}
        existing = config.get("marketplaces", {}).get(market)
        if existing and any(existing.get(k) != v for k, v in source.items()):
            raise ValueError(f"{path}: marketplace {market} already points elsewhere")
        if not existing:
            blocks.append(f'[marketplaces.{json.dumps(market)}]\nsource_type = "local"\nsource = {json.dumps(str(kb))}')
    key = f"{plugin}@{market}"
    claude_mode = "settings.local.json" if mode == "local" else "settings.json"
    original_settings, err = upstream.read_json(repo / ".claude" / claude_mode)
    if err:
        raise ValueError(f"{repo}: {err}")
    company_enabled = original_settings.get("enabledPlugins", {}).get(upstream.KNOWLEDGE_PLUGIN, True)
    for package in (key, COMPANY):
        existing = config.get("plugins", {}).get(package)
        if existing is None:
            enabled = "false" if package == COMPANY and company_enabled is False else "true"
            blocks.append(f'[plugins.{json.dumps(package)}]\nenabled = {enabled}')
        elif package == key and existing.get("enabled") is False:
            raise ValueError(f"{path}: {key} is explicitly disabled")
    after = owned_block(before, slug, "\n\n".join(blocks))
    tomllib.loads(after)
    if mode == "local" and before != after:
        if tracked(repo, CONFIG):
            raise ValueError(f"Client-local mode cannot change tracked {path}; Codex has no local config override")
        if clean.strip() and upstream.git("check-ignore", "-q", "--", CONFIG, cwd=repo)[0]:
            raise ValueError(f"{path} contains unrelated untracked settings; refusing to hide them from git")
    changes.append((path, before, after))
    if mode != "self":
        code, directory, err = upstream.git("rev-parse", "--git-path", "info/exclude", cwd=repo)
        if code:
            raise ValueError(f"{repo}: {err}")
        exclude = (repo / directory).resolve()
        prior = text_at(exclude)
        ignore = f"/{CONFIG}" if mode == "local" and not tracked(repo, CONFIG) else ""
        changed = owned_block(prior, slug, ignore)
        if changed != prior:
            # The original wirer also appends its own entries while the wiring runs.
            changes.insert(0, (exclude, None, ignore))
    return changes


def run():
    parser = argparse.ArgumentParser(add_help=False)
    parser.add_argument("--kb", required=True, type=Path)
    parser.add_argument("--slug", required=True)
    parser.add_argument("--url", default="")
    parser.add_argument("--self", action="store_true")
    parser.add_argument("--local", nargs="*", default=[], type=Path)
    parser.add_argument("--commit", nargs="*", default=[], type=Path)
    args, _ = parser.parse_known_args()
    kb = args.kb.expanduser().resolve()
    if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", args.slug):
        raise ValueError("Invalid knowledge-base slug")
    modes = {}
    if args.self:
        modes[kb] = "self"
    for requested, targets in (("commit" if args.url else "local", args.commit), ("local", args.local)):
        for repo in targets:
            repo = repo.expanduser().resolve()
            if repo in modes and requested != modes[repo]:
                raise ValueError(f"{repo}: incompatible attachment modes")
            modes[repo] = requested
    plans = {repo: plan(repo, kb, args.slug, args.url, mode) for repo, mode in modes.items()}

    def register(repo, _source, _plugin, _scope):
        try:
            for path, before, after in plans[repo]:
                if before is None:
                    before = text_at(path)
                    after = owned_block(before, args.slug, after)
                write_if_changed(path, before, after)
            print(f"  + {repo.name}: Codex {modes[repo]} attachment ({CONFIG})"
                  + (f", {CATALOG} for the team's pull request" if modes[repo] == "commit" else ""))
        except (OSError, ValueError) as e:
            return str(e)
        return None

    # Keep upstream validation, per-target ordering, registry, ownership and diagnostics.
    # Replace only Claude's two process-wide CLI invocations at its registration callback.
    upstream.register = register
    if "--register" not in sys.argv:
        sys.argv.append("--register")
    return upstream.main()


def startup(cwd):
    hit = upstream.locator.find_wiring(cwd)
    if hit:
        _, _, mode, _, root = hit
        pointer = "CLAUDE.local.md" if mode == "local" else "CLAUDE.md"
        if root is None:
            print(f"{pointer} in the main checkout or default branch")
        else:
            print(pointer)


if __name__ == "__main__":
    try:
        if len(sys.argv) == 3 and sys.argv[1] == "--startup":
            startup(Path(sys.argv[2]).resolve())
        else:
            sys.exit(run())
    except (OSError, ValueError, KeyError, TypeError) as error:
        sys.exit(f"TSH attachment: {error}")
