#!/usr/bin/env python3
"""Verify the generated port and its local tool contracts without live services."""

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import tomllib
import unittest
from pathlib import Path
from urllib.parse import urlsplit

from build import UPSTREAM_REVISION

PORT = Path(__file__).resolve().parent
ROOT = PORT.parent
PACKAGES = PORT / "build/plugins"
MANAGEMENT = PACKAGES / "tsh-product-management"
UPSTREAM = ROOT / "plugins"
CONTEXT = MANAGEMENT / "skills/initializing-project-context/scripts"
PROTECTED = "<!-- tsh:project-context START -->\nsource: example-context\n<!-- tsh:project-context END -->"


def json_file(path):
    return json.loads(path.read_text(encoding="utf-8"))


def run(*command, **kwargs):
    env = dict(kwargs.pop("env", os.environ), PYTHONDONTWRITEBYTECODE="1")
    return subprocess.run(command, capture_output=True, text=True, env=env, **kwargs)


class PackageTests(unittest.TestCase):
    def test_exact_collection_inventory(self):
        upstream = json_file(ROOT / ".claude-plugin/marketplace.json")
        catalog = json_file(ROOT / ".agents/plugins/marketplace.json")
        self.assertEqual(
            [entry["name"] for entry in catalog["plugins"]],
            [entry["name"] for entry in upstream["plugins"]],
        )
        for entry in catalog["plugins"]:
            name = entry["name"]
            original = UPSTREAM / name
            package = ROOT / entry["source"]["path"]
            self.assertEqual(package, PACKAGES / name)
            manifest = json_file(package / ".codex-plugin/plugin.json")
            self.assertEqual(manifest["name"], name)
            upstream_version = json_file(original / ".claude-plugin/plugin.json")["version"]
            base, build = manifest["version"].split("+codex.")
            self.assertEqual(base, upstream_version)
            self.assertRegex(build, r"^[0-9a-f]{16}$")
            self.assertEqual((package / "LICENSE").read_bytes(), (ROOT / "LICENSE").read_bytes())
            expected = {path.parent.name for path in original.glob("skills/*/SKILL.md")}
            exported = {path.parent.name for filename in ("SKILL.md", "CONTRACT.md")
                        for path in package.glob(f"skills/*/{filename}")}
            self.assertEqual(exported, expected, name)
            for path in original.glob("skills/*/SKILL.md"):
                metadata = package / "skills" / path.parent.name / "agents/openai.yaml"
                data = path.read_text(encoding="utf-8").split("---", 2)[1]
                if "disable-model-invocation: true" in data:
                    self.assertIn("allow_implicit_invocation: false", metadata.read_text(encoding="utf-8"))
            for path in original.glob("agents/*.md"):
                role = f"{name}--{path.stem}"
                agent = PORT / "build/agents" / f"{role}.toml"
                config = tomllib.loads(agent.read_text(encoding="utf-8"))
                self.assertEqual(config["name"], role)
                self.assertTrue(config["developer_instructions"])
            if (original / ".mcp.json").exists():
                for server, config in json_file(original / ".mcp.json")["mcpServers"].items():
                    self.assertEqual(config, json_file(package / manifest["mcpServers"])["mcpServers"][server])

    def test_execution_after_selection_preserves_tsh_boundaries(self):
        engineering = PACKAGES / "tsh-product-engineering"
        capture = (engineering / "skills/capturing-ui-evidence/SKILL.md").read_text()
        self.assertIn("When a user asks directly about collecting UI evidence or a capture blocker", capture)
        self.assertNotIn("Apply it only when its owning workflow", capture)
        self.assertIn("Apply it only when its owning workflow",
                      (engineering / "skills/verifying-ui/CONTRACT.md").read_text())
        plan = (engineering / "skills/orchestrating-feature-implementation/SKILL.md").read_text()
        criteria = json_file(engineering / "hooks/routing-context.json")["hookSpecificOutput"]["additionalContext"]
        for source in (criteria, plan.split("---", 2)[1]):
            self.assertIn("genuinely trivial, with no design decision and no schema change", source)
        platform = PACKAGES / "tsh-platform-engineering"
        guidance = (platform / "shared/discovering-infrastructure-context.md").read_text()
        self.assertIn("explicitly declines in an interactive session", guidance)
        self.assertIn("managed containers", guidance)
        self.assertIn("planning proposal only", guidance)
        for skill in (platform / "skills").glob("*/SKILL.md"):
            self.assertIn("declined-answer branch", skill.read_text())
            self.assertIn("unavailable complete form leaves the dependent step pending", skill.read_text())

    def test_release_documents_keep_their_targets_in_an_isolated_package(self):
        links = re.compile(r"\]\(([^()\s]+)\)")
        for source in [*UPSTREAM.glob("*/README.md"), *UPSTREAM.glob("*/CHANGELOG.md")]:
            package = PACKAGES / source.parent.name
            document = package / source.name
            expected = []
            if source.name == "README.md":
                document = package / "UPSTREAM-README.md"
                expected.append("README.md")
            for link in links.findall(source.read_text(encoding="utf-8")):
                url = urlsplit(link)
                local = (package / url.path).resolve()
                if url.scheme or url.netloc or not url.path or (local.is_relative_to(package) and local.exists()):
                    expected.append(link)
                    continue
                target = (source.parent / url.path).resolve(strict=True)
                kind = "tree" if target.is_dir() else "blob"
                base = f"https://github.com/TheSoftwareHouse/agentic-collections/{kind}/{UPSTREAM_REVISION}"
                expected.append(link.replace(url.path, f"{base}/{target.relative_to(ROOT).as_posix()}", 1))
            with self.subTest(document=document.relative_to(PACKAGES)):
                self.assertEqual(links.findall(document.read_text(encoding="utf-8")), expected)

    def test_installed_guides_use_the_project_activation_path_and_valid_native_skill_links(self):
        for package in sorted(PACKAGES.iterdir()):
            with self.subTest(package=package.name):
                guide = (package / "README.md").read_text(encoding="utf-8")
                self.assertIn("codex plugin marketplace add .", guide)
                self.assertIn(f"codex-port/plugin.py enable {package.name} --project", guide)
                self.assertIn(f"codex-port/plugin.py sync {package.name} --project", guide)
                self.assertNotRegex(guide, r"/plugin (install|update|marketplace)|claude mcp add|/tsh-[a-z-]+:")
                self.assertIn("(UPSTREAM-README.md)", guide)
                for target in re.findall(r"\]\(([^()\s]+)\)", guide):
                    self.assertTrue((package / target).is_file(), target)
                visible = {p.parent.name for p in (UPSTREAM / package.name).glob("skills/*/SKILL.md")
                           if not re.search(r"^user-invocable: false$", p.read_text().split("---", 2)[1], re.M)}
                listed = set(re.findall(r"^- \[[^\]]+\]\(skills/([^/]+)/SKILL.md\)", guide, re.M))
                self.assertEqual(listed, visible)
                self.assertTrue(all(f"${package.name}:{name}" in guide for name in visible))
        core = (PACKAGES / "tsh-core/README.md").read_text()
        self.assertIn("codex mcp add figma-desktop --url", core)

    def test_root_codex_instructions_and_source_rules_are_discoverable(self):
        guide = (ROOT / "AGENTS.md").read_text(encoding="utf-8")
        self.assertNotIn("project_doc_fallback_filenames", tomllib.loads((ROOT / ".codex/config.toml").read_text()))
        for rule in (ROOT / ".claude/rules").glob("*.md"):
            self.assertIn(rule.relative_to(ROOT).as_posix(), guide)
        for link in re.findall(r"\]\(([^()\s]+)\)", guide):
            self.assertTrue((ROOT / link).is_file(), link)
        self.assertIn("$contributing-a-plugin-component", guide)
        self.assertIn("change-reviewer", guide)

    def test_jira_gate_and_helpers_keep_same_policy_implementation(self):
        source = UPSTREAM / "tsh-product-management"
        for path in ("hooks/guard-jira-write.mjs", "shared/write_worktree.py", "shared/sync_project_context.py"):
            self.assertEqual((source / path).read_bytes(), (MANAGEMENT / path).read_bytes())
        hooks = json_file(MANAGEMENT / "hooks/hooks.json")["hooks"]["PreToolUse"]
        self.assertEqual(hooks[1]["matcher"], "apply_patch")
        gate = hooks[0]["hooks"][0]
        self.assertEqual(gate["command"], 'node "$PLUGIN_ROOT/hooks/jira-pre-tool-use.mjs"')
        self.assertNotIn("args", gate)
        ledger = Path("skills/orchestrating-business-analysis/references/review-gates-and-ledger.md")
        rows = ("| 0 | intent-brief.md |", "| 1 | extracted-tasks.md |", "| 1.5 | quality-review.md |",
                "| 1.75 | .roadmap-proposal.md |", "| 2 | jira-tasks.md |")
        self.assertEqual(
            [line for line in (source / ledger).read_text().splitlines() if line.startswith(rows)],
            [line for line in (MANAGEMENT / ledger).read_text().splitlines() if line.startswith(rows)],
        )

    def test_knowledge_proposal_relays_upstream_decisions(self):
        fixture = UPSTREAM / "tsh-product-management/evals/knowledge-write-no-fallback-when-flow-fails/fixture.sh"
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            run("bash", fixture, cwd=root).check_returncode()
            kb = root / "acme-context"

            def compare(branch, expected):
                results = [run(sys.executable, MANAGEMENT / "shared" / subdir / "write_worktree.py",
                               "start", kb, branch, cwd=root) for subdir in ("", "codex")]
                original, native = results
                self.assertEqual((original.returncode, native.returncode), (expected, expected))
                self.assertEqual(original.stdout, native.stdout)
                self.assertTrue(native.stderr.startswith(original.stderr))
                self.assertEqual("TSH stop:" in native.stderr, expected == 1)

            compare("docs/example", 1)
            compare("BAD NAME", 2)
            run("git", "-C", kb, "remote", "remove", "origin").check_returncode()
            compare("docs/example", 3)
            remote = root / "remote.git"
            run("git", "clone", "-q", "--bare", kb, remote).check_returncode()
            run("git", "-C", kb, "remote", "add", "origin", remote).check_returncode()
            compare("docs/example", 0)

    def test_setup_preview_names_the_native_files_before_the_commit_decision(self):
        with tempfile.TemporaryDirectory() as scratch:
            root = Path(scratch)
            context = root / "preview/preview-context"
            env = dict(os.environ, HOME=scratch, TSH_CONTEXT_HOME=str(root / "registry"), TSH_CONTEXT_CLAUDE="")
            args = [sys.executable, CONTEXT / "scaffold.py", "--name", "Preview", "--slug", "preview",
                    "--owner-tbd", "--parent", root]
            preview = run(*args, "--dry-run", env=env)
            preview.check_returncode()
            self.assertFalse(context.exists())
            run(*args, env=env).check_returncode()
            run(sys.executable, MANAGEMENT / "shared/context-catalog.py", context, env=env).check_returncode()
            run(sys.executable, CONTEXT / "wire_codex.py", "--kb", context, "--slug", "preview", "--self",
                env=env).check_returncode()
            for name in ("AGENTS.md", ".agents/plugins/marketplace.json", ".codex/config.toml", ".claude/settings.json"):
                self.assertIn(name, preview.stdout)
                self.assertTrue((context / name).is_file(), name)
            workers = sorted((context / ".codex/agents").glob("tsh-product-management--*.toml"))
            self.assertEqual(len(workers), 7)
            for worker in workers:
                self.assertIn(worker.relative_to(context).as_posix(), preview.stdout)
            self.assertIn("GUIDE.pdf (if a renderer is available)", preview.stdout)

    def test_scaffold_generates_valid_codex_catalog(self):
        with tempfile.TemporaryDirectory() as scratch:
            path = Path(scratch)
            env = dict(os.environ, TSH_CONTEXT_HOME=str(path / "registry"), TSH_CONTEXT_CLAUDE="")
            result = run(sys.executable, CONTEXT / "scaffold.py", "--name", "Port Example",
                         "--slug", "port-example", "--owner-tbd", "--parent", path, env=env)
            self.assertEqual(result.returncode, 0, result.stderr)
            context = path / "port-example/port-example-context"
            original = context / ".claude-plugin/marketplace.json"
            before = original.read_bytes()
            bridge = MANAGEMENT / "shared/context-catalog.py"
            result = run(sys.executable, bridge, context)
            self.assertEqual(result.returncode, 0, result.stderr)
            native = context / ".agents/plugins/marketplace.json"
            data = json_file(native)
            self.assertEqual(data["name"], "port-example-context")
            self.assertEqual(data["plugins"][0]["source"]["path"], "./plugins/port-example-shared")
            self.assertEqual(original.read_bytes(), before)
            result = run(sys.executable, bridge, context, "--check")
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("`CLAUDE.md`", (context / "AGENTS.md").read_text(encoding="utf-8"))
            native.write_text('{"name": "another-catalog"}\n', encoding="utf-8")
            result = run(sys.executable, bridge, context)
            self.assertEqual(result.returncode, 2)
            self.assertEqual(json_file(native)["name"], "another-catalog")


class HookTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.project = Path(self.temp.name)
        self.file = self.project / "AGENTS.md"
        self.file.write_text(f"# Example\n\n{PROTECTED}\n\nOld line\n", encoding="utf-8")

    def decision(self, patch, tool="apply_patch"):
        event = json.dumps({
            "hook_event_name": "PreToolUse", "cwd": str(self.project),
            "tool_name": tool, "tool_input": {"command": patch},
        })
        result = run("node", MANAGEMENT / "hooks/guard-project-context.mjs", input=event)
        self.assertEqual(result.returncode, 0, result.stderr)
        return json.loads(result.stdout)["hookSpecificOutput"]["permissionDecision"] if result.stdout else None

    def test_hunk_outside_fence_is_allowed(self):
        patch = "*** Begin Patch\n*** Update File: AGENTS.md\n@@\n-Old line\n+New line\n*** End Patch"
        before = self.file.read_bytes()
        self.assertIsNone(self.decision(patch))
        self.assertEqual(self.file.read_bytes(), before)

    def test_crlf_ordinary_edit_matches_native_patch(self):
        before = (PROTECTED + "\nOld line\n").replace("\n", "\r\n").encode()
        self.file.write_bytes(before)
        patch = "*** Begin Patch\n*** Update File: AGENTS.md\n@@\n-Old line\n+New line\n*** End Patch"
        self.assertIsNone(self.decision(patch))
        if shutil.which("apply_patch"):
            applied = run("apply_patch", patch, cwd=self.project)
            self.assertEqual(applied.returncode, 0, applied.stderr)
            self.assertEqual(self.file.read_bytes(), before.replace(b"Old line", b"New line"))

    def test_fence_change_is_denied(self):
        patch = (
            "*** Begin Patch\n*** Update File: AGENTS.md\n@@\n"
            "-source: example-context\n+source: other-context\n*** End Patch"
        )
        self.assertEqual(self.decision(patch), "deny")
        self.assertIsNone(self.decision(patch, tool="Bash"))

    def test_linked_context_targets_are_checked_in_multi_file_patch(self):
        nested = self.project / "package"
        nested.mkdir()
        (nested / "AGENTS.override.md").write_text(PROTECTED + "\n", encoding="utf-8")
        patch = (
            "*** Begin Patch\n*** Add File: unrelated.md\n+notes\n"
            "*** Delete File: package/AGENTS.override.md\n*** End Patch"
        )
        self.assertEqual(self.decision(patch), "deny")
        self.assertIsNone(self.decision(patch.replace("package/AGENTS.override.md", "notes.md")))

    def test_rename_or_unverifiable_hunk_is_denied_for_a_protected_target(self):
        for patch in ("*** Move to: MOVED.md", "@@\n-No such line\n+New line"):
            with self.subTest(patch=patch):
                self.assertEqual(self.decision(
                    f"*** Begin Patch\n*** Update File: AGENTS.md\n{patch}\n*** End Patch"
                ), "deny")

    def test_regular_context_files_and_new_files_are_unaffected(self):
        self.file.write_text("# Ordinary instructions\n", encoding="utf-8")
        self.assertIsNone(self.decision("*** Begin Patch\n*** Delete File: AGENTS.md\n*** End Patch"))
        self.assertIsNone(self.decision("*** Begin Patch\n*** Add File: AGENTS.override.md\n+New\n*** End Patch"))

    def test_startup_routes_only_a_wired_repository(self):
        run("git", "init", "-q", self.project).check_returncode()
        script = MANAGEMENT / "hooks/load-project-context.mjs"
        event = json.dumps({"hook_event_name": "SessionStart", "cwd": str(self.project), "source": "startup"})
        first = run("node", script, input=event)
        self.assertEqual(first.returncode, 0, first.stderr)
        self.assertEqual(first.stdout, "")
        claude = self.project / ".claude"
        claude.mkdir()
        (claude / "settings.local.json").write_text(json.dumps({
            "extraKnownMarketplaces": {"example-context": {"source": {"source": "directory", "path": "/example"}}},
        }), encoding="utf-8")
        (self.project / "CLAUDE.local.md").write_text(PROTECTED + "\n", encoding="utf-8")
        second = run("node", script, input=event)
        self.assertEqual(second.returncode, 0, second.stderr)
        context = json.loads(second.stdout)["hookSpecificOutput"]["additionalContext"]
        self.assertIn("CLAUDE.local.md", context)
        self.assertIn("$tsh-product-management:navigating-project-context", context)

    def test_collection_review_gate_keeps_the_upstream_marker_contract(self):
        project = self.project
        configuration = ["git", "-c", "core.hooksPath=/dev/null", "-c", "user.name=Test", "-c", "user.email=test@example.com"]
        run(*configuration, "init", "-q", "-b", "main", project).check_returncode()
        run(*configuration, "commit", "-q", "--allow-empty", "-m", "root", cwd=project).check_returncode()
        run(*configuration, "update-ref", "refs/remotes/origin/main", "main", cwd=project).check_returncode()
        run(*configuration, "switch", "-q", "-c", "port-review", cwd=project).check_returncode()
        path = project / "codex-port/example.md"
        path.parent.mkdir()
        path.write_text("# Port example\n", encoding="utf-8")
        run(*configuration, "add", "codex-port/example.md", cwd=project).check_returncode()
        run(*configuration, "commit", "-q", "-m", "change port", cwd=project).check_returncode()
        command = [sys.executable, "-B", PORT / "adapters/change-review.py"]
        event = json.dumps({"cwd": str(project), "tool_input": {"command": "gh pr create"}})
        first = run(*command, input=event)
        self.assertEqual(first.returncode, 2, first.stderr)
        self.assertIn("No change review recorded", first.stderr)
        marker = project / ".git/change-review/port-review"
        marker.parent.mkdir()
        marker.write_text("test-only\n", encoding="utf-8")
        self.assertEqual(run(*command, input=event).returncode, 0)


if __name__ == "__main__":
    unittest.main()
