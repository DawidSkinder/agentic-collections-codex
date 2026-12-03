"""Use TSH's Git commands; identify a legacy machine-local catalog before publication."""
import json
from pathlib import Path
import sys
import tomllib

import context_repo_upstream as upstream


def run(args):
    if len(args) >= 2 and args[0] in {"remote", "first-push"}:
        kb = Path(args[1]).resolve()
        if upstream.own_repo(kb):
            status, catalog, _ = upstream.git(kb, "show", "HEAD:.agents/plugins/marketplace.json")
            if status and (kb / ".codex/config.toml").exists():
                return upstream.fail(2, "Missing committed Codex catalog. Review and commit self wiring before publication.")
            if not status:
                document = json.loads(catalog)
                status, config, _ = upstream.git(kb, "show", "HEAD:.codex/config.toml")
                key = "tsh-product-management@" + document["name"]
                settings = {} if status else tomllib.loads(config).get("plugins", {})
                if key not in settings:
                    return upstream.fail(2, "Missing committed Codex activation records. Review and commit self wiring before publication.")
                if settings[key].get("enabled") is False:
                    return upstream.main()
                for entry in document["plugins"]:
                    if entry["name"] == "tsh-product-management" and entry["source"].get("path", "").startswith("./.git/"):
                        return upstream.fail(2, "This older scaffold references a private Git cache. Re-run self wiring and review and commit the portable catalog and package separately before first publication.")
    return upstream.main()


if __name__ == "__main__":
    try:
        sys.exit(run(sys.argv[1:]))
    except (OSError, ValueError, KeyError, TypeError) as error:
        sys.exit(f"TSH publication: {error}")
