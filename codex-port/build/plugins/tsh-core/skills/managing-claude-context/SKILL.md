---
name: managing-claude-context
description: "Set up and maintain the repository context Codex reads, including root and nested AGENTS.md, on-demand rules, a domain dictionary and the decision-record index. Use for bootstrap, context drift, migrating repository instructions, or splitting a growing monorepo's instructions by ownership. Trigger on: setting up Claude Code in a new repository, a `CLAUDE.md` grown past 200 lines or gone stale, Claude repeatedly ignoring a convention, a monorepo needing nested `CLAUDE.md` files or path-scoped rules, indexing decision records, migrating instructions from GitHub Copilot or Cursor, or any request to audit what loads into Claude's context."
---

## Codex execution

- Read the inputs from the current request. Treat `$plugin:skill` references as Codex skills. Read the indicated skill's complete instructions and relevant references before applying its procedure. For an implicit-only internal contract, load it from its owning role or workflow.
- Use the session's file readers, search, patch, shell and plan tools for the equivalent upstream tools. Whenever the upstream workflow calls for the Codex user-input tool, submit exactly its original group of questions, headers, choices, descriptions and selection modes. Use the local `tsh-questions` server's `ask_user` tool whenever available, including for single workshop gates. In project setup pass the fixed group ID. Supply the offered choices only, since the form provides Other. Use accepted answers only. A refusal, cancellation or unavailable complete form stops the dependent action. When the adapter is absent, use a native structured question tool only if it represents the complete group. Never split groups, infer consent, or substitute a prose question.
- Dispatch a named TSH worker with its `<tsh-plugin>--<worker>` role and `fork_turns="none"`. The assignment is the worker's entire conversation context. Include the inputs TSH requires. Keep the main session's ownership, explicit delegation approvals, independent checks and merge order. Use the user's approved model and reasoning effort. Before dispatching a restricted role, verify its owning worker hook is trusted and active (the project hook for the repository's change reviewer). If the fresh context, role or required boundary is unavailable, stop that delegation. Use an in-chat path only where TSH permits one.
- If an example uses `$TSH_PLUGIN_ROOT` or `$TSH_SKILL_DIR`, set those variables in the same shell call from the loaded `SKILL.md` path. The skill directory contains `SKILL.md`; its grandparent is the plugin root. `$TSH_PROJECT_ROOT` is the current project's root. Resolve paths before running commands and quote them.

# Codex host mapping

Apply the complete TSH procedure below. Resolve the active project instruction file using Codex precedence, including an existing override or a configured fallback. Inventory the original Claude files as well as native Codex instructions. Preserve the upstream attachment and owner-managed blocks. In client-local mode keep team-tracked instructions untouched.

Run `codex debug prompt-input` from the actual working directory before and after the change. Inspect the active configuration and compare the rendered instructions with the source files. Codex loads nested instructions along the path to the working directory. For read-triggered Claude rules, retain each source rule and its glob, and put an explicit conditional pointer in the owning instruction file. Verify the pointer and glob against the real tree. The references' Claude-only loader, import syntax, menus and commands map to that procedure. Obtain authorization where project policy reserves instruction edits.

## TSH procedure and acceptance checks


# Managing Claude Context

Puts a repository's conventions where Claude Code will actually load them, and
keeps them true as the code changes. The mechanics below are dictated by Claude
Code's own loading rules — what loads at launch, what loads on demand, and what
silently never loads at all — not by preference.

**The failure this skill exists to prevent is a context file nobody can trust.** A
`AGENTS.md` that states a build command which no longer works is worse than no
file: the model follows it confidently and the reader stops checking.

> **Scope boundary.** This skill owns the **memory layer**: `AGENTS.md` root and
> nested, `.claude/rules/`, and the decision-record index. **If you are building a
> skill, subagent, hook or plugin, this is the wrong skill — use
> [`authoring-claude-extensions`](../authoring-claude-extensions/SKILL.md).** This one
> routes work to those primitives and hands off; it does not author them.

## When to Use

- A repository has no `AGENTS.md` and Claude keeps re-deriving the same conventions
- `AGENTS.md` has grown past 200 lines, or covers areas the current task never touches
- Claude repeatedly ignores a convention the team considers settled
- A project has grown into a monorepo and one root file no longer fits
- Architecture decisions exist but Claude never finds them
- Instructions need migrating from GitHub Copilot, Cursor, or an `AGENTS.md`
- Conventions changed and nobody updated the memory files

## Applicability and Precedence

Read what already loads before writing anything. An existing `AGENTS.md` is a
statement of team intent, not a draft to overwrite. Where a repository already has a
documentation or ADR convention, that convention wins over this skill's defaults.

