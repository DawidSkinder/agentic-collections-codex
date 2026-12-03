#!/usr/bin/env python3
"""Exercise the packaged attachment with local Git and fresh native Codex profiles."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest

PACKAGE = Path(os.environ.get("TSH_TEST_PM_PACKAGE", Path(__file__).parent / "build/plugins/tsh-product-management")).resolve()
SCRIPTS = PACKAGE / "skills/initializing-project-context/scripts"
PLUGIN = "example-shared:example-marker"


class AttachmentTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.env = dict(PATH=os.environ["PATH"], HOME=str(self.root), CODEX_HOME=str(self.root / "profile"),
                        TSH_CONTEXT_HOME=str(self.root / "registry"), TSH_CONTEXT_CLAUDE="",
                        GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1", PYTHONDONTWRITEBYTECODE="1")
        self.git("init", "--bare", "-q", self.root / "upstream.git")
        self.url = (self.root / "upstream.git").as_uri()
        self.cmd(sys.executable, SCRIPTS / "scaffold.py", "--name", "Example", "--slug", "example",
                 "--owner-tbd", "--parent", self.root)
        self.kb = self.root / "example/example-context"
        self.cmd(sys.executable, PACKAGE / "shared/context-catalog.py", self.kb)
        skill = self.kb / "plugins/example-shared/skills/example-marker/SKILL.md"
        skill.parent.mkdir(parents=True)
        skill.write_text("---\nname: example-marker\ndescription: Check the project-specific fixture.\n---\n# Marker\n")
        self.team = self.root / "team"
        self.client = self.root / "client"
        self.other = self.root / "other"
        for repo in (self.team, self.client, self.other):
            self.git("init", "-q", "-b", "main", repo)
            self.git("commit", "-qm", "base", "--allow-empty", cwd=repo)
        self.wire("--self")
        self.git("init", "-q", "-b", "main", self.kb)
        self.git("add", ".", cwd=self.kb)
        self.git("commit", "-qm", "local KB", cwd=self.kb)
        self.git("remote", "add", "origin", self.url, cwd=self.kb)
        self.git("push", "-q", self.url, "main", cwd=self.kb)
        self.git("symbolic-ref", "HEAD", "refs/heads/main", cwd=self.root / "upstream.git")

    def cmd(self, *args, cwd=None, check=True):
        return subprocess.run(args, cwd=cwd or self.root, env=self.env, check=check, timeout=30,
                              capture_output=True, text=True)

    def git(self, *args, cwd=None):
        return self.cmd("git", "-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid", *args, cwd=cwd)

    def wire(self, *args, check=True):
        return self.cmd(sys.executable, SCRIPTS / "wire_codex.py", "--kb", self.kb, "--slug", "example",
                        *args, check=check)

    def inventory(self, profile, *repos, skill=PLUGIN):
        path = self.root / profile
        path.mkdir(exist_ok=True)
        (path / "config.toml").write_text('cli_auth_credentials_store="file"\n[features]\nremote_plugin=false\n' +
                 "".join(f'[projects.{json.dumps(str(r))}]\ntrust_level="trusted"\n' for r in repos))
        env = dict(self.env, CODEX_HOME=str(path))
        names = []
        for repo in repos:
            p = subprocess.Popen(["codex", "app-server"], cwd=repo, env=env, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                 stderr=subprocess.DEVNULL, text=True)
            def call(method, params, n):
                p.stdin.write(json.dumps({"id":n, "method":method, "params":params})+"\n")
                p.stdin.flush()
                for line in p.stdout:
                    m = json.loads(line)
                    if m.get("id") == n:
                        self.assertNotIn("error", m)
                        return m["result"]
                self.fail(f"Codex closed during {method}")
            try:
                call("initialize", {"clientInfo":{"name":"attachment_fixture","version":"1"}}, 1)
                p.stdin.write('{"method":"initialized"}\n')
                p.stdin.flush()
                params = {"cwds":[str(repo)]}
                r = call("plugin/list", dict(params, marketplaceKinds=["local"]), 2)
                enabled = any(k["enabled"] and k["name"] == "example-shared" for m in r["marketplaces"] for k in m["plugins"])
                for n in range(3, 43):
                    found = {s["name"] for s in call("skills/list", dict(params, forceReload=True), n)["data"][0]["skills"]}
                    if not enabled or skill in found:
                        break
                    time.sleep(.15)
                names.append((enabled, skill in found))
            finally:
                p.terminate()
                p.wait(timeout=10)
                p.stdin.close()
                p.stdout.close()
        self.assertNotIn("example-shared", (path/"config.toml").read_text())
        return names

    def test_scoped_discovery_upgrade_and_worktree(self):
        self.wire("--commit", self.team, "--local", self.client)  # No URL, both must stay local.
        self.assertEqual(self.git("status","--short",cwd=self.team).stdout, "")
        self.assertEqual(self.git("status","--short",cwd=self.client).stdout, "")
        self.assertEqual(self.inventory("local-profile", self.client, self.kb, self.team, self.other),
                         [(True,True), (True,True), (True,True), (False,False)])
        self.wire("--url", self.url, "--commit", self.team, "--local", self.client)
        before = (self.team/".codex/config.toml").read_bytes()
        self.wire("--url", self.url, "--commit", self.team)
        self.assertEqual(before, (self.team/".codex/config.toml").read_bytes())
        self.assertNotIn(str(self.kb), before.decode())
        visible = self.git("ls-files","--others","--exclude-standard",cwd=self.team).stdout.splitlines()
        for rel in (".codex/config.toml", ".agents/plugins/marketplace.json", ".claude/settings.json", "CLAUDE.md"):
            self.assertIn(rel, visible)
        self.git("add", ".", cwd=self.team)
        self.git("commit", "-qm", "reviewed team wiring", cwd=self.team)
        clone = self.root/"teammate"
        self.git("clone", "-q", self.team, clone)
        self.assertEqual(self.inventory("fresh-clone-profile", clone, self.other), [(True,True),(False,False)])
        wt = self.root/"client-worktree"
        self.git("worktree","add","--detach","-q",wt,"HEAD",cwd=self.client)
        self.assertEqual(self.inventory("worktree-profile", wt, self.other), [(False,False),(False,False)])
        info = self.cmd(sys.executable, SCRIPTS/"wire_codex.py", "--startup", wt).stdout.strip()
        self.assertIn("CLAUDE.local.md in the main checkout", info)
        fallback = self.root/"old-team-worktree"
        self.git("update-ref","refs/remotes/origin/main","HEAD",cwd=self.team)
        self.git("symbolic-ref","refs/remotes/origin/HEAD","refs/remotes/origin/main",cwd=self.team)
        self.git("worktree","add","--detach","-q",fallback,"HEAD^",cwd=self.team)
        self.assertIn("main checkout or default branch", self.cmd(sys.executable, SCRIPTS/"wire_codex.py", "--startup", fallback).stdout)

    def test_upstream_version_upgrade(self):
        self.wire("--url",self.url,"--commit",self.team)
        self.assertEqual(self.inventory("version-profile", self.team), [(True,True)])
        package = self.kb/"plugins/example-shared"
        manifest = package/".claude-plugin/plugin.json"
        extra = package/"skills/example-added/SKILL.md"
        extra.parent.mkdir(parents=True)
        extra.write_text("---\nname: example-added\ndescription: Check the updated project.\n---\n# Added\n")
        self.git("add", ".", cwd=self.kb)
        self.git("commit", "-qm", "unversioned fixture change", cwd=self.kb)
        self.git("push", "-q", self.url, "main", cwd=self.kb)
        self.assertEqual(self.inventory("version-profile", self.team, skill="example-shared:example-added"), [(True,False)])
        data = json.loads(manifest.read_text())
        data["version"] = "0.2.0"
        manifest.write_text(json.dumps(data))
        self.git("add", ".", cwd=self.kb)
        self.git("commit", "-qm", "approved version bump", cwd=self.kb)
        self.git("push", "-q", self.url, "main", cwd=self.kb)
        self.assertEqual(self.inventory("version-profile", self.team, self.other, skill="example-shared:example-added"),
                         [(True,True),(False,False)])

    def test_local_mode_respects_existing_tracked_settings_and_conflicts(self):
        config = self.client/".codex/config.toml"
        config.parent.mkdir()
        config.write_text('model = "supplied-by-client"\n')
        self.git("add", ".", cwd=self.client)
        self.git("commit","-qm","client config",cwd=self.client)
        result = self.wire("--url",self.url,"--local",self.client,check=False)
        self.assertNotEqual(result.returncode,0)
        self.assertIn("tracked",result.stderr)
        self.assertEqual(self.git("status","--short",cwd=self.client).stdout, "")
        self.assertFalse((self.client/"CLAUDE.local.md").exists())


if __name__ == "__main__":
    unittest.main()
