#!/usr/bin/env python3
"""Verify TSH worker contracts against the generated, portable Codex roles."""

import importlib.util
import json
import re
import sys
import tomllib
import unittest
from pathlib import Path


PORT = Path(__file__).resolve().parent
ROOT = PORT.parent
spec = importlib.util.spec_from_file_location("worker_policy", PORT / "adapters/worker-policy.py")
policy = importlib.util.module_from_spec(spec)
spec.loader.exec_module(policy)
sys.path.insert(0, str(PORT))
import build


class Workers(unittest.TestCase):
    def test_exact_preload_content_order_and_tool_contracts(self):
        count = preloaded = 0
        for source in sorted((ROOT / "plugins").glob("*/agents/*.md")):
            plugin = source.parents[1].name
            package = PORT / "build/plugins" / plugin
            role = f"{plugin}--{source.stem}"
            cfg = tomllib.loads((PORT / "build/agents" / f"{role}.toml").read_text())
            self.assertIn('fork_turns="none"', cfg["description"])
            head, _ = build.split_markdown(source.read_text())
            instructions = cfg["developer_instructions"]
            names = re.findall(r"^  - ([a-z0-9-]+)$", head, re.M)
            for name in names:
                directory = package / "skills" / name
                skill = directory / "CONTRACT.md"
                if not skill.is_file():
                    skill = directory / "SKILL.md"
                full_procedure = skill.read_text()
                if full_procedure.startswith("---\n"):
                    _, full_procedure = build.split_markdown(full_procedure)
                _, instructions = instructions.split(f"## Preloaded skill ${plugin}:{name}", 1)
                self.assertIn(full_procedure.strip(), instructions)
            preloaded += bool(names)
            count += 1
            allow = build.heading_value(head, "tools")
            deny = build.heading_value(head, "disallowedTools")
            if allow or deny:
                policies = json.loads((package / "hooks/worker-roles.json").read_text())
                self.assertEqual(policies[role], {
                    "allow": allow.split(", ") if allow else [], "deny": deny.split(", ") if deny else [],
                })
        self.assertEqual((count, preloaded), (18, 16))

    def test_scoped_permissions_and_parent(self):
        pm = "tsh-product-management"
        roles = json.loads((PORT / "build/plugins" / pm / "hooks/worker-roles.json").read_text())
        actor = f"{pm}--discovery-analyst"
        def result(tool, args=None, who=actor):
            return policy.denial({"agent_type": who, "tool_name": tool, "tool_input": args or {}}, roles)
        for name in ("mcp__figma__get_design_context", "mcp__atlassian__getJiraIssue",
                     "apply_patch", "request_user_input", "web_search"):
            self.assertIsNotNone(result(name))
            self.assertIsNone(result(name, who=None))
        self.assertIsNone(result("web_search", who=f"{pm}--backlog-quality-reviewer"))
        for command in ("cat 'workshop notes.md'", "rg --files -g '*.md'", "rg -n 'A|B' -- notes",
                        "pdftotext -f 1 -l 4 'workshop.pdf' -", "head -n 25 notes"):
            self.assertIsNone(result("Bash", {"command": command}), command)
        for command in ("printf hello", "pdftotext notes.pdf notes.txt", "cat notes > output",
                        "cat notes && ls"):
            self.assertIsNotNone(result("Bash", {"command": command}), command)

    def test_reviewer_retains_shell_evidence_tools(self):
        role = "tsh-product-engineering--ui-capture-worker"
        policies = json.loads((PORT / "build/plugins/tsh-product-engineering/hooks/worker-roles.json").read_text())
        for tool in ("Write", "Edit", "apply_patch"):
            self.assertIsNotNone(policy.denial({"agent_type": role, "tool_name": tool}, policies))
        for tool in ("Bash", "mcp__figma__get_screenshot"):
            self.assertIsNone(policy.denial({"agent_type": role, "tool_name": tool}, policies))


if __name__ == "__main__":
    unittest.main()
