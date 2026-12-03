# TSH Agentic Collections for Codex

This repository ships the Codex port of The Software House's Agentic Collections. Use [README.md](README.md) for installing the collection and starting a workflow. [CLAUDE.md](CLAUDE.md) records TSH's original source conventions. Use the commands and instruction paths for Codex below when working in this distribution.

## Running a workflow

Use the installed skill by its plugin-qualified name, for example `$tsh-product-management:explore-materials`. Follow its full procedure, named worker assignments, review sequence, stopping conditions, and ownership of outputs. Dispatch named workers in fresh context as specified by their skill. Project instructions apply in the repository where the work is being done.

Trusting a hook enables its check. Workflow decisions belong to the person running the workflow. Preserve TSH's question groups, choices, and records of acceptance or revision. The business-analysis workshop records approval before the action it unlocks. A Jira push requires the approved target project and scope. If the required approval, form, or trusted guard is unavailable, stop at the step that requires it.

## Finding and changing the source

- TSH's shared sources are under `plugins/`, with repository tooling in `.claude/`, templates in `templates/` and original routing cases in `evals/routing/`. Consult the applicable source conventions and hard rules in [CLAUDE.md](CLAUDE.md) before changing these files. Each skill, role and plugin keeps its upstream identity.
- Codex translations, adapters and tests live under `codex-port/`. Change their source, then regenerate the packaged files in `codex-port/build/` and the installed role definitions in `.codex/agents/`. The project discovers its marketplace in `.agents/plugins/` and its contributor skills in `.agents/skills/`.
- Before creating an upstream component, use `$contributing-a-plugin-component`. A stack plugin owns technology-dependent guidance. A discipline plugin owns the outcome for its role. A proposal for `tsh-core` must meet TSH's admission and evidence rules. Ties go to the discipline. Preserve TSH's naming, disclosure of routing cost and same-plugin file-link rules.
- Read the matching source rules explicitly. For skills and worker definitions, use [authoring skills](.claude/rules/authoring-skills.md) and [authoring agents](.claude/rules/authoring-agents.md). For packaging or scope, use [manifests](.claude/rules/plugin-manifests-and-marketplace.md), [core admission](.claude/rules/core-plugin-admission.md) and [stack conventions](.claude/rules/stack-plugin-conventions.md) as applicable. For changes to evaluations, knowledge-base wiring or the website, consult [evals](.claude/rules/plugin-evals.md), [project context](.claude/rules/project-context-contract.md), [website](.claude/rules/website.md) or [docs synchronization](.claude/rules/website-docs-sync.md).
- For repository-specific instructions, check the active `AGENTS.override.md` or `AGENTS.md` from the repository root through the working directory. Before editing a different subtree, read its applicable local instructions. `codex debug prompt-input` shows what the current Codex session would receive. Keep any existing owner-managed project-context pointers and client-local wiring under their original ownership.

## Verification and release

After changing the port, run these from the distribution root:

```sh
python3 -B codex-port/build.py --agents-for .
python3 -B codex-port/test-port.py
```

Use the [port guide](codex-port/README.md) for the affected native checks and the authorized real-model routing runner. For upstream changes, run the applicable source checks and use `$releasing-a-plugin-change` before committing a plugin release. It owns versioning, changelog and announcement rules. Port-only changes use the generated package fingerprint. Before opening a pull request on changes covered by the repository review hook, run the independent `change-reviewer` role and fix or answer its findings.
