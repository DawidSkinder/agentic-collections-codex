---
name: initializing-project-context
description: "Sets up a project's context repository — a knowledge base with named owners per project and delivery layer, one folder for all decision records, a quality gate, and a Claude Code marketplace for the project's own Markdown skills — as a local git repository it can publish to Bitbucket, GitHub or any git host after asking; connects code repositories to it, committed for the team's own repositories and local-only for a client's; and publishes a knowledge base started without a remote. Run $tsh-product-management:initializing-project-context in the folder where the project should live, or in a code repository to connect."
---

## Codex execution

- Read the inputs from the current request. Treat `$plugin:skill` references as Codex skills. Read the indicated skill's complete instructions and relevant references before applying its procedure. For an implicit-only internal contract, load it from its owning role or workflow.
- Use the session's file readers, search, patch, shell and plan tools for the equivalent upstream tools. Whenever the upstream workflow calls for the Codex user-input tool, submit exactly its original group of questions, headers, choices, descriptions and selection modes. Use the local `tsh-questions` server's `ask_user` tool whenever available, including for single workshop gates. In project setup pass the fixed group ID. Supply the offered choices only, since the form provides Other. Use accepted answers only. A refusal, cancellation or unavailable complete form stops the dependent action. When the adapter is absent, use a native structured question tool only if it represents the complete group. Never split groups, infer consent, or substitute a prose question.
- Dispatch a named TSH worker with its `<tsh-plugin>--<worker>` role and `fork_turns="none"`. The assignment is the worker's entire conversation context. Include the inputs TSH requires. Keep the main session's ownership, explicit delegation approvals, independent checks and merge order. Use the user's approved model and reasoning effort. Before dispatching a restricted role, verify its owning worker hook is trusted and active (the project hook for the repository's change reviewer). If the fresh context, role or required boundary is unavailable, stop that delegation. Use an in-chat path only where TSH permits one.
- If an example uses `$TSH_PLUGIN_ROOT` or `$TSH_SKILL_DIR`, set those variables in the same shell call from the loaded `SKILL.md` path. The skill directory contains `SKILL.md`; its grandparent is the plugin root. `$TSH_PROJECT_ROOT` is the current project's root. Resolve paths before running commands and quote them.

### Codex project-context installation

Use TSH's ownership decisions, fixed questions, original checks, local commit and push gates. The ported Product Management package supplies the company skills. Each knowledge base supplies its own shared plugin and project data.

- In New Project, after the four original project checkers pass, run `python3 "$TSH_PLUGIN_ROOT/shared/context-catalog.py" "<CONTEXT_DIR>"`, then repeat with `--check`. The bridge validates the shared plugin and writes its native catalog before the first local commit.
- Run the packaged `wire_codex.py` at the original wiring steps. The knowledge base and team-owned repositories use a project catalog, `.codex/config.toml`, and the enabled company's worker definitions under `.codex/agents/`. Include team wiring in the person's code-repository pull request. Client-local activation uses the approved knowledge-base clone, ignored project settings and ignored worker definitions. If a client tracks incompatible settings or workers, report the exact conflict. Preserve a person's explicit company-plugin opt-out.
- Teammate installation needs a reachable Git repository serving the built Codex port. The helper uses the native distribution checkout's origin or the Codex distribution URL already registered in the knowledge-base catalog. A publisher can supply it with `TSH_CODEX_DISTRIBUTION_URL` using an HTTPS or SSH Git URL. The helper checks the package on the default branch. For unpublished local work, it can cache the installed company package under private Git metadata. The scaffold's tracked project plugin continues to contain project data and shared skills only.
- During N4 or Add URL, the `remote` helper reports whether publication requires a local catalog preparation commit. Show its specific result with the branch and destination before asking P. The original `first-push --yes` command prepares the one disclosed catalog file only when required. For a person who keeps the push, print the manual commands from installation mechanics and leave them to that person. Missing distribution sources must be resolved before first publication.
- Open a fresh trusted Codex session, allow reconciliation, then check the native catalog inside each target. Verify both the shared skill, when present, and the company's project-context skills. Keep the original five-section closing report, listing native files alongside Claude files under the relevant sections. In a linked worktree the original locator can find wiring in the main checkout or default branch even when that worktree has no private plugin files. Follow its approval procedure before accessing or cloning knowledge. The original `--grant-read` changes Claude settings. Use the active Codex environment for read access.

# Initializing project context

Target: **the arguments supplied in the current request**

Three modes:

- **New project** — scaffolds `<slug>-context/`: the knowledge base (five project
  workspaces, three layer workspaces, one decisions folder, a glossary, two
  conventions, four checker scripts, a Bitbucket pipeline) and the project's Claude Code
  marketplace with the plugin `<slug>-shared`, created **empty**. Commits it locally,
  then — only if the person says yes — publishes it to an **empty** repository on the
  git host. Code repositories are optional: a lead may start alone.
- **Attach repository** — connects a code repository to an existing project: the
  marketplace, both plugins and the `tsh:project-context` block, in commit or local mode.
  The same mode connects a repository added months later, and lets each teammate
  connect a client's repository on their own machine.
- **Add URL** — gives a knowledge base started without a remote its URL, and publishes
  it after asking.

**The scaffold copies data, never logic.** The four knowledge-base skills ship in this
plugin and find the knowledge base on their own; only the checker scripts are copied,
because a pipeline must run them with no plugin installed.

## Explicit Exclusions

- No commit, branch, push or config change in a **code** repository. Files are written
  there; the person commits them (commit mode) or git never sees them (local mode).
- No push except the first push of a new knowledge base, after an explicit yes, to an
  empty remote. Never a force-push, never to a remote that already has branches.
- Nothing written outside the new `<slug>-context/`, the code repositories the person
  selected, and the per-person registry in `~/.tsh/context/`.
- No invented owners, decisions or terms. Owner fields are the person the user picks,
  or the literal placeholder `TBD — assign an owner`.
- No skill, agent or hook in the generated plugin. It is the slot for the project's own
  Markdown skills; anything every project needs the same way belongs in this marketplace.
- No decision-record skill in the scaffold — `$tsh-core:managing-decision-records` owns
  that format and `conventions/decisions.md` matches it.
- **Nothing about any client, employer or other project** reaches a generated file.

## Non-negotiable Rules

| Severity | Rule |
| --- | --- |
| MUST | Ask **only** through the Codex user-input tool, **only** the fixed calls in [the question contract](./references/question-contract.md), with its headers, questions, options and order. Context changes option labels, never the shape. A turn never ends on a prose question. |
| MUST | Run `probe.py` first and build the options from its output. Never derive name or owner yourself; offering the git identity as an option is fine, using it unpicked is not. |
| MUST | Run git only through `context_repo_git.py` (knowledge base) and `wire_codex.py` (`ls-remote` only). No other git command that changes state. |
| NEVER | Push without the person's yes to the `Push` question in this run. Without it, print the commands instead. |
| MUST | Ask, for every code repository, whether it is the client's. A client's repository is wired in **local** mode; nothing is committed or staged there. |
| NEVER | Overwrite an existing file. `scaffold.py` skips them; report every skip. |
| MUST | Run the native context catalog bridge and its `--check` validation, and the four checker scripts from `CONTEXT_DIR`, before committing. All must pass. |
| NEVER | Put a client name, an employer name or another project's details into a generated file, including as an example. |
| NEVER | Edit the `tsh:project-context` block by hand. `wire_codex.py` writes and replaces it. |
| MUST | State in the report that the **current session cannot see the new plugin** and a new session is needed. |

## Reference Loading

| Reference | Load when | Covers |
| --- | --- | --- |
| [Question contract](./references/question-contract.md) | Before every the Codex user-input tool call | Every fixed call: headers, questions, options, when a question is skipped |
| [Edge cases](./references/edge-cases.md) | `can_be_catalog` is false, the dry run prints a `!` line, or a remote is refused | Placement inside a code repository, overlap warnings, a non-empty or unreachable remote |
| [Installation mechanics](./references/installation-mechanics.md) | Before wiring, and at the report | Commit and local mode in detail, trust, what teammates do, the closing report's exact wording |

## Procedure

**Step 1 — Probe and pick the mode.** Run `python3 "$TSH_SKILL_DIR/scripts/probe.py"`
and `python3 "$TSH_PLUGIN_ROOT/shared/locate_project_context.py"`, then make call
**M** (`Mode`). Skip it when `the arguments supplied in the current request` names the mode.

### New project

**N1 — Questions.** Call **N1** (`Project`, `Owner`, `Layout`, `Layers`). The slug is
never asked: kebab-case of the name, or the probe's `folder_slug` / `parent_slug` when
an existing folder receives the knowledge base.

**N2 — Dry run.** Run

```shell
python3 "$TSH_SKILL_DIR/scripts/scaffold.py" --name "<name>" --slug <slug> \
  --owner-name "<name>" --owner-email <email> --layers <chosen…> <placement> --dry-run
```

