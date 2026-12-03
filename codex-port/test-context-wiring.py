#!/usr/bin/env python3
"""Exercise the packaged attachment with local Git and fresh native Codex profiles."""
import json
import os
import shutil
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest

PACKAGE = Path(os.environ.get("TSH_TEST_PM_PACKAGE", Path(__file__).parent / "build/plugins/tsh-product-management")).resolve()
SCRIPTS = PACKAGE / "skills/initializing-project-context/scripts"
COMPANY = "tsh-product-management"
KNOWLEDGE = {f"{COMPANY}:{name}" for name in (
    "navigating-project-context", "writing-project-knowledge", "repairing-project-context-links",
    "adding-project-context-workspace",
)}
PLUGIN = "example-shared:example-marker"


class AttachmentTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.env = dict(PATH=os.environ["PATH"], HOME=str(self.root), CODEX_HOME=str(self.root / "profile"),
                        TSH_CONTEXT_HOME=str(self.root / "registry"), TSH_CONTEXT_CLAUDE="",
                        GIT_CONFIG_GLOBAL=str(self.root / ".gitconfig"), GIT_CONFIG_NOSYSTEM="1", PYTHONDONTWRITEBYTECODE="1")
        distribution = self.root / "distribution"
        self.git("init", "-q", "-b", "main", distribution)
        shutil.copytree(PACKAGE, distribution / "codex-port/build/plugins" / COMPANY)
        self.git("add", ".", cwd=distribution)
        self.git("commit", "-qm", "publish fixture distribution", cwd=distribution)
        self.company_url = "https://fixture.invalid/company/codex.git"
        self.git("config", "--global", "url." + distribution.as_uri() + ".insteadOf", self.company_url)
        self.env.update(TSH_CODEX_DISTRIBUTION_URL=self.company_url,
                        GIT_AUTHOR_NAME="Fixture", GIT_COMMITTER_NAME="Fixture",
                        GIT_AUTHOR_EMAIL="fixture@example.invalid", GIT_COMMITTER_EMAIL="fixture@example.invalid")
        self.git("init", "--bare", "-q", self.root / "upstream.git")
        self.url = "https://fixture.invalid/company/knowledge.git"
        self.git("config", "--global", "url." + (self.root / "upstream.git").as_uri() + ".insteadOf", self.url)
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

    def inventory(self, profile, *repos, skill=PLUGIN, expect_company=True, shared="example-shared"):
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
                enabled = any(k["enabled"] and k["name"] == shared for m in r["marketplaces"] for k in m["plugins"])
                for n in range(3, 43):
                    found = {s["name"] for s in call("skills/list", dict(params, forceReload=True), n)["data"][0]["skills"]}
                    if not enabled or ((skill is None or skill in found) and (not expect_company or KNOWLEDGE <= found)):
                        break
                    time.sleep(.15)
                company = {k["name"] for m in r["marketplaces"] for k in m["plugins"] if k["enabled"]}
                self.assertEqual(COMPANY in company, enabled and expect_company, (repo.name, company))
                self.assertEqual(KNOWLEDGE & found, KNOWLEDGE if enabled and expect_company else set(), repo.name)
                names.append((enabled, skill is None or skill in found))
            finally:
                p.terminate()
                p.wait(timeout=10)
                p.stdin.close()
                p.stdout.close()
        self.assertNotIn("example-shared", (path/"config.toml").read_text())
        self.assertNotIn(COMPANY, (path / "config.toml").read_text())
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

    def test_offline_setup_later_publication_and_consent(self):
        del self.env["TSH_CODEX_DISTRIBUTION_URL"]
        self.cmd(sys.executable, SCRIPTS / "scaffold.py", "--name", "Offline", "--slug", "offline",
                 "--owner-tbd", "--parent", self.root)
        kb = self.root / "offline/offline-context"
        self.cmd(sys.executable, PACKAGE / "shared/context-catalog.py", kb)
        self.cmd(sys.executable, SCRIPTS / "wire_codex.py", "--kb", kb, "--slug", "offline", "--self")
        self.cmd(sys.executable, PACKAGE / "shared/context-catalog.py", kb, "--check")
        catalog = kb / ".agents/plugins/marketplace.json"
        self.assertIn("./.git/tsh-codex/", catalog.read_text())
        self.assertNotIn(str(self.root), catalog.read_text())
        helper = [sys.executable, SCRIPTS / "context_repo_git.py"]
        self.cmd(*helper, "init", kb)
        self.assertEqual(self.inventory("offline-self-profile", kb, shared="offline-shared", skill=None), [(True, True)])
        first = self.git("rev-parse", "HEAD", cwd=kb).stdout
        remote = self.root / "new-kb.git"
        self.git("init", "--bare", "--initial-branch=main", remote)
        absent = self.cmd(*helper, "remote", kb, remote.as_uri(), check=False)
        self.assertIn("TSH_CODEX_DISTRIBUTION_URL", absent.stderr)
        self.assertEqual(self.git("remote", cwd=kb).stdout, "")
        self.env["TSH_CODEX_DISTRIBUTION_URL"] = self.company_url
        preflight = self.cmd(*helper, "remote", kb, remote.as_uri())
        self.assertIn("create one local commit", preflight.stdout)
        self.assertIn(self.company_url, preflight.stdout)
        self.assertNotEqual(self.cmd(*helper, "first-push", kb, check=False).returncode, 0)
        self.assertEqual(self.git("rev-parse", "HEAD", cwd=kb).stdout, first)
        (kb / "unrelated.txt").write_text("private staged work")
        self.git("add", "unrelated.txt", cwd=kb)
        self.cmd(*helper, "first-push", kb, "--yes")
        self.assertEqual(self.git("rev-parse", "HEAD^", cwd=kb).stdout, first)
        self.assertEqual(self.git("diff", "--cached", "--name-only", cwd=kb).stdout.strip(), "unrelated.txt")
        self.assertEqual(self.git("diff", "--name-only", "HEAD^", "HEAD", cwd=kb).stdout.strip(),
                         ".agents/plugins/marketplace.json")
        fresh = self.root / "new-teammate-kb"
        self.git("clone", "-q", remote, fresh)
        self.assertIn(self.company_url, (fresh / ".agents/plugins/marketplace.json").read_text())
        self.assertFalse((fresh / ".git/tsh-codex").exists())
        self.assertEqual(self.inventory("offline-published-profile", fresh, shared="offline-shared", skill=None),
                         [(True, True)])
        self.assertFalse((fresh / "unrelated.txt").exists())
        self.assertEqual(len(list((fresh / ".codex/agents").glob("*.toml"))), 7)

    def test_invalid_distribution_before_publication(self):
        old = self.root / "wrong-source"
        self.git("init", "-q", "--initial-branch=main", old)
        self.git("commit", "--allow-empty", "-qm", "ordinary repository", cwd=old)
        self.env["TSH_CODEX_DISTRIBUTION_URL"] = "https://fixture.invalid/unrelated.git"
        self.git("config", "--global", "url." + old.as_uri() + ".insteadOf", self.env["TSH_CODEX_DISTRIBUTION_URL"])
        result = self.wire("--url", self.url, "--commit", self.team, check=False)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("must publish the native", result.stderr)
        self.assertEqual(self.git("status", "--short", cwd=self.team).stdout, "")
        self.env["TSH_CODEX_DISTRIBUTION_URL"] = str(self.root / "distribution")
        result = self.wire("--url", self.url, "--commit", self.team, check=False)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("HTTPS or SSH", result.stderr)
        self.assertEqual(self.git("status", "--short", cwd=self.team).stdout, "")

    def test_private_attach_to_existing_claude_knowledge_base(self):
        del self.env["TSH_CODEX_DISTRIBUTION_URL"]
        # The KB may predate any Codex catalog. Client-local attach may read it, never modify it.
        (self.kb / ".agents/plugins/marketplace.json").unlink()
        before = self.git("diff", cwd=self.kb).stdout
        self.wire("--url", self.url, "--local", self.client)
        self.assertEqual(self.git("diff", cwd=self.kb).stdout, before)
        self.assertEqual(self.git("status", "--short", cwd=self.client).stdout, "")
        self.assertFalse((self.client / ".agents/plugins/marketplace.json").exists())
        self.assertTrue((self.client / ".git/tsh-codex/marketplace/.agents/plugins/marketplace.json").exists())
        self.assertEqual(self.inventory("legacy-client", self.client, self.other), [(True, True), (False, False)])

    def test_company_opt_out(self):
        self.wire("--url", self.url, "--commit", self.team)
        settings = self.team / ".codex/config.toml"
        settings.write_text(settings.read_text().replace(
            '[plugins."tsh-product-management@example-context"]\nenabled = true',
            '[plugins."tsh-product-management@example-context"]\nenabled = false'))
        # An opt-out does not fetch the company source.
        self.env["TSH_CODEX_DISTRIBUTION_URL"] = "https://fixture.invalid/opted-out.git"
        self.wire("--url", self.url, "--commit", self.team)
        self.assertFalse(list((self.team / ".codex/agents").glob("*.toml")))
        self.assertEqual(self.inventory("optout", self.team, expect_company=False), [(True, True)])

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
