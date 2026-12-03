"""Codex registrations used by TSH's one-name, one-project checks."""
import json
from pathlib import Path
import subprocess


def read_catalog(root):
    try:
        catalog = json.loads((root / ".agents/plugins/marketplace.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return catalog if isinstance(catalog, dict) else {}


def project_source(catalog, name, kind, where):
    # A team's consumer repository can host the marketplace while its shared
    # package lives in the knowledge base. The latter identifies the project.
    shared = name.removesuffix("-context") + "-shared"
    plugins = catalog.get("plugins")
    if catalog.get("name") == name and isinstance(plugins, list):
        for plugin in plugins:
            if not isinstance(plugin, dict) or plugin.get("name") != shared:
                continue
            package = plugin.get("source")
            if (isinstance(package, dict) and package.get("source") == "git-subdir"
                    and package.get("path") == f"plugins/{shared}"
                    and isinstance(package.get("url"), str) and package["url"]):
                return "git", package["url"]
    return kind, where


def configured_sources(name, cwd):
    try:
        result = subprocess.run(
            ["codex", "plugin", "marketplace", "list", "--json"], cwd=cwd,
            capture_output=True, text=True, timeout=15, check=True,
        )
        inventory = json.loads(result.stdout)
    except (OSError, ValueError, subprocess.SubprocessError):
        # TSH treats the host inventory as best effort. Registry and clone
        # checks in the locator still apply when the CLI cannot answer.
        return
    entries = inventory.get("marketplaces") if isinstance(inventory, dict) else None
    if not isinstance(entries, list):
        return
    for entry in entries:
        if not isinstance(entry, dict) or entry.get("name") != name:
            continue
        root = entry.get("root")
        catalog = read_catalog(Path(root)) if isinstance(root, str) and root else {}
        source = entry.get("marketplaceSource")
        if isinstance(source, dict):
            kind, where = source.get("sourceType"), source.get("source")
            if kind in ("local", "git") and isinstance(where, str) and where:
                yield project_source(catalog, name, kind, where)
        elif catalog.get("name") == name:
            yield project_source(catalog, name, "local", root)


def native_conflicts(slug, scopes, *, target=None, url="", git, same_url):
    name = f"{slug}-context"
    cwd = Path.cwd()
    # Read the profile-wide registrations even when project settings shadow
    # them. Query each requested repository, including targets outside cwd.
    scopes = {cwd, *(Path(p).resolve() for p in scopes)}
    scoped_dirs = set()
    for path in scopes:
        while not path.is_dir() and path != path.parent:
            path = path.parent
        scoped_dirs.add(path)
    sources = set(configured_sources(name, cwd.anchor))
    for folder in scoped_dirs:
        sources.update(configured_sources(name, folder))
        # The CLI lists configured sources. The app-server also discovers a
        # repository's .agents catalog, which the CLI list omits.
        status, top, _ = git("rev-parse", "--show-toplevel", cwd=folder)
        if not status and top:
            catalog = read_catalog(Path(top))
            if catalog.get("name") == name:
                sources.add(project_source(catalog, name, "local", top))

    def remote(path):
        # Compare the declared origin and let Git expand transport aliases
        # symmetrically below, including url.*.insteadOf (no network access).
        return git("config", "--get", "remote.origin.url", cwd=path)[1]

    def equivalent(left, right):
        if not left or not right:
            return False
        if same_url(left, right):
            return True
        left = git("ls-remote", "--get-url", "--", left)[1]
        right = git("ls-remote", "--get-url", "--", right)[1]
        return same_url(left, right)

    expected = remote(target) if target and target.is_dir() else url
    found = []
    for kind, where in sorted(sources):
        if kind == "local":
            path = Path(where).expanduser().resolve()
            if not path.is_dir() or path == target:
                continue
            theirs = remote(path)
        else:
            theirs = where
        # Scaffolding reserves any occupied name, including an offline clone.
        # Looking up an existing URL requires positive evidence of a mismatch.
        if (target is not None or theirs) and not equivalent(theirs, expected):
            found.append(f"Codex marketplace {name}: {where}")
    return found
