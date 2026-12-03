# TSH Agentic Collections for Codex

A standalone Codex port of The Software House’s Agentic Collections. This repository includes the upstream workflow sources, the port builder, 16 ready-built plugins, 19 native role definitions, and the fixture tests. It preserves the collection’s workflows and human approval gates. [Upstream project](https://github.com/TheSoftwareHouse/agentic-collections) · [Upstream revision](https://github.com/TheSoftwareHouse/agentic-collections/tree/c6abe8ec81c7e538263425d616d98f66bee65c70) · [MIT license](LICENSE)

## Open in Codex

1. Clone this repository and open its root folder as a trusted local Codex project. If you received a ZIP, extract it, open a terminal in the extracted folder and run `git init` once. The repository-level review hooks use Git.
2. Start a fresh Codex chat in the project. Review the project hooks when Codex prompts for trust. Its marketplace, plugins and roles are already included. Codex lists 65 skills. TSH’s remaining skill is a private UI reviewer contract.
3. Start a workflow by name. For example, put your workshop notes in `specifications/inputs/workshop.md` and enter the following in Codex.

```text
$tsh-product-management:explore-materials specifications/inputs/workshop.md
```

Git, Python 3.11 or later, Node.js and a Codex client with project plugins, hooks, custom roles and interactive forms are required for the full port. Connect external services using your own account when a workflow needs them. Hook trust, account sign-in and approval for a particular Jira push are separate decisions.

## Verify or rebuild

From the repository root, run the following to rebuild the included plugins from their source and check the port contracts.

```sh
python3 codex-port/build.py --agents-for .
python3 codex-port/test-port.py
```

The Codex adapters live in `codex-port/`. The upstream workflows and templates live in `plugins/`. The original GitHub Actions definitions are preserved in `codex-port/upstream-ci/`. The active GitHub workflow checks the prebuilt Codex distribution. [Port guide](codex-port/README.md) · [Verification and known differences](codex-port/VERIFICATION.md) · [Original TSH README](UPSTREAM-README.md)
