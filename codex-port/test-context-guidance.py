"""Verify native context paths, the preserved TSH procedures and engineering worker preloads."""

import argparse
import json
import os
import re
import subprocess
import sys
import tempfile
import tomllib
import unittest
from pathlib import Path

PORT = Path(__file__).resolve().parent
ROOT = PORT.parent
PACKAGES = PORT / "build/plugins"
CORE_SKILLS = PACKAGES / "tsh-core/skills"


class GuidanceTests(unittest.TestCase):
    def test_core_procedures_keep_the_upstream_steps_and_rules(self):
        for name in ("init", "managing-claude-context"):
            with self.subTest(skill=name):
                original = (ROOT / "plugins/tsh-core/skills" / name / "SKILL.md").read_text()
                installed = (CORE_SKILLS / name / "SKILL.md").read_text()
                for pattern in (r"^\*\*Step (\d+) —", r"^\| (MUST|NEVER) \|", r"^- \[ \]"):
                    self.assertEqual(re.findall(pattern, original, re.M), re.findall(pattern, installed, re.M))
                for target in re.findall(r"\]\((\.[^ )]+)\)", installed):
                    self.assertTrue((CORE_SKILLS / name / target).is_file(), target)
                self.assertIn("codex debug prompt-input", installed)
                self.assertIn("AGENTS.override.md", installed)
                self.assertIn("Obtain authorization", installed)
        self.assertIn("proposal for human review", (CORE_SKILLS / "init/SKILL.md").read_text())

    def test_native_reference_locations_and_scoped_rule_guidance(self):
        guides = CORE_SKILLS / "managing-claude-context/references"
        source = ROOT / "plugins/tsh-core/skills/managing-claude-context/references"
        self.assertEqual({p.name for p in guides.glob("*.md")}, {p.name for p in source.glob("*.md")})
        documents = [*guides.glob("*.md"), CORE_SKILLS / "init/references/wiring-tsh-core-skills.md"]
        for page in documents:
            text = page.read_text()
            with self.subTest(page=page.name):
                for invalid in ("~/.claude/AGENTS.md", ".claude/AGENTS.md", "@AGENTS.md",
                                "`/context`", "`/doctor`", "`/import`", "claudeMdExcludes"):
                    self.assertNotIn(invalid, text)
                for target in re.findall(r"\]\((\.[^ )]+)\)", text):
                    self.assertTrue((page.parent / target).is_file(), target)
        writing = (guides / "writing-claude-md.md").read_text()
        self.assertIn("$CODEX_HOME/AGENTS.md", writing)
        self.assertIn("~/.codex/AGENTS.md", writing)
        self.assertIn("project_doc_fallback_filenames", writing)
        scoped = (guides / "writing-path-scoped-rules.md").read_text()
        self.assertIn("read `.claude/rules/api.md` first", scoped)
        self.assertIn("unrelated path", scoped)

    def test_discovery_reaches_engineering_skills_and_installed_worker_preloads(self):
        discovery = PACKAGES / "tsh-product-engineering/skills/discovering-technical-context/SKILL.md"
        self.assertIn("the root `AGENTS.md`", discovery.read_text())
        self.assertIn("AGENTS.override.md", discovery.read_text())
        for role in ("tsh-product-engineering--software-engineer", "tsh-product-engineering--code-reviewer",
                     "tsh-product-engineering--security-auditor", "tsh-product-engineering--ui-engineer",
                     "tsh-stack-php--php-code-reviewer", "change-reviewer"):
            with self.subTest(role=role):
                target = ROOT / ".codex/agents" / (role + ".toml")
                instructions = tomllib.loads(target.read_text())["developer_instructions"]
                self.assertIn("AGENTS.override.md", instructions)
                if "--" in role:
                    cached = PACKAGES / role.split("--")[0] / "shared/codex/roles" / target.name
                    self.assertEqual(tomllib.loads(cached.read_text()), tomllib.loads(target.read_text()))
        checks = (PACKAGES / "tsh-product-engineering/skills/capturing-project-checks/SKILL.md").read_text()
        self.assertIn("CLAUDE.local.md", checks)
        self.assertIn(".claude/settings.local.json", checks)
        self.assertIn("tracked file", checks)


class NativeDiscoveryTests(unittest.TestCase):
    def test_rendered_personal_root_override_nested_and_fallback_files(self):
        with tempfile.TemporaryDirectory() as scratch:
            work = Path(scratch).resolve()
            project = work / "repo"
            nested = project / "package"
            nested.mkdir(parents=True)
            profile = work / "profile"
            profile.mkdir()
            env = {"HOME": str(work), "CODEX_HOME": str(profile), "PATH": os.environ["PATH"]}

            def run(args, cwd=project):
                return subprocess.check_output(args, cwd=cwd, env=env, text=True, timeout=60)

            run(["git", "init", "-q"])
            catalog = profile / "models.json"
            catalog.write_text(run(["codex", "debug", "models", "--bundled"]))
            (profile / "config.toml").write_text(
                "model_catalog_json=" + json.dumps(str(catalog)) + '\n[features]\napps=false\nremote_plugin=false\n'
                + '[projects.'+json.dumps(str(project)) + ']\ntrust_level="trusted"\n'
            )
            (project / ".codex").mkdir()
            (project / ".codex/config.toml").write_text('project_doc_fallback_filenames=["CLAUDE.md"]\n')
            (profile / "AGENTS.md").write_text("personal-policy-fixture\n")
            (project / "CLAUDE.md").write_text("upstream-fallback-fixture\n")
            (project / "AGENTS.md").write_text("native-root-fixture\n")
            (nested / "AGENTS.md").write_text("package-policy-fixture\n")

            def prompt(cwd):
                return run(["codex", "debug", "prompt-input"], cwd)

            root = prompt(project)
            self.assertIn("personal-policy-fixture", root)
            self.assertIn("native-root-fixture", root)
            self.assertNotIn("upstream-fallback-fixture", root)
            self.assertNotIn("package-policy-fixture", root)
            self.assertIn("package-policy-fixture", prompt(nested))
            override = nested / "AGENTS.override.md"
            override.write_text("package-override-fixture\n")
            scoped = prompt(nested)
            self.assertIn("native-root-fixture", scoped)
            self.assertIn("package-override-fixture", scoped)
            self.assertNotIn("package-policy-fixture", scoped)
            (project / "AGENTS.md").unlink()
            self.assertIn("upstream-fallback-fixture", prompt(project))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--native", action="store_true", help="also test discovery with the installed Codex CLI")
    args = parser.parse_args()
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(GuidanceTests)
    if args.native:
        suite.addTests(unittest.defaultTestLoader.loadTestsFromTestCase(NativeDiscoveryTests))
    sys.exit(not unittest.TextTestRunner().run(suite).wasSuccessful())
