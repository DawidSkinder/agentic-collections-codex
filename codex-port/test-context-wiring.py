#!/usr/bin/env python3
"""Exercise the packaged attachment with local Git and fresh native Codex profiles."""
from contextlib import closing
import errno
import json
import os
import shutil
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest

PORT = Path(__file__).resolve().parent
sys.path.insert(0, str(PORT / "tests"))
from codex_fixture import Client, MARKET

PACKAGE = Path(os.environ.get("TSH_TEST_PM_PACKAGE", Path(__file__).parent / "build/plugins/tsh-product-management")).resolve()
SCRIPTS = PACKAGE / "skills/initializing-project-context/scripts"
COMPANY = "tsh-product-management"
KNOWLEDGE = {f"{COMPANY}:{name}" for name in (
    "navigating-project-context", "writing-project-knowledge", "repairing-project-context-links",
    "adding-project-context-workspace",
)}
PLUGIN = "example-shared:example-marker"


def cleanup_native_fixture(temp):
    # Local marketplace fetches can finish immediately after the app-server exits.
    # Retry only temporary-directory removal; a persistent filesystem error fails the test.
    deadline = time.monotonic() + 5
    while True:
        try:
            temp.cleanup()
            return
        except OSError as error:
            if error.errno not in (errno.ENOTEMPTY, errno.ENOENT, errno.EBUSY) or time.monotonic() >= deadline:
                raise
            time.sleep(0.1)


class AttachmentTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(cleanup_native_fixture, temp)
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
        # GitHub supports filtered clones. Wiring must have the package contents
        # locally when checkout runs, even if a later fetch is unavailable.
        self.git("config", "uploadpack.allowFilter", "true", cwd=distribution)
        self.env["GIT_NO_LAZY_FETCH"] = "1"
        self.wire("--self")
        del self.env["GIT_NO_LAZY_FETCH"]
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
        installed = self.root / "installed-package"
        shutil.copytree(PACKAGE, installed)
        (installed / "private-cache-note.txt").write_text("machine-local fixture")
        installer = installed / (SCRIPTS / "wire_codex.py").relative_to(PACKAGE)
        self.cmd(sys.executable, installer, "--kb", kb, "--slug", "offline", "--self")
        self.assertFalse((kb / ".agents/packages" / COMPANY / "private-cache-note.txt").exists())
        self.cmd(sys.executable, PACKAGE / "shared/context-catalog.py", kb, "--check")
        catalog = kb / ".agents/plugins/marketplace.json"
        self.assertIn("./.agents/packages/tsh-product-management", catalog.read_text())
        self.assertNotIn(str(self.root), catalog.read_text())
        helper = [sys.executable, SCRIPTS / "context_repo_git.py"]
        self.cmd(*helper, "init", kb)
        self.assertEqual(self.inventory("offline-self-profile", kb, shared="offline-shared", skill=None), [(True, True)])
        first = self.git("rev-parse", "HEAD", cwd=kb).stdout
        remote = self.root / "new-kb.git"
        self.git("init", "--bare", "--initial-branch=main", remote)
        preflight = self.cmd(*helper, "remote", kb, remote.as_uri())
        self.assertIn("Nothing was pushed", preflight.stdout)
        self.assertNotEqual(self.cmd(*helper, "first-push", kb, check=False).returncode, 0)
        self.assertEqual(self.git("rev-parse", "HEAD", cwd=kb).stdout, first)
        (kb / "unrelated.txt").write_text("private staged work")
        self.git("add", "unrelated.txt", cwd=kb)
        self.cmd(*helper, "first-push", kb, "--yes")
        self.assertEqual(self.git("rev-parse", "HEAD", cwd=kb).stdout, first)
        self.assertEqual(self.git("diff", "--cached", "--name-only", cwd=kb).stdout.strip(), "unrelated.txt")
        fresh = self.root / "new-teammate-kb"
        self.git("clone", "-q", remote, fresh)
        self.assertEqual(self.git("rev-parse", "HEAD", cwd=fresh).stdout, first)
        self.assertEqual(catalog.read_bytes(), (fresh / ".agents/plugins/marketplace.json").read_bytes())
        bundle = fresh / ".agents/packages" / COMPANY
        release = {p.relative_to(PACKAGE) for p in PACKAGE.rglob("*")
                   if p.is_file() and "__pycache__" not in p.parts and p.name != ".DS_Store"}
        for path in release:
            self.assertEqual((bundle / path).read_bytes(), (PACKAGE / path).read_bytes(), str(path))
        self.assertFalse((bundle / "private-cache-note.txt").exists())
        self.assertFalse((fresh / ".git/tsh-codex").exists())
        self.assertEqual(self.inventory("offline-published-profile", fresh, shared="offline-shared", skill=None),
                         [(True, True)])
        self.assertFalse((fresh / "unrelated.txt").exists())
        self.assertEqual(len(list((fresh / ".codex/agents").glob("*.toml"))), 7)

        # Reconnect a team repo after Add URL without an external company distribution.
        url = "https://fixture.invalid/company/published-offline.git"
        self.git("config", "--global", "url." + remote.as_uri() + ".insteadOf", url)
        self.env["TSH_CONTEXT_HOME"] = str(self.root / "teammate-registry")
        self.git("remote", "set-url", "origin", url, cwd=fresh)
        linked = self.cmd(sys.executable, SCRIPTS / "wire_codex.py", "--kb", fresh, "--slug", "offline", "--url", url,
                          "--commit", self.other, check=False)
        self.assertEqual(linked.returncode, 0, linked.stderr + linked.stdout)
        team_catalog = json.loads((self.other / ".agents/plugins/marketplace.json").read_text())
        source = next(p["source"] for p in team_catalog["plugins"] if p["name"] == COMPANY)
        self.assertEqual(source, {"source": "git-subdir", "url": url, "path": ".agents/packages/" + COMPANY})
        self.assertEqual(self.inventory("bundled-team-profile", self.other, shared="offline-shared", skill=None), [(True, True)])

    def test_printed_manual_handoff_runs_in_a_clean_operator_shell(self):
        import shlex
        text = (SCRIPTS.parent / "references/installation-mechanics.md").read_text()
        snippet = text.split("## Publishing by hand", 1)[1].split("```shell", 1)[1].split("```", 1)[0]
        self.assertNotIn("TSH_", snippet)
        for preflight in (True, False):
            kb = self.root / ("manual project " + str(preflight))
            self.git("init", "-q", "-b", "reviewed", kb)
            self.git("commit", "-qm", "approved scaffold", "--allow-empty", cwd=kb)
            before = self.git("rev-parse", "HEAD", cwd=kb).stdout
            remote = self.root / ("empty destination " + str(preflight))
            self.git("init", "--bare", "-q", remote)
            if preflight:
                self.cmd(sys.executable, SCRIPTS / "context_repo_git.py", "remote", kb, str(remote))
            handoff = snippet.replace("<URL>", shlex.quote(str(remote))).replace("<branch>", "reviewed")
            self.cmd("sh", "-ec", handoff, cwd=kb)
            self.assertEqual(self.git("rev-parse", "refs/heads/reviewed", cwd=remote).stdout, before)
            self.assertEqual(self.git("rev-parse", "HEAD", cwd=kb).stdout, before)

    def test_legacy_private_catalog_cannot_be_published_at_p(self):
        path = self.kb / ".agents/plugins/marketplace.json"
        catalog = json.loads(path.read_text())
        next(entry for entry in catalog["plugins"] if entry["name"] == COMPANY)["source"] = {
            "source": "local", "path": "./.git/tsh-codex/tsh-product-management/old"}
        path.write_text(json.dumps(catalog))
        self.git("commit", "-qam", "legacy fixture", cwd=self.kb)
        before = self.git("rev-parse", "HEAD", cwd=self.kb).stdout
        remote = self.root / "legacy.git"
        self.git("init", "--bare", "-q", remote)
        self.git("remote", "add", "origin", remote, cwd=self.kb)
        denied = self.cmd(sys.executable, SCRIPTS / "context_repo_git.py", "first-push", self.kb, "--yes", check=False)
        self.assertEqual(denied.returncode, 2)
        self.assertIn("commit", denied.stderr)
        self.assertEqual(self.git("rev-parse", "HEAD", cwd=self.kb).stdout, before)
        self.assertEqual(self.git("ls-remote", "--heads", str(remote)).stdout, "")

        # An explicit opt-out preserves publication of the approved branch even on legacy scaffolds.
        from adapters.plugin_roles import set_enabled
        settings = self.kb / ".codex/config.toml"
        settings.write_text(set_enabled(settings.read_text(), COMPANY + "@example-context", False))
        self.git("commit", "-qam", "reviewed opt-out", cwd=self.kb)
        before = self.git("rev-parse", "HEAD", cwd=self.kb).stdout
        self.cmd(sys.executable, SCRIPTS / "context_repo_git.py", "first-push", self.kb, "--yes")
        self.assertEqual(self.git("rev-parse", "refs/heads/main", cwd=remote).stdout, before)
        self.assertEqual(self.git("rev-parse", "HEAD", cwd=self.kb).stdout, before)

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
        # An installed package has no distribution checkout whose origin it could discover.
        installed = shutil.copytree(PACKAGE, self.root / "installed-package")
        installer = installed / (SCRIPTS / "wire_codex.py").relative_to(PACKAGE)
        self.cmd(sys.executable, installer, "--kb", self.kb, "--slug", "example",
                 "--url", self.url, "--local", self.client)
        self.assertEqual(self.git("diff", cwd=self.kb).stdout, before)
        self.assertEqual(self.git("status", "--short", cwd=self.client).stdout, "")
        self.assertFalse((self.client / ".agents/plugins/marketplace.json").exists())
        catalog = self.client / ".git/tsh-codex/marketplace/.agents/plugins/marketplace.json"
        self.assertEqual(json.loads(catalog.read_text())["plugins"][0]["source"],
                         {"source": "local", "path": "./package"})
        self.assertEqual(self.inventory("legacy-client", self.client, self.other), [(True, True), (False, False)])

    def test_client_can_keep_its_tracked_hooks_while_using_private_wiring(self):
        hooks = self.client / ".codex/hooks.json"
        hooks.parent.mkdir(exist_ok=True)
        hooks.write_text(json.dumps({"hooks": {"SessionStart": [{"hooks": [{"type": "command", "command": "echo client-marker"}]}]}}))
        original = hooks.read_bytes()
        self.git("add", ".", cwd=self.client)
        self.git("commit", "-qm", "client maintains its hooks", cwd=self.client)
        self.wire("--local", self.client)
        self.assertEqual(hooks.read_bytes(), original)
        self.assertEqual(self.git("status", "--short", cwd=self.client).stdout, "")
        private = self.client / ".codex/config.toml"
        self.assertIn("local:tsh-product-management", private.read_text())
        self.wire("--local", self.client)
        self.assertEqual(private.read_text().count("[[hooks.SessionStart]]"), 1)
        self.assertEqual(self.inventory("private-with-client-hooks", self.client), [(True, True)])

        env = dict(self.env, CODEX_HOME=str(self.root / "private-with-client-hooks"))
        c = Client(self.client, env, self.root / "client-hooks.log")
        try:
            rows = c.call("hooks/list", {"cwds":[str(self.client)]})["data"][0]["hooks"]
            commands = [row["command"] for row in rows]
            self.assertIn("echo client-marker", commands)
            self.assertEqual(len([cmd for cmd in commands if "role_lifecycle.py" in cmd and "local:" + COMPANY in cmd]), 1)
        finally:
            c.close()
            c.proc.stdin.close()
            c.proc.stdout.close()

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

    def test_project_catalog_sync_and_standalone_attachment(self):
        profile = self.root / "coexistence-profile"
        profile.mkdir()
        (profile / "config.toml").write_text('[features]\nremote_plugin=false\napps=false\n'
            + f'[projects.{json.dumps(str(self.team))}]\ntrust_level="trusted"\n')
        env = dict(self.env, CODEX_HOME=str(profile))
        standalone = COMPANY + "@" + MARKET
        bound = COMPANY + "@example-context"

        def native(*args, check=True, cwd=self.team):
            return subprocess.run(args, cwd=cwd, env=env, text=True, capture_output=True, check=check, timeout=60)

        def manage(action, key=COMPANY, check=True):
            return native(sys.executable, "-B", PORT / "plugin.py", action, key, "--project", self.team, check=check)

        def inventory(active_ids):
            pp = {"cwds": [str(self.team)]}
            client = Client(self.team, env, self.root / "inventory.log")
            with client.proc.stdin, client.proc.stdout, closing(client):
                for _ in range(60):
                    data = client.call("plugin/list", dict(**pp, marketplaceKinds=["local"]))
                    ids = {e["id"] for m in data["marketplaces"] for e in m["plugins"]
                           if e["name"] == COMPANY and e["enabled"] and e["installed"]}
                    skills = client.call("skills/list", dict(**pp, forceReload=True))["data"][0]["skills"]
                    count = sum((x.get("pluginId") or "").startswith(COMPANY + "@") for x in skills)
                    hooks = client.call("hooks/list", pp)["data"][0]["hooks"]
                    checks = sum((x.get("pluginId") or "").startswith(COMPANY + "@") for x in hooks)
                    if (ids, count, checks) == (active_ids, len(active_ids) * 16, len(active_ids) * 5):
                        break
                    time.sleep(.15)
                self.assertEqual((ids, count, checks), (active_ids, len(active_ids) * 16, len(active_ids) * 5))
            workers = list((self.team / ".codex/agents").glob(COMPANY + "--*.toml"))
            self.assertEqual(len(workers), 7 if active_ids else 0)

        self.wire("--url", self.url, "--commit", self.team)
        manage("sync", bound)
        self.assertNotEqual(manage("sync", COMPANY + "@missing", check=False).returncode, 0)
        inventory({bound})
        native("codex", "plugin", "marketplace", "add", ".", cwd=PORT.parent)
        # Reproduce an earlier installation, where both IDs could be active.
        config = self.team / ".codex/config.toml"
        mask = f'[plugins."{standalone}"]\nenabled = false'
        self.assertIn(mask, config.read_text())
        config.write_text(config.read_text().replace(mask, mask.replace("false", "true")))
        inventory({standalone, bound})
        manage("disable", standalone)
        inventory({bound})
        config.write_text(config.read_text().replace(mask, mask.replace("false", "true")))
        self.wire("--url", self.url, "--commit", self.team)
        inventory({bound})
        self.assertNotEqual(manage("enable", standalone, check=False).returncode, 0)
        manage("disable")
        inventory(set())
        manage("enable")
        inventory({bound})

    def test_remote_workers_match_the_package_installed_in_a_clone(self):
        role = COMPANY + "--roadmap-planner.toml"
        distribution = self.root / "distribution"
        package = distribution / "codex-port/build/plugins" / COMPANY
        original = package / "shared/codex/roles" / role
        original.write_text(original.read_text().replace('description = "', 'description = "Published revision. ', 1))
        manifest = package / ".codex-plugin/plugin.json"
        version = json.loads(manifest.read_text())
        version["version"] = "0.6.1+codex.fixture"
        manifest.write_text(json.dumps(version))
        self.git("add", ".", cwd=distribution)
        self.git("commit", "-qm", "publish updated company worker", cwd=distribution)
        self.wire("--url", self.url, "--commit", self.team)
        self.git("add", ".", cwd=self.team)
        self.git("commit", "-qm", "approved team wiring", cwd=self.team)
        clone = self.root / "recipient"
        self.git("clone", "--no-local", "-q", self.team, clone)
        self.assertEqual(self.inventory("new-version-profile", clone), [(True, True)])
        cached = self.root / "new-version-profile/plugins/cache/example-context" / COMPANY / version["version"]
        from adapters.plugin_roles import stamped
        self.assertEqual((clone / ".codex/agents" / role).read_text(),
                         stamped((cached / "shared/codex/roles" / role).read_text()))
        self.assertIn("Published revision.", (clone / ".codex/agents" / role).read_text())
        # A future native package update retains TSH's version-based delivery.
        # Sync then reads that recipient's installed revision, even with an older CLI helper.
        original.write_text(original.read_text().replace("Published revision.", "Later revision."))
        version["version"] = "0.6.2+codex.fixture"
        manifest.write_text(json.dumps(version))
        self.git("add", ".", cwd=distribution)
        self.git("commit", "-qm", "publish next company worker", cwd=distribution)
        self.assertEqual(self.inventory("later-profile", clone), [(True, True)])
        listener = [sys.executable, "-IB", clone / ".codex/tsh/role_lifecycle.py", COMPANY]
        env = dict(self.env, CODEX_HOME=str(self.root / "later-profile"))
        refresh = subprocess.run(listener, cwd=clone, env=env, capture_output=True, check=True, timeout=60)
        self.assertIs(json.loads(refresh.stdout)["continue"], False)
        stable = subprocess.run(listener, cwd=clone, env=env, capture_output=True, check=True, timeout=60)
        self.assertEqual(stable.stdout, b"")
        later = self.root / "later-profile/plugins/cache/example-context" / COMPANY / version["version"]
        self.assertEqual((clone / ".codex/agents" / role).read_text(),
                         stamped((later / "shared/codex/roles" / role).read_text()))
        # Publication acts on the prepared branch even if the vendor released another build.
        self.cmd(sys.executable, SCRIPTS / "context_repo_git.py", "init", self.kb)
        before = self.git("rev-parse", "HEAD", cwd=self.kb).stdout
        remote = self.root / "empty.git"
        self.git("init", "--bare", "-q", remote)
        self.cmd(sys.executable, SCRIPTS / "context_repo_git.py", "remote", self.kb, remote.as_uri())
        self.assertEqual(before, self.git("rev-parse", "HEAD", cwd=self.kb).stdout)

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


class NameCollisionTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(cleanup_native_fixture, temp)
        self.root = Path(temp.name).resolve()
        self.profile = self.root / "profile"
        self.profile.mkdir()
        self.home = self.root / "home"
        self.home.mkdir()
        self.env = {
            "PATH": os.environ["PATH"], "HOME": str(self.home), "CODEX_HOME": str(self.profile),
            "TSH_CONTEXT_HOME": str(self.home / "registry"), "TSH_CONTEXT_CLAUDE": "",
            "GIT_CONFIG_NOSYSTEM": "1", "GIT_TERMINAL_PROMPT": "0", "PYTHONDONTWRITEBYTECODE": "1",
        }
        (self.profile / "config.toml").write_text('[features]\nremote_plugin=false\napps=false\n')
        self.incumbent = self.root / "incumbent"
        self.catalog = self.incumbent / ".agents/plugins/marketplace.json"
        self.catalog.parent.mkdir(parents=True)
        self.catalog.write_text(json.dumps({"name": "example-context", "plugins": []}))
        self.git("init", "-q", str(self.incumbent))
        self.git("add", ".", cwd=self.incumbent)
        self.git("commit", "-qm", "Fixture marketplace", cwd=self.incumbent)
        self.kb = self.root / "example/example-context"

    def cmd(self, *args, cwd=None, check=True):
        return subprocess.run(args, cwd=cwd or self.root, env=self.env, check=check, timeout=30,
                              capture_output=True, text=True)

    def git(self, *args, **kwargs):
        return self.cmd("git", "-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid",
                        *args, **kwargs)

    def scaffold(self, *args, check=True):
        return self.cmd(sys.executable, "-B", SCRIPTS / "scaffold.py", "--name", "Example", "--owner-tbd",
                        "--parent", self.root, *args, check=check)

    def register(self, source, kind):
        self.cmd("codex", "plugin", "marketplace", "add", source)
        entries = json.loads(self.cmd("codex", "plugin", "marketplace", "list", "--json").stdout)["marketplaces"]
        self.assertIn(("example-context", kind), [(e["name"], e["marketplaceSource"]["sourceType"]) for e in entries])

    def test_registered_directory_blocks_preview_and_apply_and_allows_its_own_rerun(self):
        self.register(self.incumbent, "local")
        for flags in (["--dry-run"], []):
            result = self.scaffold(*flags, check=False)
            self.assertEqual(result.returncode, 3, result.stderr)
            self.assertIn("Codex marketplace example-context", result.stderr)
            self.assertFalse(self.kb.parent.exists())
        self.cmd("codex", "plugin", "marketplace", "remove", "example-context")
        self.scaffold()
        self.cmd(sys.executable, "-B", PACKAGE / "shared/context-catalog.py", self.kb)
        self.register(self.kb, "local")
        self.scaffold("--dry-run")
        self.scaffold()

    def test_registered_git_url_blocks_other_context_and_accepts_same_remote(self):
        # The CLI exercises its HTTPS registration path over a local-only Git rewrite.
        url = "https://example.invalid/team/example-context.git"
        self.git("config", "--global", f"url.{self.incumbent.as_uri()}.insteadOf", url)
        self.register(url, "git")
        other = self.root / "different/example-context.git"
        self.assertEqual(self.scaffold("--dry-run", check=False).returncode, 3)
        locator = PACKAGE / "shared/locate_project_context.py"
        blocked = self.cmd(sys.executable, locator, "--url", str(other), check=False)
        self.assertEqual(blocked.returncode, 5, blocked.stderr)
        self.assertIn("CONFLICT=Codex marketplace example-context", blocked.stdout)
        # A registered Git checkout has a cache path. Its identity is the source URL.
        allowed = self.cmd(sys.executable, locator, "--url", "git@example.invalid:team/example-context.git", check=False)
        self.assertEqual(allowed.returncode, 3, allowed.stderr)
        self.assertNotIn("CONFLICT=", allowed.stdout)
        self.git("init", "-q", str(self.kb))
        self.git("remote", "add", "origin", self.incumbent.as_uri(), cwd=self.kb)
        self.scaffold("--dry-run")

    def test_wiring_unknown_origin_and_consumer_catalog_identity(self):
        self.scaffold()
        self.cmd(sys.executable, "-B", PACKAGE / "shared/context-catalog.py", self.kb)
        self.git("init", "-q", str(self.kb))
        remote = self.root / "remote/example-context.git"
        self.git("init", "--bare", "-q", str(remote))
        self.register(self.incumbent, "local")
        # An incumbent without an origin supplies no evidence of a URL conflict.
        locator = PACKAGE / "shared/locate_project_context.py"
        result = self.cmd(sys.executable, locator, "--url", str(remote), check=False)
        self.assertEqual(result.returncode, 3, result.stderr)
        self.git("remote", "add", "origin", "https://example.invalid/another/project", cwd=self.incumbent)
        args = [sys.executable, "-B", SCRIPTS / "wire_codex.py", "--slug", "example", "--kb", self.kb,
                "--self", "--url", remote]
        blocked = self.cmd(*args, check=False)
        self.assertEqual(blocked.returncode, 2, blocked.stderr)
        self.assertIn("Codex marketplace example-context", blocked.stderr)
        self.assertFalse((self.kb / ".codex/config.toml").exists())
        # A team repository's native catalog points through to the knowledge base.
        # The code repository's own origin identifies a different repository.
        self.catalog.write_text(json.dumps({"name": "example-context", "plugins": [
            {"name": "example-shared", "source": {"source": "git-subdir", "url": str(remote),
                                                  "path": "plugins/example-shared"}}
        ]}))
        self.cmd(*args)
        self.assertTrue((self.kb / ".codex/config.toml").exists())

    def test_scoped_name_guard_checks_target_from_another_working_directory(self):
        self.scaffold()
        self.cmd(sys.executable, "-B", PACKAGE / "shared/context-catalog.py", self.kb)
        remote = self.root / "remote/example-context.git"
        self.git("init", "--bare", "-q", str(remote))
        client = self.root / "client"
        self.git("init", "-q", str(client))
        self.git("remote", "add", "origin", "https://example.invalid/client/code.git", cwd=client)
        catalog = client / ".agents/plugins/marketplace.json"
        catalog.parent.mkdir(parents=True)
        same = {"name": "example-context", "plugins": [{"name": "example-shared", "source": {
            "source": "git-subdir", "url": str(remote), "path": "plugins/example-shared"
        }}]}
        catalog.write_text(json.dumps(same))
        with (self.profile / "config.toml").open("a") as profile:
            profile.write(f'\n[projects.{json.dumps(str(client))}]\ntrust_level="trusted"\n')
        # An implicit project marketplace is visible by path in the native API,
        # even though the CLI's explicit-registration list omits it.
        session = Client(client, self.env, self.root / "app-server.log")
        with session.proc.stdin, session.proc.stdout, closing(session):
            native = session.call("plugin/list", {"cwds":[str(client)], "marketplaceKinds":["local"]})
        self.assertIn(str(catalog), [e.get("path") for e in native["marketplaces"]])
        locator = [sys.executable, PACKAGE / "shared/locate_project_context.py", str(client), "--url", str(remote)]
        self.assertEqual(self.cmd(*locator, check=False).returncode, 3)
        same["plugins"][0]["source"]["url"] = "https://example.invalid/another/example-context.git"
        catalog.write_text(json.dumps(same))
        self.assertEqual(self.cmd(*locator, check=False).returncode, 5)
        # A separate target's explicit registration blocks wiring before the
        # adapter attempts its own local config merge. Both files stay intact.
        self.git("remote", "add", "origin", same["plugins"][0]["source"]["url"], cwd=self.incumbent)
        client_config = client / ".codex/config.toml"
        client_config.parent.mkdir()
        original = f'[marketplaces.example-context]\nsource_type="local"\nsource={json.dumps(str(self.incumbent))}\n'
        client_config.write_text(original)
        same["plugins"][0]["source"]["url"] = str(remote)
        catalog.write_text(json.dumps(same))
        result = self.cmd(sys.executable, SCRIPTS / "wire_codex.py", "--kb", self.kb, "--slug", "example",
                          "--url", str(remote), "--local", client, check=False)
        self.assertEqual(result.returncode, 2, result.stderr)
        self.assertIn("Codex marketplace example-context", result.stderr)
        self.assertEqual(client_config.read_text(), original)
        self.assertFalse((client / ".claude").exists())

    def test_project_registration_cannot_mask_another_user_registration(self):
        self.register(self.incumbent, "local")
        self.git("remote", "add", "origin", "https://example.invalid/other/example-context.git", cwd=self.incumbent)
        project = self.root / "registered"
        self.git("init", "-q", str(project))
        url = "https://example.invalid/ours/example-context.git"
        self.git("remote", "add", "origin", url, cwd=project)
        scoped = project / ".codex/config.toml"
        scoped.parent.mkdir()
        scoped.write_text('[marketplaces.example-context]\nsource_type="local"\nsource=' + json.dumps(str(project)))
        path = project / ".agents/plugins/marketplace.json"
        path.parent.mkdir(parents=True)
        path.write_text(self.catalog.read_text())
        with (self.profile / "config.toml").open("a") as profile:
            profile.write(f'\n[projects.{json.dumps(str(project))}]\ntrust_level="trusted"\n')
        inventory = json.loads(self.cmd("codex", "plugin", "marketplace", "list", "--json", cwd=project).stdout)
        self.assertEqual(inventory["marketplaces"][0]["root"], str(project))
        # The effective project registration matches, but the shadowed global one does not.
        result = self.cmd(sys.executable, PACKAGE / "shared/locate_project_context.py", "--url", url,
                          cwd=project, check=False)
        self.assertEqual(result.returncode, 5, result.stderr)
        self.assertIn(str(self.incumbent), result.stdout)

    def test_unknown_inventory_preserves_best_effort_host_check(self):
        from importlib.util import module_from_spec, spec_from_file_location
        from unittest.mock import patch
        spec = spec_from_file_location("context_marketplaces", PACKAGE / "shared/context_marketplaces.py")
        adapter = module_from_spec(spec)
        spec.loader.exec_module(adapter)
        for malformed in [None, [], {"marketplaces": None}, {"marketplaces": [None, {"name":"example-context",
                          "marketplaceSource": []}, {"name":"example-context", "marketplaceSource":{"sourceType":[]}}]}]:
            with patch.object(adapter.subprocess, "run", return_value=subprocess.CompletedProcess([], 0, json.dumps(malformed))):
                self.assertEqual(list(adapter.configured_sources("example-context", self.root)), [])


if __name__ == "__main__":
    unittest.main()