(`--owner-tbd` for *Assign later*; no `--layers` for *None*; `<placement>` per the
`Layout` answer, as in the question contract). A `!` line is a question first, and
exit 3 means the name is taken on this machine — see
[edge cases](./references/edge-cases.md). Show the file list, then call **N2**
(`Scaffold`, `Repos`, `Client`, `Remote`).

**N3 — Scaffold, validate, commit locally.** The same command without `--dry-run`;
capture `CONTEXT_DIR` and `SLUG`. From `CONTEXT_DIR` all must pass:

```shell
python3 scripts/check_links.py && python3 scripts/check_tables.py && python3 scripts/check_decisions.py && python3 scripts/check_plugin.py
python3 "$TSH_PLUGIN_ROOT/shared/context-catalog.py" .
python3 "$TSH_PLUGIN_ROOT/shared/context-catalog.py" . --check
```

A failure is a defect in this skill's templates: report it, do not hand-patch. Then,
in this order, so the first commit carries the knowledge base's own settings and the
guide for readers who will not open Markdown:

```shell
python3 "$TSH_SKILL_DIR/scripts/render_guide_pdf.py" "<CONTEXT_DIR>"
python3 "$TSH_SKILL_DIR/scripts/wire_codex.py" --kb "<CONTEXT_DIR>" --slug <slug> --self
python3 "$TSH_SKILL_DIR/scripts/context_repo_git.py" init "<CONTEXT_DIR>"
```

`render_guide_pdf.py` exit 3 means no renderer: continue, and quote the manual command it
printed in the report.

**N4 — Remote, only with a URL.** When `Remote` carried a URL:
`python3 "$TSH_SKILL_DIR/scripts/context_repo_git.py" remote "<CONTEXT_DIR>" <URL>`.
Refused → [edge cases](./references/edge-cases.md) §"Remote refused"; continue without a
URL. Accepted → call **P** (`Push`). On `Push`:
`python3 "$TSH_SKILL_DIR/scripts/context_repo_git.py" first-push "<CONTEXT_DIR>" --yes`.
Otherwise, and for *Show me how*, print the commands from
[installation mechanics](./references/installation-mechanics.md) §"Publishing by hand".

**N5 — Wire.** Read [installation mechanics](./references/installation-mechanics.md), then
always:

```shell
python3 "$TSH_SKILL_DIR/scripts/wire_codex.py" --kb "<CONTEXT_DIR>" --slug <slug> \
  [--url <URL, only if pushed>] --self --commit <own repos…> --local <client repos…>
```

Without a pushed URL every repository is wired in local mode; say so. Confirm the project-scoped shared plugin in the knowledge base and the attached repositories with
`codex plugin list` in each folder, after the trusted project loads.

### Attach repository

**A1 — The project.** From the locator: a wired repository already has the URL — say so,
and re-running repairs the settings and the block. Otherwise call **A1** (`URL`). Then
resolve this person's clone with
`python3 "$TSH_PLUGIN_ROOT/shared/locate_project_context.py" --url <URL>`, following
`$TSH_PLUGIN_ROOT/shared/locating-project-context.md` for exit 3.

**A2 — The repository.** Call **A2** (`Client`) for the current repository, or each
selected one. Then run `python3 "$TSH_SKILL_DIR/scripts/wire_codex.py" --kb <KB> --slug
<SLUG> --url <URL>` with `--commit` or `--local`. A URL `ls-remote` cannot
reach, or a name this machine already uses for another project, stops here with nothing
written — see [edge cases](./references/edge-cases.md).

### Add URL

**U1.** The knowledge base is the session's folder (locator `SOURCE=inside`) with no
remote. Call **A1** (`URL`), then N4. After the push, re-run *Attach repository* in each
connected code repository, so its settings move from the local path to the URL.

**Last step — Report.** The sections and their exact wording are in
[installation mechanics](./references/installation-mechanics.md) §"The closing report".
Everything reported must have happened in this run.

## Self-check Before Handoff

```text
- [ ] Only the fixed the Codex user-input tool calls, with their headers, questions and option shapes
- [ ] Name and owner were picked or typed by the user; nothing inferred
- [ ] Git ran only through context_repo_git.py and wire_codex.py; nothing committed in a code repository
- [ ] Pushed only after a yes in this run, and only to an empty remote; otherwise commands printed
- [ ] Every code repository was asked about; client repositories are in local mode
- [ ] All four checker scripts and both validations passed before the local commit
- [ ] No generated file names a client, an employer or another project
- [ ] The generated plugin holds no skill; the knowledge-base skills were not copied
- [ ] The report says a new session is required, and lists what the person still has to commit or push
```
