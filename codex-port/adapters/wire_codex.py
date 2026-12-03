#!/usr/bin/env python3
"""Run the original knowledge-base wirer with a project-scoped Codex installer."""
import argparse
from contextlib import contextmanager, ExitStack
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import sys
import tempfile
import tomllib
from urllib.parse import urlsplit

import wire_repos as upstream

PACKAGE_NAME = "tsh-product-management"
COMPANY = PACKAGE_NAME + "@tsh-agentic-collections-codex"
PACKAGE = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(PACKAGE / "shared/codex"))
from plugin_roles import HOOK_PREFIX, LIFECYCLE_SCRIPTS, apply_roles, lifecycle_files, plan_roles, role_files, set_enabled

REMOTE_PACKAGE = "codex-port/build/plugins/" + PACKAGE_NAME
BUNDLED = ".agents/packages/" + PACKAGE_NAME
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


def portable_url(value):
    """Only store a Git locator that another machine can use without inline credentials."""
    if not value or any(c.isspace() or ord(c) < 32 for c in value) or any(c in value for c in ("?", "#", "\\")):
        return None
    if re.fullmatch(r"git@[A-Za-z0-9.-]+:[A-Za-z0-9_./~%-]+", value):
        return value
    parsed = urlsplit(value)
    if parsed.scheme not in {"https", "ssh"} or not parsed.hostname or not parsed.path.strip("/"):
        return None
    if parsed.password or (parsed.username and not (parsed.scheme == "ssh" and parsed.username == "git")):
        return None
    return value


def distribution_source(kb):
    explicit = os.environ.get("TSH_CODEX_DISTRIBUTION_URL")
    if explicit:
        if not portable_url(explicit):
            raise ValueError("TSH_CODEX_DISTRIBUTION_URL must be an HTTPS or SSH Git URL without embedded credentials")
        return {"source": "git-subdir", "url": explicit, "path": REMOTE_PACKAGE}
    # A previous installation already recorded the company source in this knowledge base.
    catalog = kb / CATALOG
    if catalog.exists():
        for entry in json.loads(text_at(catalog))["plugins"]:
            source = entry["source"]
            if (entry["name"] == PACKAGE_NAME and source.get("source") == "git-subdir"
                    and source.get("path") in {REMOTE_PACKAGE, BUNDLED} and portable_url(source.get("url"))):
                return source
    # In a distribution checkout the origin identifies its published fork. Installed plugin
    # caches are outside that checkout; their users can supply the same URL explicitly.
    for directory in (PACKAGE, Path.cwd()):
        rc, root, _ = upstream.git("rev-parse", "--show-toplevel", cwd=directory)
        if rc or not (Path(root) / REMOTE_PACKAGE / ".codex-plugin/plugin.json").is_file():
            continue
        rc, url, _ = upstream.git("config", "--get", "remote.origin.url", cwd=root)
        if not rc and portable_url(url):
            return {"source": "git-subdir", "url": url, "path": REMOTE_PACKAGE}
    return None


@contextmanager
def distribution_package(source):
    """Check the default branch contains the native company package before wiring it."""
    with tempfile.TemporaryDirectory() as temp:
        dest = Path(temp).resolve() / "distribution"
        code, _, _ = upstream.git("clone", "--quiet", "--depth=1", "--no-checkout",
                                  "--filter=blob:none", "--", source["url"], str(dest), timeout=90)
        if code:
            raise ValueError("Cannot read the Codex distribution repository with this user's Git credentials")
        package_path = source["path"]
        if package_path not in {REMOTE_PACKAGE, BUNDLED}:
            raise ValueError("Unknown company package location")
        code, _, _ = upstream.git("checkout", "HEAD", "--", package_path, cwd=dest)
        package = dest / package_path
        manifest = package / ".codex-plugin/plugin.json"
        if (code or manifest.resolve() != manifest or not manifest.is_file()
                or json.loads(manifest.read_text()).get("name") != PACKAGE_NAME):
            raise ValueError(f"The Git distribution must publish the native {REMOTE_PACKAGE} on its default branch")
        if {role.name for role in role_files(package)} != {role.name for role in role_files(PACKAGE)}:
            raise ValueError("The published worker list differs from the setup preview. Update the installer and review the current file list before wiring.")
        yield package