`docs/decisions/` is this skill's **default** location for decision records, not a
requirement of Claude Code. A repository that already keeps ADRs elsewhere keeps
them there; only the index wiring described below is non-negotiable.

**Claude Code's own documentation outranks this skill.** Loading rules, glob budgets
and command behaviour ship on Claude Code's release cadence, and every reference here
is a snapshot with its sources and a verification date at the bottom. Where the two
disagree, follow the docs and fix the reference.

## Explicit Exclusions

This skill does not:

- write or edit product code, configuration logic, tests, or infrastructure
- decide what a convention *should be* — it records conventions the team already
  holds, and asks when a convention is ambiguous rather than inventing one
- author the prose inside a decision record; it defines the index and the wiring
  only, and hands the writing to
  [`writing-technical-documents`](../writing-technical-documents/SKILL.md)
- make an architectural decision, or mark an ADR accepted or superseded — that is a
  human call recorded after the fact
- configure permissions, hooks, or MCP servers
- write to `~/.claude/` or any path outside the repository without being asked

When a convention cannot be stated without a decision nobody has made, stop and name
the decision instead of writing a plausible rule.

## Non-negotiable Rules

| Severity | Rule |
| --- | --- |
| MUST | Inventory what already loads before writing — run `codex debug prompt-input` and read every file it lists under **rendered project instructions**. |
| MUST | Verify every command, path, version and convention against the source before writing it into a memory file. |
| NEVER | Write a fact Claude can derive from the codebase — directory listings, dependency inventories, generated architecture overviews. |
| MUST | Exempt a domain dictionary from the rule above — it comes from the client, not the code, and may deliberately contradict it on a live project. |
| MUST | Write a domain dictionary's pointer in backticks as `` `docs/domain-dictionary.md` ``, never a bare `@` import. |
| NEVER | Inline the full domain dictionary into any `AGENTS.md` — the root vocabulary block stays ~15 lines; the artifact lives once, on demand. |
| MUST | Keep every `AGENTS.md` under 200 lines, root and nested alike. Adherence drops as the file grows. |
| MUST | Make each layer point downward to the next instead of inlining it. |
| MUST | Move any multi-step procedure out of `AGENTS.md` into a skill. `AGENTS.md` holds facts, not workflows. |
| MUST | Route creation-time guidance to a skill, never a path-scoped rule. A rule fires only when Claude **reads** a matching file, so guidance for authoring a file that does not exist yet never loads when it is needed. Ask *when* the guidance is needed, not only what it is about. |
| MUST | Give every rule in `.claude/rules/` a `paths:` glob unless it genuinely applies to every session — a rule without one costs every session, forever. |
| MUST | Confirm every `paths:` glob matches at least one file that exists today. Zero matches means either a broken pattern or creation-time guidance in the wrong layer; a rule that never fires is indistinguishable from one never written. |
| MUST | Write the decision index reference in backticks as `` `docs/decisions/README.md` ``. Written bare with a leading `@` it becomes an import and loads the whole index at launch. |
| MUST | Give the decision index four columns — path, tags, one-line description, status. Tags carry the routing; an index without them is a list nothing can search. |
| MUST | Write the status filter into the artifacts you generate — the `AGENTS.md` pointer sentence and the index header must both say that only `Accepted` records bind. This skill runs occasionally; the generated text is what reaches every session. |
| MUST | Treat `Accepted` as the only binding status when reading decisions yourself. Other statuses are history — read them to avoid re-proposing a rejected option, never as a current constraint, and never read a `Superseded` record without its successor. |
| NEVER | Use `@path` imports to reduce context. Imports load in full at launch; they organise, they never save. |
| MUST | Split downward into a nested `AGENTS.md` once the root file grows per-package or per-subsystem sections. |
| NEVER | Overwrite an existing `AGENTS.md` wholesale. Revise in place and report what changed and why. |
| NEVER | Remove, edit, move or summarise a block fenced by `<!-- tsh:<name> START` … `<!-- tsh:<name> END -->`, in `AGENTS.md` or `CLAUDE.local.md`. A TSH tool owns it and rewrites it itself; keep it byte for byte when trimming, and count its lines against the 200-line target like any other. |
| MUST | Confirm what actually loaded with `codex debug prompt-input` before reporting the work finished. |

## Reference Loading

