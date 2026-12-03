# TSH Agentic Collections for Codex

A standalone Codex port of The Software House’s Agentic Collections. This repository includes the upstream workflow sources, the port builder, 16 ready-built plugins, 19 native role definitions, and the fixture tests. The port follows TSH’s workflow steps and human approval gates. Its verification report describes tested paths and host differences. [Upstream project](https://github.com/TheSoftwareHouse/agentic-collections) · [Upstream revision](https://github.com/TheSoftwareHouse/agentic-collections/tree/c6abe8ec81c7e538263425d616d98f66bee65c70) · [MIT license](LICENSE)

[AGENTS.md](AGENTS.md) contains the project instructions Codex loads. [CLAUDE.md](CLAUDE.md) is the original TSH source guidance.

## Open in Codex

1. Clone this repository and open its root folder as a trusted local Codex project. If you received a ZIP, extract it, open a terminal in the extracted folder and run `git init` once. The repository-level review hooks use Git.
2. Start a fresh Codex chat in the project. Review the project hooks when Codex prompts for trust. Its marketplace, plugins and roles are already included. Codex lists 65 skills. TSH’s remaining skill is a private UI reviewer contract.
3. Start a workflow by name. For example, put your workshop notes in `specifications/inputs/workshop.md` and enter the following in Codex.

```text
$tsh-product-management:explore-materials specifications/inputs/workshop.md
```

Git, Python 3.11 or later, Node.js and a Codex client with project plugins, hooks, custom roles and interactive forms are required for the full port. Connect external services using your own account when a workflow needs them. Hook trust, account sign-in and approval for a particular Jira push are separate decisions.

## Use a plugin in another project

For a standalone installation in another repository, make this catalog available to Codex once with `codex plugin marketplace add .` from this distribution. Then use the port’s project activation command for a trusted target repository. The command keeps that project’s plugin setting and worker files together. Start a fresh Codex chat in the target project after changing its configuration.

```sh
python3 codex-port/plugin.py enable tsh-product-management --project "/path/to/project"
python3 codex-port/plugin.py disable tsh-product-management --project "/path/to/project"
```

Trust the TSH project worker hook when Codex prompts. After a native toggle or upgrade it synchronizes owned roles and stops a session whose role list is stale. Open a fresh chat after that message. To synchronize before opening a chat, or when the hook is untrusted, run `python3 codex-port/plugin.py sync tsh-product-management --project "/path/to/project"` before opening the next chat. Codex loads project worker files separately from its plugin switches. The TSH project-context setup handles its own repository wiring and preserves the original team and client-local ownership choices. [Port guide](codex-port/README.md)

When project-context setup connects a repository, that repository's marketplace supplies Product Management to its teammates. The setup keeps one active copy even if the standalone marketplace is registered. After an update, the trusted project worker hook uses the installed company release on the next launch. The same `sync` command is available for explicit reconciliation.

## Verify or rebuild

From the repository root, run the following to rebuild the included plugins from their source and check the port contracts.

```sh
python3 codex-port/build.py --agents-for .
python3 codex-port/test-port.py
```

The Codex adapters live in `codex-port/`. The upstream workflows and templates live in `plugins/`. The original GitHub Actions definitions are preserved in `codex-port/upstream-ci/`. The active GitHub workflows check the upstream source and website, rebuild the Codex distribution, and run routing evaluations on eligible pull requests with the corresponding credentials. [Port guide](codex-port/README.md) · [Verification and known differences](codex-port/VERIFICATION.md) · [Original TSH README](UPSTREAM-README.md)
