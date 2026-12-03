"""Exercise TSH's structured human-input adapter, including a real Codex client transport."""

import argparse
import contextlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

PORT = Path(__file__).resolve().parent
SERVER = PORT / "build/plugins/tsh-product-management/shared/ask-user.mjs"
NATIVE = False


def question(header, labels, multi=False):
    return {"header": header, "question": "Choose " + header + " for the synthetic workshop.",
            "multiSelect": multi, "options": [{"label": label, "description": label + " description"} for label in labels]}


GROUP = {"group": "N1", "questions": [question("Project", ["Returns desk", "Store"]),
    question("Owner", ["Operations", "Assign later"]), question("Layout", ["Here", "New folder"]),
    question("Layers", ["Mobile", "Platform", "None"], True)]}


class Rpc:
    def __init__(self, process):
        self.p = process
        self.n = 0

    def send(self, message):
        self.p.stdin.write(json.dumps({"jsonrpc": "2.0", **message}) + "\n")
        self.p.stdin.flush()

    def call(self, method, params, interact=None):
        self.n += 1
        seq = self.n
        self.send({"id": seq, "method": method, "params": params})
        for line in self.p.stdout:
            m = json.loads(line)
            if "method" in m and "id" in m:
                if not interact:
                    raise RuntimeError("Unexpected server request " + m["method"])
                self.send({"id": m["id"], "result": interact(m)})
            elif m.get("id") == seq:
                if "error" in m:
                    raise RuntimeError(str(m["error"]))
                return m["result"]
        raise RuntimeError("Lost connection to " + method)


@contextlib.contextmanager
def process(args, **options):
    p = subprocess.Popen(args, stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, **options)
    try:
        yield Rpc(p)
    finally:
        p.stdin.close()
        p.terminate()
        try:
            p.wait(timeout=5)
        except subprocess.TimeoutExpired:
            p.kill()
            p.wait()
        p.stdout.close()


