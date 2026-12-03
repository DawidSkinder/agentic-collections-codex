"""Run authorized upstream single-turn routing cases with the installed native Codex skill descriptions."""

import argparse
import concurrent.futures
import contextlib
import json
import re
import subprocess
import tempfile
from pathlib import Path

from codex_fixture import (
    MARKET,
    MODEL,
    ROOT,
    Client,
    configure_plugins,
    grant_fixture_login,
    profile_env,
    register,
    trust_routing,
)


def evaluate(case, repo, env, output):
    selected = {Path(p).name for p in case["plugins"]}
    with contextlib.closing(Client(repo, env, output / "codex.log")) as client:
        skills = client.call("skills/list", {"cwds": [str(repo)], "forceReload": True})[
            "data"
        ][0]["skills"]
        catalog = {
            s["name"]
            for s in skills
            if (s.get("pluginId") or "").endswith("@" + MARKET)
        }
        expected = {
            p.name + ":" + s.parent.name
            for p in (ROOT / "plugins").iterdir()
            if p.name in selected
            for s in p.glob("skills/*/SKILL.md")
            if not (
                "user-invocable: false" in s.read_text().split("---", 2)[1]
                and "disable-model-invocation: true" in s.read_text().split("---", 2)[1]
            )
        }
        if catalog != expected:
            raise RuntimeError(
                f"Incorrect test catalog, missing {expected - catalog}, extra {catalog - expected}"
            )
        params = {
            "cwd": str(repo),
            "model": MODEL,
            "allowProviderModelFallback": False,
            "ephemeral": True,
            "approvalPolicy": "never",
            "sandbox": "read-only",
            "developerInstructions": "This is a one-turn skill routing evaluation. Use only the Skill tool to invoke the skill(s) you would use for the user's task, by their installed names. If none applies, finish without a call. Do not execute the underlying task. Stop after selecting.",
            "dynamicTools": [
                {
                    "type": "function",
                    "name": "Skill",
                    "description": "Invoke an installed skill by name.",
                    "inputSchema": {
                        "type": "object",
                        "properties": {"skill": {"type": "string"}},
                        "required": ["skill"],
                        "additionalProperties": False,
                    },
                }
            ],
        }
        session = client.call("thread/start", params)
        assert session["model"] == MODEL, session["model"]
        client.call(
            "turn/start",
            {
                "threadId": session["thread"]["id"],
                "effort": "xhigh",
                "input": [{"type": "text", "text": case["execution"]["prompt"]}],
            },
        )
        calls = []
        while True:
            msg = client.read()
            method, info = msg.get("method"), msg.get("params", {})
            if "id" in msg and method:
                if method != "item/tool/call" or info["tool"] != "Skill":
                    raise RuntimeError(f"Unexpected interactive tool {method}")
                skill = info["arguments"]["skill"].lstrip("$")
                if ":" not in skill:
                    matches = [s for s in catalog if s.split(":")[-1] == skill]
                    if len(matches) == 1:
                        skill = matches[0]
                calls.append(skill)
                client.send(
                    {
                        "id": msg["id"],
                        "result": {
                            "success": skill in catalog,
                            "contentItems": [
                                {
                                    "type": "inputText",
                                    "text": "Selection recorded. Finish the evaluation.",
                                }
                            ],
                        },
                    }
                )
            if method == "turn/completed":
                if info["turn"]["status"] != "completed":
                    raise RuntimeError(str(info["turn"].get("error")))
                break
        trace = [json.dumps({"skill": s}) for s in calls]
        passed = {}
        for grade in case["graders"]:
            if grade["type"] == "regex":
                result = bool(re.search(grade["pattern"], "\n".join(trace)))
                if grade.get("match") == "not_contains":
                    result = not result
            else:
                count = sum(
                    bool(re.search(grade["input_match"], action)) for action in trace
                )
                result = grade.get("min", 1) <= count <= grade.get("max", float("inf"))
            passed[grade["name"]] = result
        return {
            "case": case["name"],
            "skills": calls,
            "graders": passed,
            "pass": all(passed.values()) and all(s in catalog for s in calls),
        }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--results", type=Path, required=True)
    parser.add_argument("--jobs", type=int, default=3)
    parser.add_argument(
        "--case",
        dest="selected",
        action="append",
        help="run a named upstream case (repeatable)",
    )
    args = parser.parse_args()
    args.results.mkdir(parents=True, exist_ok=True)
    cases = json.loads(
        subprocess.check_output(
            [
                "ruby",
                "-ryaml",
                "-rjson",
                "-e",
                'paths = Dir.glob("evals/**/case.yaml").reject { |p| p.split("/").include?("results") }; '
                'puts JSON.generate(paths.sort.map { |p| YAML.safe_load(File.read(p)) })',
            ],
            cwd=ROOT,
        )
    )
    cases = [case for case in cases if "routing" in case["tags"]]
    if args.selected:
        unknown = set(args.selected) - {case["name"] for case in cases}
        if unknown:
            parser.error(f"unknown cases {sorted(unknown)}")
        cases = [case for case in cases if case["name"] in args.selected]
    names = [
        e["name"]
        for e in json.loads((ROOT / ".agents/plugins/marketplace.json").read_text())[
            "plugins"
        ]
    ]
    with tempfile.TemporaryDirectory(prefix="tsh-routing-") as tmp:
        base = Path(tmp).resolve()
        profile, env = profile_env(base)
        repos = {}
        for case in cases:
            key = tuple(sorted(Path(p).name for p in case["plugins"]))
            if key not in repos:
                repo = base / ("group-" + str(len(repos)))
                subprocess.run(["git", "init", "-q", str(repo)], check=True)
                configure_plugins(repo, key, names)
                repos[key] = repo
        config = (
            'model="'
            + MODEL
            + '"\nmodel_reasoning_effort="xhigh"\ncli_auth_credentials_store="file"\n[features]\napps=false\nremote_plugin=false\nshell_tool=false\n[agents]\nenabled=false\n'
        )
        (profile / "config.toml").write_text(
            config
            + "".join(
                f'[projects.{json.dumps(str(r))}]\ntrust_level="trusted"\n'
                for r in repos.values()
            )
        )
        register(profile, env, names, base)
        hooks = trust_routing(
            profile, env, list(repos.values()), args.results / "codex.log"
        )
        print("Trusted routing supplements:", hooks, flush=True)
        auth = grant_fixture_login(profile)
        try:
            with concurrent.futures.ThreadPoolExecutor(
                max_workers=args.jobs
            ) as executor:
                futures = {
                    executor.submit(
                        evaluate,
                        c,
                        repos[tuple(sorted(Path(p).name for p in c["plugins"]))],
                        env,
                        args.results,
                    ): c["name"]
                    for c in cases
                    if not (args.results / (c["name"] + ".json")).is_file()
                }
                for future in concurrent.futures.as_completed(futures):
                    name = futures[future]
                    try:
                        result = future.result()
                    except (
                        AssertionError,
                        KeyError,
                        OSError,
                        RuntimeError,
                        ValueError,
                    ) as error:
                        # The JSON files are publishable CI artifacts. Provider errors
                        # can contain account details and belong in the local log.
                        with (args.results / "codex.log").open("a") as log:
                            print(f"{name}: {error}", file=log)
                        result = {"case": name, "error": "Routing failed; see the local codex.log."}
                    (args.results / (name + ".json")).write_text(
                        json.dumps(result, indent=2) + "\n"
                    )
                    print(name, result.get("pass", result.get("error")), flush=True)
        finally:
            auth.unlink(missing_ok=True)
    results = [
        json.loads((args.results / (c["name"] + ".json")).read_text()) for c in cases
    ]
    print(sum(r.get("pass", False) for r in results), "of", len(cases), "passed")
    return int(any(not r.get("pass") for r in results))


if __name__ == "__main__":
    raise SystemExit(main())
