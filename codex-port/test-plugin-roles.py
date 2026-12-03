"""Check project-scoped plugin and worker lifecycle, with an optional native dispatch inventory."""
import argparse
import contextlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import threading
import unittest
from unittest.mock import patch
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import plugin
from adapters.plugin_roles import HEADER, apply_roles, plan_roles, role_files, stamped

PORT = Path(__file__).resolve().parent
sys.path.insert(0, str(PORT / "tests"))
from codex_fixture import Client, MARKET, MODEL, bundled_model_catalog, configure_plugins, profile_env, register
from worker import finish

PM = "tsh-product-management"
PACKAGE = PORT / "build/plugins" / PM
NATIVE = False


class LifecycleTests(unittest.TestCase):
    def test_upgrades_retire_stale_roles_and_preserve_unmanaged_content(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp).resolve()
            repo, package = root / "consumer", root / "package"
            repo.mkdir()
            shutil.copytree(PACKAGE, package)
            apply_roles(plan_roles(repo, package, True))
            workers = repo / ".codex/agents"
            source = role_files(package)
            self.assertEqual(len(source), 7)
            custom = workers / (PM + "--independent.toml")
            custom.write_text('name = "independent"\n')
            source[0].unlink()
            source[1].write_text(source[1].read_text() + "\n# New package version.\n")
            apply_roles(plan_roles(repo, package, True))
            self.assertFalse((workers / source[0].name).exists())
            modified = workers / source[1].name
            self.assertIn("New package version.", modified.read_text())
            self.assertEqual(plan_roles(repo, package, True), [])
            modified.write_text(modified.read_text() + "# User edit.\n")
            with self.assertRaisesRegex(ValueError, "customized"):
                plan_roles(repo, package, False)
            self.assertIn("User edit.", modified.read_text())
            self.assertEqual(custom.read_text(), 'name = "independent"\n')

    def test_edits_preserve_unrelated_native_configuration(self):
        key = PM + "@" + MARKET
        old = f'approval_policy = "on-request"\r\n[plugins."{key}"] # choice\r\nenabled = false  # deliberate\r\n[agents]\r\nenabled = false\r\n'
        after = plugin.set_enabled(old, key, True)
        self.assertEqual(after, old.replace("false  # deliberate", "true  # deliberate"))
        self.assertEqual(plugin.set_enabled(after, key, False), old)
        self.assertEqual(plugin.set_enabled(old, key, False), old)

    def test_rolls_back_earlier_writes_if_a_later_file_changed(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp).resolve()
            first, second = root / "first", root / "second"
            second.write_text("changed externally")
            with self.assertRaisesRegex(ValueError, "changed"):
                apply_roles([(first, None, "new"), (second, "old", None)])
            self.assertFalse(first.exists())
            self.assertEqual(second.read_text(), "changed externally")

    def test_private_listener_preserves_a_worker_later_tracked_by_client(self):
        from adapters import role_lifecycle
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp).resolve()
            subprocess.run(["git", "init", "-q", root], check=True)
            apply_roles(plan_roles(root, PACKAGE, True))
            role = next((root / ".codex/agents").glob("*.toml"))
            subprocess.run(["git", "add", str(role)], cwd=root, check=True)
            before = role.read_bytes()
            with patch.object(role_lifecycle, "inventory", return_value={}), self.assertRaisesRegex(ValueError, "Client-local"):
                role_lifecycle.reconcile(root, ["local:" + PM])
            self.assertEqual(role.read_bytes(), before)
            self.assertEqual(len(list((root / ".codex/agents").glob("*.toml"))), 7)

    def test_native_startup_loads_the_distribution_instructions(self):
        if not NATIVE:
            self.skipTest("use --native to check the installed CLI")
        repo = PORT.parent.resolve()
        with tempfile.TemporaryDirectory() as temp:
            profile, env = profile_env(Path(temp).resolve())
            catalog = bundled_model_catalog(profile, env)
            (profile / "config.toml").write_text(
                f"model_catalog_json={json.dumps(str(catalog))}\n"
                '[features]\nremote_plugin=false\napps=false\n'
                f'[projects.{json.dumps(str(repo))}]\ntrust_level="trusted"\n'
            )
            output = subprocess.check_output(["codex", "debug", "prompt-input"],
                                             cwd=repo, env=env, text=True, timeout=45)
            prompt = json.dumps(json.loads(output))
            for filename, expected in (("AGENTS.md", True), ("CLAUDE.md", False)):
                document = json.dumps((repo / filename).read_text().strip())[1:-1]
                self.assertEqual(document in prompt, expected, filename)

    def test_native_first_session_after_each_toggle(self):
        if not NATIVE:
            self.skipTest("Pass --native to exercise the installed Codex CLI")
        with tempfile.TemporaryDirectory() as temp:
            check_native(Path(temp).resolve(), "tsh-product-engineering", 9)


def agent_type_fields(value):
    if isinstance(value, dict):
        properties = value.get("properties")
        if isinstance(properties, dict) and "agent_type" in properties:
            yield properties["agent_type"]
        for child in value.values():
            yield from agent_type_fields(child)
    elif isinstance(value, list):
        for child in value:
            yield from agent_type_fields(child)


