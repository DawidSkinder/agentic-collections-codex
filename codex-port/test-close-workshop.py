"""Regression cases for Codex's local publication of a verified TSH workshop."""

import contextlib
import io
import importlib.util
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

SRC = Path(__file__).parent / "adapters/close_workshop.py"
spec = importlib.util.spec_from_file_location("close_workshop", SRC)
archive = importlib.util.module_from_spec(spec)
spec.loader.exec_module(archive)


class CloseoutTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.live = self.root / "specifications/workshop"
        self.project = self.root / "specifications/projects/product"
        self.dest = self.project / "sessions/2026-12-03-workshop"
        self.live.mkdir(parents=True)
        self.project.mkdir(parents=True)
        (self.live / ".gates.md").write_text(
            "| 2 | jira-tasks.md | approved | 2026-12-03 — project TEST |\n"
        )
        (self.live / "jira-tasks.md").write_text("### One\n**Jira Key**: TEST-2\n")
        (self.live / "raw notes.md").write_text("original\n")
        (self.live / "intent-brief.md").write_bytes(
            b"[raw](<raw notes.md>)\r\n[issue](jira-tasks.md)\r\n"
            b"`[raw](raw.md)`\r\n```md\r\n[raw](raw.md)\r\n```\r\n"
            b'[r]: <raw notes.md> "Original"\r\n'
        )
        self.roadmap = self.project / "roadmap.md"
        self.roadmap.write_text("[brief](../../workshop/intent-brief.md#scope)\n")
        self.base = self.project / "task-baseline.md"
        self.base.write_text(
            "| TEST-1 | previous |\n## Session Archive Index\n| older-session | Initial |\n"
        )
        self.draft = self.live / archive.DRAFT
        self.draft.write_text(
            self.base.read_text()
            + "| TEST-2 | new |\n| 2026-12-03-workshop | updates |\n"
        )

    def close(self):
        return archive.close(self.root, "workshop", "product", "2026-12-03")

    def test_first_attempt(self):
        expected = self.draft.read_bytes()
        brief = self.live / "intent-brief.md"
        brief.chmod(0o600)
        self.base.chmod(0o600)
        self.assertEqual(self.close(), self.dest)
        self.assertEqual((self.dest / brief.name).stat().st_mode & 0o777, 0o600)
        self.assertEqual(self.base.stat().st_mode & 0o777, 0o600)
        self.assertEqual(self.base.read_bytes(), expected)
        self.assertEqual({p.name for p in self.live.iterdir()}, {"raw notes.md"})
        self.assertEqual(
            {p.name for p in self.dest.iterdir()},
            {".gates.md", "intent-brief.md", "jira-tasks.md"},
        )
        self.assertIn(
            "sessions/2026-12-03-workshop/intent-brief.md#scope",
            self.roadmap.read_text(),
        )
        text = (self.dest / "intent-brief.md").read_bytes()
        self.assertIn(b"../../../../workshop/raw%20notes.md", text)
        self.assertIn(b"[issue](jira-tasks.md)\r\n", text)
        self.assertIn(b"`[raw](raw.md)`\r\n```md\r\n[raw](raw.md)\r\n```", text)
        self.assertIn(b'[r]: <../../../../workshop/raw%20notes.md> "Original"', text)

    def test_pending_gate_and_incomplete_baseline_leave_live_workshop_intact(self):
        ledger = self.live / ".gates.md"
        approved = ledger.read_text()
        ledger.write_text(approved.replace("approved", "pending"))
        with self.assertRaisesRegex(ValueError, "Gate 2"):
            self.close()
        ledger.write_text(approved)
        self.draft.write_text(self.draft.read_text().replace("TEST-1", "TEST-99"))
        with self.assertRaisesRegex(ValueError, "TEST-1"):
            self.close()
        self.assertTrue(ledger.exists())
        self.assertFalse(self.dest.exists())

    def test_interruption_resumes_without_renewing_gate_or_overwriting_changes(self):
        original = self.base.read_bytes()
        expected = self.draft.read_bytes()
        replace = archive.os.replace

        def interrupt(source, target):
            if target == self.base:
                raise OSError("fixture failure before publishing baseline")
            replace(source, target)

        with patch.object(archive.os, "replace", interrupt), self.assertRaises(OSError):
            self.close()
        self.assertFalse((self.live / ".gates.md").exists())
        self.assertTrue((self.dest / ".gates.md").exists())
        self.assertEqual(self.base.read_bytes(), original)
        self.base.write_text("Concurrent editor\n")
        with self.assertRaisesRegex(ValueError, "Concurrent edit"):
            self.close()
        self.assertEqual(self.base.read_text(), "Concurrent editor\n")
        self.base.write_bytes(original)
        self.close()
        self.assertEqual(self.base.read_bytes(), expected)
        self.assertFalse((self.project / ".tsh-closeout-pending").exists())

    def test_upstream_gate_spelling_and_moved_directory_link(self):
        ledger = self.live / ".gates.md"
        ledger.write_text("| 2.0 | jira-tasks.md | **not approved** | project TEST |\n")
        with self.assertRaisesRegex(ValueError, "Gate 2"):
            self.close()
        ledger.write_text("| 2.0 | jira-tasks.md | **Approved** | project TEST |\n")
        (self.live / "raw notes.md").unlink()
        (self.live / "intent-brief.md").write_text("Scope\n")
        self.roadmap.write_text("[workshop](../../workshop/)\n")
        self.close()
        self.assertFalse(self.live.exists())
        self.assertEqual(
            self.roadmap.read_text(), "[workshop](sessions/2026-12-03-workshop/)\n"
        )

    def test_collision_and_symlink_are_refused(self):
        path = self.live / "quality-review.md"
        path.symlink_to(self.base)
        with self.assertRaisesRegex(ValueError, "symlink"):
            self.close()
        path.unlink()
        self.dest.mkdir(parents=True)
        with self.assertRaisesRegex(ValueError, "already exists"):
            self.close()
        self.assertTrue((self.live / ".gates.md").exists())

    def test_protected_jira_blocks_remain_verbatim(self):
        locked = "### 🔒 Closed\n**Jira Key**: TEST-1\n[raw](<raw notes.md>)\n"
        status = "### Old task\n**Status**: PO APPROVE\n[raw](<raw notes.md>)\n"
        jira = self.live / "jira-tasks.md"
        jira.write_text(locked + status + jira.read_text() + "[raw](<raw notes.md>)\n")
        report = io.StringIO()
        with contextlib.redirect_stdout(report):
            self.close()
        diagnostics = report.getvalue().splitlines()
        self.assertEqual(len(diagnostics), 2)
        for heading, warning in zip((locked.splitlines()[0], status.splitlines()[0]), diagnostics):
            self.assertIn(heading, warning)
            self.assertIn("<raw notes.md>", warning)
            retained = warning.split("Original target from archive: ")[1].replace("%20", " ")
            self.assertEqual((self.dest / retained).resolve(), self.live / "raw notes.md")
            self.assertTrue((self.dest / retained).is_file())
        result = (self.dest / jira.name).read_text()
        self.assertTrue(result.startswith(locked + status))
        self.assertIn("../../../../workshop/raw%20notes.md", result)

    def test_transaction_rejects_another_workshop(self):
        state = self.project / ".tsh-closeout-pending"
        archive.prepare(self.root, self.live, self.project, self.dest, state)
        with self.assertRaisesRegex(ValueError, "Another workshop"):
            archive.close(self.root, "second", "product", "2026-12-03")
        self.assertTrue((self.live / ".gates.md").exists())
        self.close()


if __name__ == "__main__":
    unittest.main()
