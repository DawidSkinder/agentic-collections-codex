#!/usr/bin/env python3
"""Include the native installation files in the original N2 scaffold preview."""
import json
import os
from pathlib import Path
import subprocess
import sys


def main(arguments):
    command = [sys.executable, "-B", str(Path(__file__).with_name("scaffold_upstream.py")), *arguments]
    if "--dry-run" not in arguments:
        os.execv(sys.executable, command)
    result = subprocess.run(command, stdout=subprocess.PIPE, text=True)
    listing, marker, summary = result.stdout.rpartition("\nCONTEXT_DIR=")
    if result.returncode or not marker:
        sys.stdout.write(result.stdout)
        return result.returncode
    context = Path(summary.splitlines()[0])
    sys.stdout.write(listing)
    print(f"\nAdditional setup outputs in {context} before the first local commit:")
    for name in ("AGENTS.md", ".agents/plugins/marketplace.json", ".codex/config.toml", ".claude/settings.json"):
        if (context / name).exists():
            disposition = "preserve existing instructions" if name == "AGENTS.md" else "validate or merge existing settings"
        else:
            disposition = "create"
        print(f"  {name} ({disposition})")
    policy = Path(__file__).resolve().parents[3] / "hooks/worker-roles.json"
    for role in sorted(json.loads(policy.read_text(encoding="utf-8"))):
        print(f"  .codex/agents/{role}.toml (when the company plugin is enabled)")
    print("  .git/tsh-codex/ (private package cache for offline installation; excluded from the commit)")
    print("  GUIDE.pdf (if a renderer is available)")
    sys.stdout.write(marker + summary)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