class InventoryProvider(BaseHTTPRequestHandler):
    def log_message(self, *_):
        pass

    def do_POST(self):
        request = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        self.server.fields = list(agent_type_fields(request))
        item = finish()
        events = [
            {"type": "response.created", "response": {"id": "test", "status": "in_progress"}},
            {"type": "response.output_item.done", "item": item},
            {"type": "response.completed", "response": {"id": "test", "status": "completed", "output": [item],
             "usage": {"input_tokens": 1, "output_tokens": 1, "total_tokens": 2}}},
        ]
        data = "".join("data: " + json.dumps(event) + "\n\n" for event in events).encode()
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)


def check_native(root, owner, skill_count):
    repo = root / "consumer"
    subprocess.run(["git", "init", "-q", str(repo)], check=True)
    profile, env = profile_env(root)
    catalog = bundled_model_catalog(profile, env)
    names = [e["name"] for e in json.loads((PORT.parent / ".agents/plugins/marketplace.json").read_text())["plugins"]]
    owners = {f.stem for f in role_files(PORT / "build/plugins" / owner)}
    with ThreadingHTTPServer(("127.0.0.1", 0), InventoryProvider) as server:
        (profile / "config.toml").write_text(
            f'model={json.dumps(MODEL)}\nmodel_provider="fixture"\nmodel_catalog_json={json.dumps(str(catalog))}\n'
            'approval_policy="never"\n[model_providers.fixture]\nname="Local fixture"\n'
            f'base_url="http://127.0.0.1:{server.server_port}/v1"\nwire_api="responses"\nsupports_websockets=false\n'
            '[features]\nmulti_agent=true\nremote_plugin=false\napps=false\n[agents]\nenabled=true\n'
            f'[projects.{json.dumps(str(repo))}]\ntrust_level="trusted"\n')
        worker = threading.Thread(target=server.serve_forever, daemon=True)
        worker.start()
        try:
            register(profile, env, [owner], root)
            configure_plugins(repo, [], names)
            for action, expected in [("sync", False), ("enable", True), ("raw disable", False),
                                     ("raw enable", True), ("raw upgrade", True), ("disable", False), ("enable", True)]:
                if action.startswith("raw"):
                    config = repo / ".codex/config.toml"
                    if action == "raw upgrade":
                        # Reproduce the first launch after the native package advances beyond the managed role.
                        role = next((repo / ".codex/agents").glob("*.toml"))
                        current = role.read_text()
                        body = current.split("\n", 2)[2].replace('description = "', 'description = "Superseded release. ', 1)
                        role.write_text(stamped(HEADER + body))
                    else:
                        config.write_text(plugin.set_enabled(config.read_text(), owner + "@" + MARKET, expected))
                    # The project-owned listener survives a raw toggle. Trust only that listener in this fixture.
                    c = Client(repo, env, root / "rpc.log")
                    with c.proc.stdin, c.proc.stdout, contextlib.closing(c):
                        rows = c.call("hooks/list", {"cwds":[str(repo)]})["data"][0]["hooks"]
                        listeners = [h for h in rows if "role_lifecycle.py" in h["command"]]
                        assert len(listeners) == 1, rows
                        hook = listeners[0]
                        edits = [{"keyPath": "hooks.state." + json.dumps(hook["key"]) + "." + field,
                                  "mergeStrategy": "replace", "value": value}
                                 for field, value in zip(["trusted_hash", "trusted_content_hash"], hook["currentHash"].split("/"))]
                        c.call("config/batchWrite", {"edits": edits, "reloadUserConfig": False})
                    server.fields = None
                    stopped = subprocess.run(["codex", "exec", "--ephemeral", "--json", "--sandbox", "read-only", "Inventory test."],
                                             cwd=repo, env=env, stdin=subprocess.DEVNULL, capture_output=True, timeout=60)
                    assert server.fields is None, (action, stopped.stdout.decode()[-1800:], stopped.stderr.decode()[-800:])
                    assert {p.stem for p in (repo / ".codex/agents").glob("*.toml")} == (owners if expected else set()), stopped.stdout
                else:
                    subprocess.run([sys.executable, "-B", PORT / "plugin.py", action, owner + "@" + MARKET, "--project", repo],
                                   env=env, check=True, stdout=subprocess.PIPE)
                if action == "raw upgrade":
                    assert role.read_text() == current
                client = Client(repo, env, root / "rpc.log")
                with client.proc.stdin, client.proc.stdout, contextlib.closing(client):
                    skills = client.call("skills/list", {"cwds": [str(repo)], "forceReload": True})["data"][0]["skills"]
                visible = {s["name"] for s in skills if s.get("pluginId") == owner + "@" + MARKET}
                subprocess.run(["codex", "exec", "--ephemeral", "--json", "--sandbox", "read-only", "Inventory test."],
                               cwd=repo, env=env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                               stderr=subprocess.PIPE, timeout=45, check=True)
                schema = json.dumps(server.fields)
                assert "Superseded release." not in schema
                advertised = {role for role in owners if role in schema}
                assert len(visible) == (skill_count if expected else 0), visible
                assert advertised == (owners if expected else set()), advertised
                print(f"{action} {owner}: {len(visible)} skills, {len(advertised)} native workers")
        finally:
            server.shutdown()
            worker.join()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(add_help=False)
    parser.add_argument("--native", action="store_true")
    args, rest = parser.parse_known_args()
    NATIVE = args.native
    unittest.main(argv=[__file__, *rest])