def install_offline(target):
    """Materialize only the files in the release inventory, atomically."""
    if target.resolve() != target:
        raise ValueError(f"Refusing a symlink in {target}")
    inventory = ".codex-plugin/offline-files.json"
    files = json.loads((PACKAGE / inventory).read_text())
    for name in (inventory, ".codex-plugin/plugin.json"):
        files[name] = hashlib.sha256((PACKAGE / name).read_bytes()).hexdigest()
    existing = target.exists()
    if existing:
        for path in target.rglob("*"):
            if path.is_symlink() or (path.is_file() and path.relative_to(target).as_posix() not in files):
                raise ValueError(f"Unexpected file in offline package: {path}")
    target.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=target.parent) as temp:
        dest = Path(temp) / "package"
        for name, checksum in files.items():
            source = PACKAGE / name
            if (not source.resolve().is_relative_to(PACKAGE) or source.resolve() != source
                    or Path(name).is_absolute() or ".." in Path(name).parts):
                raise ValueError(f"Invalid offline release path: {name}")
            check = target / name if existing else source
            if check.resolve() != check or not check.is_file() or hashlib.sha256(check.read_bytes()).hexdigest() != checksum:
                raise ValueError(f"Conflicting or incomplete offline package: {check}")
            if not existing:
                copy = dest / name
                copy.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(source, copy)
        if not existing:
            dest.rename(target)


def private_company_source(source):
    return (source.get("source") == "local" and re.fullmatch(
        r"\./\.git/tsh-codex/tsh-product-management/[a-zA-Z0-9+.\-]+", source.get("path", "")))


def catalog_entry(doc, name, source, *, replace_offline=False):
    matches = [p for p in doc["plugins"] if p["name"] == name]
    if not matches:
        doc["plugins"].append({"name": name, "source": source})
    elif len(matches) != 1:
        raise ValueError(f"Duplicate marketplace entry for {name}")
    elif matches[0]["source"] != source:
        old = matches[0]["source"]
        if replace_offline and private_company_source(old):
            matches[0]["source"] = source
        else:
            raise ValueError(f"A different source already supplies {name}; existing catalog preserved")


