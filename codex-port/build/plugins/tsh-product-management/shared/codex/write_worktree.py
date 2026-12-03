"""Relay TSH's write-worktree result to the Codex caller at its decision point."""

import subprocess
import sys
from pathlib import Path

if __name__ == "__main__":
    helper = Path(__file__).resolve().parents[1] / "write_worktree.py"
    result = subprocess.run([sys.executable, str(helper), *sys.argv[1:]], check=False)
    if sys.argv[1:2] == ["start"] and result.returncode == 1:
        print(
            "TSH stop: report the diagnostic above to the person now. End this request "
            "without further tool calls, including read-only diagnostics. The helper "
            "has already checked the remote.",
            file=sys.stderr,
        )
    sys.exit(result.returncode)
