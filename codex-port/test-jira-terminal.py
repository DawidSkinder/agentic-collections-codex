"""Drive the installed Jira confirmation hook through an actual controlling terminal."""

import json
import os
from pathlib import Path
import pty
import re
import select
import subprocess
import tempfile
import time
import unittest

ADAPTER = Path(__file__).resolve().parent / "build/plugins/tsh-product-management/hooks/jira-pre-tool-use.mjs"


@unittest.skipUnless(os.name == "posix", "POSIX controlling terminal")
class TerminalConsentTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        workshop = self.root / "specifications/workshop"
        workshop.mkdir(parents=True)
        (workshop / "jira-tasks.md").write_text("# Draft\n")
        self.request = json.dumps({"cwd": str(self.root), "tool_name": "mcp__atlassian__unknown",
                                   "tool_input": {"issueIdOrKey": "ACME-5"}})
        self.env = dict(os.environ, SSH_CONNECTION="local-fixture")

    def tearDown(self):
        self.temp.cleanup()

    def run_in_terminal(self, answer):
        # Hook stdin belongs to Codex, while /dev/tty is the person's terminal.
        event = self.root / "event"
        event.write_text(self.request)
        result = self.root / "response"
        pid, master = pty.fork()
        if pid == 0:
            with event.open() as src, result.open("w") as dst:
                os.dup2(src.fileno(), 0)
                os.dup2(dst.fileno(), 1)
            os.execvpe("node", ["node", str(ADAPTER)], self.env)
        display = b""
        deadline = time.monotonic() + 10
        waited = False
        try:
            while time.monotonic() < deadline:
                if select.select([master], [], [], 0.1)[0]:
                    try:
                        data = os.read(master, 8192)
                    except OSError:
                        break
                    if not data:
                        break
                    display += data
                    match = re.search(rb"Type (Allow [a-f0-9]{6}) to allow", display)
                    if match and answer is not None:
                        os.write(master, (match.group(1) if answer else b"") + b"\n")
                        answer = None
                if os.waitpid(pid, os.WNOHANG)[0]:
                    waited = True
                    break
            self.assertIn(b"ACME-5", display)
            self.assertIn(b"mcp__atlassian__unknown", display)
            self.assertLess(time.monotonic(), deadline)
        finally:
            os.close(master)
            if not waited:
                os.waitpid(pid, 0)
        return result.read_text()

    def test_explicit_one_use_terminal_answer_and_refusal(self):
        self.assertEqual(self.run_in_terminal(True), "")
        denial = json.loads(self.run_in_terminal(False))
        self.assertEqual(denial["hookSpecificOutput"]["permissionDecision"], "deny")

    def test_detached_session_cannot_approve(self):
        p = subprocess.run(["node", ADAPTER], input=self.request, text=True, capture_output=True,
                           env=self.env, start_new_session=True, timeout=5, check=True)
        self.assertEqual(json.loads(p.stdout)["hookSpecificOutput"]["permissionDecision"], "deny")


if __name__ == "__main__":
    unittest.main()