| Reference | Load when | Covers |
| --- | --- | --- |
| [Choosing the layer](./references/choosing-the-layer.md) | Before writing or moving any instruction, every time | The four layers and the predicate for each; the timing test that separates a rule from a skill; the import, `/compact` and read-not-write traps; when to hand off to `authoring-claude-extensions` |
| [Writing AGENTS.md](./references/writing-claude-md.md) | Creating or trimming a root or nested `AGENTS.md` | The content contract, the 200-line target, what to cut, section order, `AGENTS.md` interop |
| [Writing path-scoped rules](./references/writing-path-scoped-rules.md) | Recording a convention that applies to some files but not all | `.claude/rules/` mechanics, `paths:` globs, brace-expansion budget, the unescaped-`[` trap, the zero-match check, sharing rules by symlink |
| [Monorepos and scale](./references/monorepos-and-scale.md) | The repo has packages or subsystems with different owners | Nested `AGENTS.md` vs. path-scoped rules by ownership, the split trigger, start directory, `claudeMdExcludes`, per-directory skills |
| [Indexing decision records](./references/indexing-decision-records.md) | Wiring ADRs into context, or decisions exist but go unread | `docs/decisions/` layout, the index schema, the `Accepted`-only binding rule and how to propagate it, the backtick-not-import wiring |
| [Adopting a domain dictionary](./references/adopting-a-domain-dictionary.md) | A domain dictionary or glossary is being adopted, or the repository already has one | The two-tier projection, the backtick rule, monorepo slicing, the inbox, provenance, the derivable-fact carve-out |
| [Bootstrapping a repository](./references/bootstrapping-a-repository.md) | Step 1 found no existing context files | The inspection order, `/init` and `/import`, migrating from Copilot or Cursor |
| [Auditing for drift](./references/auditing-for-drift.md) | Step 1 found existing context files | Verifying each claim against current code, pruning, `/doctor`, the `InstructionsLoaded` and `Stop` hooks |

## Procedure

**Step 1 — Inventory what already loads, then branch.** Run `codex debug prompt-input` and read
every file listed under **rendered project instructions**. Then look for what `codex debug prompt-input` cannot show
because it has not loaded yet: nested `AGENTS.md` files, `.claude/rules/`,
`AGENTS.md`, `.github/copilot-instructions.md`, `.cursor/rules/`. Report the
inventory before changing anything.

- **Nothing found** → read
  [`bootstrapping-a-repository.md`](./references/bootstrapping-a-repository.md).
- **Something found** → read
  [`auditing-for-drift.md`](./references/auditing-for-drift.md). Do not treat an
  existing file as a blank page.

**Step 2 — Choose the layer for every fact.** Read
[`choosing-the-layer.md`](./references/choosing-the-layer.md) **before writing any
file**. Each candidate instruction goes to exactly one layer, and the wrong layer is
the most common and most expensive mistake here: a convention placed in the root
file taxes every session forever, and a procedure placed there is ignored anyway.

**Step 3 — Gather and verify.** Read the build files, CI configuration, test setup
and a representative slice of source. Run the commands you intend to document.
Confirm every path exists. A convention you inferred from one file is a guess —
check a second, or ask.

**Step 4 — Write the layers, thin, pointing downward.** Root `AGENTS.md` orients and
points. Conventions go to `.claude/rules/` with `paths:`. Area-owned conventions go
to a nested `AGENTS.md` in the directory that owns them. If the repository has
packages or subsystems, read
[`monorepos-and-scale.md`](./references/monorepos-and-scale.md) **before deciding
between a rule and a nested file** — the deciding question is ownership, not count.
Adopting or maintaining a domain dictionary follows this same shape; read
[`adopting-a-domain-dictionary.md`](./references/adopting-a-domain-dictionary.md)
first.

**Step 5 — Wire the decision index.** If decision records exist or are wanted, read
[`indexing-decision-records.md`](./references/indexing-decision-records.md) and
create or update `docs/decisions/README.md`, then reference it from root `AGENTS.md`
in backticks. Both the pointer and the index header must state that only `Accepted`
records bind — that sentence is how the rule reaches sessions this skill never runs
in. Write the index rows only; the record format and status lifecycle belong to
[`managing-decision-records`](../managing-decision-records/SKILL.md), and status is
a human decision.

**Step 6 — Verify what actually loads.** Start a session and run `codex debug prompt-input`. Confirm
the files you expect appear under **rendered project instructions** and the ones you scoped are
absent until a matching file is read.

## Self-check Before Handoff

Answer each line before reporting the work finished. Any "no" sends you back.

```text
- [ ] `codex debug prompt-input` was run at the start and again at the end
- [ ] Every command, path and version was executed or checked against the source
- [ ] No root or nested AGENTS.md exceeds 200 lines
- [ ] Nothing was written that Claude could derive from the codebase
- [ ] Every rule in .claude/rules/ has paths:, or justifies loading every session
- [ ] Every paths: glob was expanded against the tree and matches at least one file
- [ ] No creation-time guidance was left in a rule — it was routed to a skill
- [ ] The decision index is referenced in backticks, with no bare @ import anywhere
- [ ] No multi-step procedure was left in a AGENTS.md
- [ ] An existing AGENTS.md was revised in place, and the changes were reported
- [ ] Every convention written down is one the team holds, not one I invented
```