class FormTests(unittest.TestCase):
    def run_form(self, args, response, *, capabilities=None):
        with process(["node", SERVER]) as server:
            server.call("initialize", {"protocolVersion": "2025-11-25",
                "capabilities": {"elicitation": {"form": {}}} if capabilities is None else capabilities})
            self.assertEqual(server.call("tools/list", {})["tools"][0]["name"], "ask_user")
            return server.call("tools/call", {"name": "ask_user", "arguments": args}, response)

    def submitted(self, request):
        form = request["params"]["requestedSchema"]
        self.assertEqual([form["properties"][k]["title"] for k in form["required"]],
                         ["Project", "Owner", "Layout", "Layers"])
        props = form["properties"]
        layers = props["q04_choice"]["items"]["anyOf"]
        self.assertEqual([x["title"] for x in layers], ["Mobile — Mobile description",
                         "Platform — Platform description", "None — None description", "Other"])
        self.assertEqual(props["q01_choice"]["oneOf"][0]["const"], "Returns desk")
        self.assertEqual(props["q03_choice"]["description"], GROUP["questions"][2]["question"])
        self.assertEqual(form["required"], ["q01_choice", "q02_choice", "q03_choice", "q04_choice"])
        return {"action": "accept", "content": {"q01_choice": "__tsh_free_text__", "q01_other": "Acme Shop",
                "q02_choice": "Operations", "q03_choice": "Here", "q04_choice": ["Mobile", "Platform"]}}

    def assert_submitted(self, response):
        self.assertFalse(response.get("isError"))
        value = json.loads(response["content"][0]["text"])
        self.assertEqual(value["action"], "accept")
        self.assertEqual(value["answers"][0]["other"], "Acme Shop")
        self.assertEqual(value["answers"][-1]["selected"], ["Mobile", "Platform"])

    def test_submit_other_and_multiple_selections_in_one_form(self):
        self.assert_submitted(self.run_form(GROUP, self.submitted))

    def test_cancel_or_decline_never_approves(self):
        for action in ["cancel", "decline"]:
            result = self.run_form(GROUP, lambda _: {"action": action})
            self.assertEqual(json.loads(result["content"][0]["text"]), {"action": action})

    def test_unavailable_incomplete_or_invalid_shapes_never_approve(self):
        for args, caps, responder in [
            (GROUP, {}, None), (GROUP, {"elicitation": {"url": {}}}, None),
            (GROUP, None, lambda _: {"action": "accept", "content": {}}),
            ({"group": "N1", "questions": [question("Layers", ["Mobile"])]}, None, None),
            ({"group": "N1", "questions": list(reversed(GROUP["questions"]))}, None, None),
            (dict(GROUP, answers={"Project": "injected answer"}), None, None),
        ]:
            with self.subTest(args=args, caps=caps):
                r = self.run_form(args, responder, capabilities=caps)
                self.assertTrue(r["isError"])
                self.assertEqual(json.loads(r["content"][0]["text"])["action"], "unavailable")

    def test_url_without_registry_choices_and_repeated_a2_headers(self):
        for args, response in [
            ({"group": "A1", "questions": [question("URL", [])]},
             {"q01_other": "https://example.invalid/fixture.git"}),
            ({"group": "A2", "questions": [question("Client", ["Yes", "No"])] * 4},
             {"q01_choice": "Yes", "q02_choice": "No", "q03_choice": "No", "q04_choice": "Yes"}),
        ]:
            r = self.run_form(args, lambda _: {"action": "accept", "content": response})
            self.assertFalse(r["isError"])

    def test_setup_form_discloses_native_files_without_changing_the_answer(self):
        for group, header, labels in (("N2", "Scaffold", ["Create", "Stop"]),
                                      ("A2", "Client", ["Yes — our repository", "No — the client's"])):
            def decline(request):
                message = request["params"]["message"]
                for name in (".codex/config.toml", ".agents/plugins/marketplace.json",
                             ".codex/agents/tsh-product-management--discovery-analyst.toml"):
                    self.assertIn(name, message)
                options = request["params"]["requestedSchema"]["properties"]["q01_choice"]["oneOf"]
                self.assertEqual([o["const"] for o in options[:-1]], labels)
                return {"action": "decline"}
            result = self.run_form({"group": group, "questions": [question(header, labels)]}, decline)
            self.assertEqual(json.loads(result["content"][0]["text"]), {"action": "decline"})

    def test_manual_push_disposition_preserves_the_original_choice(self):
        labels = ["Push", "I'll push myself"]
        args = {"group": "P", "questions": [question("Push", labels)]}
        def manual(request):
            message = request["params"]["message"]
            self.assertNotIn("commit before", message)
            self.assertIn("publishes the existing branch", message)
            return {"action": "accept", "content": {"q01_choice": labels[1]}}
        result = self.run_form(args, manual)
        self.assertEqual(json.loads(result["content"][0]["text"])["answers"],
                         [{"header": "Push", "selected": [labels[1]]}])

    def test_engineering_can_collect_the_four_ui_inputs_without_pm(self):
        if not NATIVE:
            self.skipTest("Use --native for the standalone Engineering installation")
        import sys
        sys.path.insert(0, str(PORT / "tests"))
        from codex_fixture import MARKET, configure_plugins, profile_env, register
        owner = "tsh-product-engineering"
        with tempfile.TemporaryDirectory() as td:
            root = Path(td).resolve()
            project = root / "consumer"
            subprocess.run(["git", "init", "-q", project], check=True)
            profile, env = profile_env(root)
            (profile / "config.toml").write_text('[features]\nremote_plugin=false\napps=false\n'
                f'[projects.{json.dumps(str(project))}]\ntrust_level="trusted"\n')
            register(profile, env, [owner, "tsh-core"], root)
            configure_plugins(project, [owner, "tsh-core"], [owner, "tsh-core"])
            config = project / ".codex/config.toml"
            server = owner + "-questions"
            section = f'[plugins."{owner}@{MARKET}".mcp_servers."{server}"]\nenabled = '
            config.write_text(config.read_text().replace(section + "false", section + "true"))
            fields = ["URL", "Locale", "Auth", "Design conflict"]
            questions = [question(header, ["Pinned", "Choose another"]) for header in fields]
            with (root / "log").open("w") as log, process(["codex", "app-server"], cwd=project, env=env, stderr=log) as native:
                native.call("initialize", {"clientInfo": {"name": "engineering-form-test", "version": "1"},
                                           "capabilities": {"experimentalApi": True}})
                native.send({"method": "initialized"})
                inventory = native.call("skills/list", {"cwds":[str(project)], "forceReload":True})["data"][0]["skills"]
                enabled = {s.get("pluginId") for s in inventory}
                self.assertIn(owner + "@" + MARKET, enabled)
                self.assertNotIn("tsh-product-management@" + MARKET, enabled)
                thread = native.call("thread/start", {"cwd": str(project), "ephemeral": True,
                    "sandbox":"read-only", "approvalPolicy":"on-request"})["thread"]["id"]
                rounds = []
                def submit(request):
                    schema = request["params"]["requestedSchema"]
                    rounds.append([schema["properties"][k]["title"] for k in schema["required"]])
                    return {"action": "accept", "content": {k:"Pinned" for k in schema["required"]}}
                response = native.call("mcpServer/tool/call", {"threadId":thread, "server":server,
                    "tool":"ask_user", "arguments":{"questions":questions}}, submit)
                self.assertEqual(rounds, [fields])
                self.assertEqual([a["header"] for a in json.loads(response["content"][0]["text"])["answers"]], fields)

    def test_native_codex_elicitation_accepts_and_declines(self):
        if not NATIVE:
            self.skipTest("Use --native to run the installed Codex app-server")
        with tempfile.TemporaryDirectory() as td:
            root = Path(td).resolve()
            project = root / "repo"
            subprocess.run(["git", "init", "-q", project], check=True)
            profile = root / "profile"
            profile.mkdir()
            env = {"HOME": str(root), "CODEX_HOME": str(profile), "PATH": os.environ["PATH"]}
            (profile / "config.toml").write_text(
                'cli_auth_credentials_store="file"\n[features]\nremote_plugin=false\napps=false\n'
                f'[projects.{json.dumps(str(project))}]\ntrust_level="trusted"\n')
            plugin = "tsh-product-management"
            market = "tsh-forms-test"
            pkg = project / "package"
            (pkg / ".codex-plugin").mkdir(parents=True)
            (pkg / "shared").mkdir()
            shutil.copyfile(SERVER, pkg / "shared/ask-user.mjs")
            (pkg / "hooks").mkdir()
            shutil.copyfile(SERVER.parents[1] / "hooks/worker-roles.json", pkg / "hooks/worker-roles.json")
            # Consume the actual built manifest/stdio declaration from this checkout.
            built = PORT / "build/plugins" / plugin
            shutil.copyfile(built / ".mcp.json", pkg / ".mcp.json")
            (pkg / ".codex-plugin/plugin.json").write_text(json.dumps({
                "name": plugin, "version": "0.0.1", "description": "form fixture", "mcpServers": "./.mcp.json"}))
            catalog = project / ".agents/plugins/marketplace.json"
            catalog.parent.mkdir(parents=True)
            catalog.write_text(json.dumps({"name": market, "plugins": [
                {"name": plugin, "source": {"source": "local", "path": "./package"}}]}))
            for args in (["marketplace", "add", str(project)], ["add", plugin + "@" + market]):
                subprocess.run(["codex", "plugin", *args], cwd=project, env=env, check=True, stdout=subprocess.DEVNULL)
            with (root / "log").open("w") as log, process(["codex", "app-server"], cwd=project, env=env, stderr=log) as native:
                native.call("initialize", {"clientInfo": {"name": "tsh-forms-test", "version": "1"},
                    "capabilities": {"experimentalApi": True}})
                native.send({"method": "initialized"})
                thread = native.call("thread/start", {"cwd": str(project), "ephemeral": True,
                    "sandbox": "read-only", "approvalPolicy": "on-request"})["thread"]["id"]
                call = {"threadId": thread, "server": "tsh-questions", "tool": "ask_user", "arguments": GROUP}
                def submit(request):
                    self.assertEqual(request["method"], "mcpServer/elicitation/request")
                    return self.submitted(request)
                self.assert_submitted(native.call("mcpServer/tool/call", call, submit))
                cancelled = native.call("mcpServer/tool/call", call, lambda _: {"action": "cancel"})
                self.assertEqual(json.loads(cancelled["content"][0]["text"]), {"action": "cancel"})
                headless = native.call("thread/start", {"cwd": str(project), "ephemeral": True,
                    "sandbox": "read-only", "approvalPolicy": "never"})["thread"]["id"]
                denied = native.call("mcpServer/tool/call", dict(call, threadId=headless))
                self.assertEqual(json.loads(denied["content"][0]["text"]), {"action": "decline"})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(add_help=False)
    parser.add_argument("--native", action="store_true")
    options, rest = parser.parse_known_args()
    NATIVE = options.native
    unittest.main(argv=[__file__, *rest])