def plan(repo, kb, slug, url, mode, remote, resolve_package):
    market, plugin = slug + "-context", slug + "-shared"
    path = repo / CONFIG
    before = text_at(path)
    clean = owned_block(before, slug, "")
    prior_config, config = tomllib.loads(before), tomllib.loads(clean)
    blocks, changes = [], []
    catalog_path = (kb if mode == "local" else repo) / CATALOG
    prior_catalog = text_at(catalog_path)
    doc = json.loads(prior_catalog) if prior_catalog else {"name": market, "plugins": []}
    market = doc["name"]
    if not isinstance(market, str) or not re.fullmatch(r"[a-z0-9][a-z0-9-]*", market):
        raise ValueError(f"{catalog_path}: invalid marketplace name")
    company = f"{PACKAGE_NAME}@{market}"
    claude_mode = "settings.local.json" if mode == "local" else "settings.json"
    original_settings, err = upstream.read_json(repo / ".claude" / claude_mode)
    if err:
        raise ValueError(f"{repo}: {err}")
    choices = prior_config.get("plugins", {})
    # Once wired, the project package holds the enablement choice. The standalone
    # ID is masked in this project so a user's registered copy cannot load twice.
    bound_here = f"# TSH company package: {company}" in before.splitlines()
    enabled = choices.get(company, {}).get("enabled", True) is not False
    if not bound_here:
        enabled &= choices.get(COMPANY, {}).get("enabled", True) is not False
    enabled &= original_settings.get("enabledPlugins", {}).get(upstream.KNOWLEDGE_PLUGIN, True) is not False
    offline = None
    role_package = PACKAGE
    company_source = remote
    if mode == "local":
        existing = config.get("marketplaces", {}).get(market)
        if existing and (existing.get("source_type"), existing.get("source")) != ("local", str(kb)):
            raise ValueError(f"{path}: marketplace {market} already points elsewhere")
        if not existing:
            blocks.append(f'[marketplaces.{json.dumps(market)}]\nsource_type = "local"\nsource = {json.dumps(str(kb))}')
        local_company = next((p["source"] for p in doc["plugins"] if p["name"] == PACKAGE_NAME), None)
        if enabled and local_company:
            if private_company_source(local_company) or local_company == {"source": "local", "path": "./" + BUNDLED}:
                company_source = None
                role_package = kb / local_company["path"]
            elif (local_company.get("source") == "git-subdir" and local_company.get("path") in {REMOTE_PACKAGE, BUNDLED}
                  and portable_url(local_company.get("url"))):
                company_source = local_company
            else:
                raise ValueError("Unknown company package source in the knowledge-base catalog")
        if enabled and local_company is None:
            # An older or externally managed knowledge base has only its project package.
            # Its own repository is out of scope for a client-only attachment. The local
            # project can declare a second private marketplace without editing that KB.
            company = COMPANY
            cm = COMPANY.split("@")[1]
            if cm not in config.get("marketplaces", {}):
                rc, gitdir, msg = upstream.git("rev-parse", "--absolute-git-dir", cwd=repo)
                if rc:
                    raise ValueError(msg)
                private_market = Path(gitdir) / "tsh-codex/marketplace"
                blocks.append(f'[marketplaces.{json.dumps(cm)}]\nsource_type = "local"\nsource = {json.dumps(str(private_market))}')
                source = remote or {"source": "local", "path": "./package"}
                local_catalog = private_market / CATALOG
                data = {"name": cm, "plugins": [{"name": PACKAGE_NAME, "source": source}]}
                changes.append((local_catalog, text_at(local_catalog), json.dumps(data, indent=2) + "\n"))
                if not remote:
                    offline = private_market / "package"
    else:
        if mode == "commit":
            if not portable_url(url):
                raise ValueError("Team wiring needs a shareable knowledge-base Git URL without inline credentials or a machine-local path")
            catalog_entry(doc, plugin, {"source": "git-subdir", "url": url, "path": f"plugins/{plugin}"})
        if enabled:
            source = remote
            kb_catalog = kb / CATALOG
            bundled = {"source": "local", "path": "./" + BUNDLED}
            existing = next((p["source"] for p in json.loads(text_at(kb_catalog))["plugins"]
                             if p["name"] == PACKAGE_NAME), None) if kb_catalog.exists() else None
            if existing == bundled:
                role_package = kb / BUNDLED
                if not (role_package / ".codex-plugin/plugin.json").is_file():
                    raise ValueError("The knowledge base is missing its bundled company plugin")
                source = None
            if mode == "commit" and not source:
                if existing != bundled:
                    raise ValueError("Team wiring needs a published company package or a bundled knowledge-base release")
                source = {"source": "git-subdir", "url": url, "path": BUNDLED}
            company_source = source
            if not source and existing != bundled:
                offline = repo / BUNDLED
            catalog_entry(doc, PACKAGE_NAME, source or bundled, replace_offline=True)
        formatted = json.dumps(doc, ensure_ascii=False, indent=2) + "\n"
        if not prior_catalog or json.loads(prior_catalog) != doc:
            changes.append((catalog_path, prior_catalog, formatted))
    key = f"{plugin}@{market}"
    if company != COMPANY:
        blocks.append(f"# TSH company package: {company}")
        standalone = config.get("plugins", {}).get(COMPANY)
        if standalone is None:
            blocks.append(f'[plugins.{json.dumps(COMPANY)}]\nenabled = false')
        else:
            company_options = choices.get(company, {})
            if standalone.get("enabled", True) and any(
                company_options.get(k) != v for k, v in standalone.items() if k != "enabled"
            ):
                raise ValueError(f"{path}: review the standalone plugin's custom options for {company} before switching sources")
            clean = set_enabled(clean, COMPANY, False)
    for package, active in ((key, True), (company, enabled)):
        existing = config.get("plugins", {}).get(package)
        if existing is None:
            blocks.append(f'[plugins.{json.dumps(package)}]\nenabled = {str(active).lower()}')
        elif package == key and existing.get("enabled") is False:
            raise ValueError(f"{path}: {key} is explicitly disabled")
        elif package == company and existing.get("enabled", True) != active:
            raise ValueError(f"{path}: conflicting company plugin choices; existing settings preserved")
    if mode == "local" and enabled:
        command = json.dumps(HOOK_PREFIX + "local:" + PACKAGE_NAME)
        blocks.append('[[hooks.SessionStart]]\nmatcher = "startup|resume|clear"\n'
                      '[[hooks.SessionStart.hooks]]\ntype = "command"\ntimeout = 60\ncommand = ' + command)
    after = owned_block(clean, slug, "\n\n".join(blocks))
    tomllib.loads(after)
    if mode == "local" and before != after:
        if tracked(repo, CONFIG):
            raise ValueError(f"Client-local mode cannot change tracked {path}; Codex has no local config override")
        if clean.strip() and upstream.git("check-ignore", "-q", "--", CONFIG, cwd=repo)[0]:
            raise ValueError(f"{path} contains unrelated untracked settings; refusing to hide them from git")
    changes.append((path, before, after))
    if enabled and company_source:
        role_package = resolve_package(company_source)
    roles = plan_roles(repo, role_package, enabled)
    listener = lifecycle_files(repo, PACKAGE_NAME, local=mode == "local") if enabled else []
    if mode == "local":
        for path, _, _ in listener:
            if tracked(repo, str(path.relative_to(repo))):
                raise ValueError(f"Client-local mode cannot change or hide existing shared {path}")
        for role, _, _ in roles:
            if tracked(repo, str(role.relative_to(repo))):
                raise ValueError(f"Client-local mode cannot change tracked role {role.name}")
    if mode != "self":
        code, directory, err = upstream.git("rev-parse", "--git-path", "info/exclude", cwd=repo)
        if code:
            raise ValueError(f"{repo}: {err}")
        exclude = (repo / directory).resolve()
        prior = text_at(exclude)
        ignored = [CONFIG] if mode == "local" and not tracked(repo, CONFIG) else []
        if mode == "local":
            if enabled:
                ignored.extend(item for item in (".codex/tsh/" + s for s in LIFECYCLE_SCRIPTS) if not tracked(repo, item))
            ignored.extend(f".codex/agents/{r.name}" for r in role_files(role_package) if not tracked(repo, f".codex/agents/{r.name}"))
        ignore = "\n".join("/" + item for item in ignored)
        if owned_block(prior, slug, ignore) != prior:
            changes.insert(0, (exclude, None, ignore))
    return changes, roles + listener, offline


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
    with ExitStack() as stack:
        resolved = {}

        def resolve_package(source):
            url = (source["url"], source["path"])
            if url not in resolved:
                resolved[url] = stack.enter_context(distribution_package(source))
            return resolved[url]

        plans = {}

        def prepare_targets():
            remote = distribution_source(kb)
            for repo, mode in modes.items():
                plans[repo] = plan(repo, kb, args.slug, args.url, mode, remote, resolve_package)

        return wire_targets(args, modes, plans, prepare_targets)


def wire_targets(args, modes, plans, prepare_targets):
    def register(repo, _source, _plugin, _scope):
        try:
            changes, roles, offline = plans[repo]
            if offline:
                install_offline(offline)
            for path, before, after in changes:
                if before is None:
                    before = text_at(path)
                    after = owned_block(before, args.slug, after)
                write_if_changed(path, before, after)
            apply_roles(roles)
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
    return upstream.main(prepare_targets)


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
