---
name: init
description: "Set up the repository context Codex loads, connect the decision-record index, and capture existing project checks when the engineering plugin is available. Use on explicit request to initialize or repair project context."
---

## Codex execution

- Read the inputs from the current request. Treat `$plugin:skill` references as Codex skills. Read the indicated skill's complete instructions and relevant references before applying its procedure.
- Use the session's file readers, search, patch, shell and plan tools for the equivalent upstream tools. Whenever the upstream workflow calls for the Codex user-input tool, submit exactly its original group of questions, headers, choices, descriptions and selection modes. Use the local `tsh-core-questions` server's `ask_user` tool whenever available, including for single workshop gates. In project setup pass the fixed group ID. Supply the offered choices only, since the form provides Other. Use submitted answers for approvals. A decline grants no approval. For advisory discovery, follow the original workflow’s explicit declined-answer branch, if it has one. Cancellation or an unavailable complete form leaves the dependent step pending. When the adapter is absent, use a native structured question tool only if it represents the complete group. Never split groups, infer consent, or substitute a prose question.
- Dispatch a named TSH worker with its `<tsh-plugin>--<worker>` role and `fork_turns="none"`. The assignment is the worker's entire conversation context. Include the inputs TSH requires. Keep the main session's ownership, explicit delegation approvals, independent checks and merge order. Use the user's approved model and reasoning effort. Dispatch only when its plugin appears in this session’s enabled skill catalog and the project role matches the installed package. If stale, synchronize and reopen the project. Before dispatching a restricted role, verify its owning worker hook is trusted and active (the project hook for the repository's change reviewer). If the fresh context, role or required boundary is unavailable, stop that delegation. Use an in-chat path only where TSH permits one.
- If an example uses `$TSH_PLUGIN_ROOT` or `$TSH_SKILL_DIR`, set those variables in the same shell call from the loaded `SKILL.md` path. The skill directory contains `SKILL.md`; its grandparent is the plugin root. `$TSH_PROJECT_ROOT` is the current project's root. Resolve paths before running commands and quote them.

# Init

The one command that takes a repository from any starting state — nothing, a
partial setup, or a drifted one — to a complete, wired set of context primitives:
a root `AGENTS.md` (nested ones where ownership demands), conditional pointers to scoped rules, a decision-record archive with its index, and a maintenance
section telling every future session which skill keeps each artifact true.

**The failure this skill exists to prevent is a half-initialized repository.** A
`AGENTS.md` with no decision index, an ADR directory nothing references, a setup
done once with no note saying how it is maintained — each looks finished and
quietly stops paying off.

> **Scope boundary.** This skill owns the **sequence and the wiring** — which
> skill runs when, and the maintenance section in `AGENTS.md`. Every rule about
> the artifacts themselves belongs to the owning skill:
> [`managing-claude-context`](../managing-claude-context/SKILL.md) for the memory
> layer, [`managing-decision-records`](../managing-decision-records/SKILL.md) for
> record format and lifecycle. This skill loads their rules; it never restates
> them. Step 4 hands off to a skill of another plugin when it is installed, and
> that skill's rules, not this one's, govern what it runs and writes.

Resolve the active project instruction file before reading or editing `AGENTS.md`. Obtain authorization wherever the project reserves instruction edits. In client-local mode keep team-tracked instructions untouched. At each directory from the repository root to the working directory, Codex selects the first nonempty `AGENTS.override.md`, `AGENTS.md`, or configured fallback in order. Respect existing overrides, links and fallback ownership. For work in another subtree, inspect the applicable chain there. Retain TSH's fenced blocks byte for byte in every source file, including the original team or client-local Claude pointer.

Keep the rule text with its original owner. Put the matching path patterns and a direction to read the rule in the applicable project instruction file. For an existing TSH rule, preserve the source, path and `paths:` frontmatter. Codex requires an explicit read for such a rule.

## When to Use

- A user runs `$tsh-core:init` — this skill is user-invoked only and never loads
  by description match
- Setting up a repository for the first time, or re-running after a template or
  fork left context files describing the wrong project
- A repository whose setup is partial or drifted — running init again is repair,
  not a rewrite

## Applicability and Precedence

Everything `managing-claude-context` and `managing-decision-records` state about
precedence applies unchanged here: an existing `AGENTS.md` is revised in place, an
existing ADR convention and location win over the defaults, and Codex's own
documentation outranks all of it. Init adds one thing — it is safe to run
repeatedly, and a second run must converge to "nothing to do", never re-create
what the first run built.

## Explicit Exclusions

This skill does not:

- restate, soften or override any rule owned by the skills it orchestrates — with
  one addition of its own, marked in the rules table: the decision index is always
  left in place
- write or edit product code, configuration logic, tests, or infrastructure
- invent a convention or a decision — it records what exists and asks about the
  rest
- write a decision record's body, or set a status — it proposes candidates and
  hands the writing to [`managing-decision-records`](../managing-decision-records/SKILL.md)
- install plugins, configure permissions, or write outside the repository

## Non-negotiable Rules

| Severity | Rule |
| --- | --- |
| MUST | Execute `managing-claude-context`'s procedure in full as Step 1, starting with its inventory. Init never writes before that audit has run. |
| NEVER | Overwrite an existing `AGENTS.md` wholesale. Revise in place and report what changed. (Owned by `managing-claude-context`; restated because it blocks.) |
| MUST | Read the owning skill's `SKILL.md` before touching its artifact — never work its area from memory. |
| MUST | Leave the repository with a decision index — `docs/decisions/README.md`, or the existing archive location — even when no decision has been recorded yet. An empty indexed archive is the correct starting state. (Init's own rule, not the owner's: `managing-claude-context` wires an index only where records exist or are wanted; a bootstrap counts as wanting one.) |
| NEVER | Invent a decision record to fill an empty archive. Propose candidates in the report; a human confirms and `managing-decision-records` governs the writing. |
| MUST | Wire the maintenance section into root `AGENTS.md` exactly per `./references/wiring-tsh-core-skills.md` — conditional phrasing, every path in backticks, never a leading `@`. |
| MUST | In Step 4, invoke the capturing skill when it is installed and never do its work by hand; when it is absent, say so in the report. |
| MUST | End with a report of what was created, what was repaired and what was left alone, and flag the result as a proposal for human review. |

## Reference Loading

| Reference | Load when | Covers |
| --- | --- | --- |
| [managing-claude-context](../managing-claude-context/SKILL.md) | Step 1, before writing anything | The memory layer: inventory, bootstrap vs. drift audit, layer choice, native project instructions and scoped rule pointers, decision-index wiring |
| [managing-decision-records](../managing-decision-records/SKILL.md) | Step 2, when a record is proposed or the archive's shape is in question | Record format, numbering, status vocabulary and lifecycle |
| [Wiring tsh-core skills](./references/wiring-tsh-core-skills.md) | Step 3, before writing or repairing the maintenance section | The canonical maintenance block, why its phrasing is conditional, repairing a stale variant, adapting paths |

## Procedure

**Step 1 — Establish the memory layer.** Read
[`managing-claude-context`](../managing-claude-context/SKILL.md) and execute its
procedure in full. Its own first step inventories what loads and branches —
nothing found → bootstrap, something found → drift audit — and its Step 5 wires
the decision index. Run it through its self-check even when the repository looks
already set up: repair is this command's job as much as creation.

**Step 2 — Ensure the decision archive exists.** If Step 1 left the repository
without one, create the index — default `docs/decisions/README.md`; an existing
archive location wins — with the binding note and an empty four-column table, per
the indexing reference `managing-claude-context` loads. Do not backfill records:
when the codebase clearly embodies undocumented decisions, list them as
candidates in the final report and point at
[`managing-decision-records`](../managing-decision-records/SKILL.md) instead of
writing them.

**Step 3 — Wire the maintenance section.** Read
[`wiring-tsh-core-skills.md`](./references/wiring-tsh-core-skills.md), then add
the section to root `AGENTS.md` — or repair the existing variant in place. It
counts against the 200-line budget like every other line.

**Step 4 — Capture the project's checks.** With `tsh-product-engineering`
installed, invoke `$tsh-product-engineering:capturing-project-checks`: it writes the
project's own verification and security-invariant skills into `.agents/skills/` and
its own fenced block into root `AGENTS.md` (the explicitly read `CLAUDE.local.md` pointer in a repository
attached in local mode), under its rules, not this skill's. Without it, say so in the
report and name that command; never write those skills by hand here. That skill runs the project's check commands to prove them, within its own
safety rules; init itself still runs none. A repository with no CI yet gets a thin
result, and the block that skill writes says when to re-run it. On a re-run it
converges like the rest of init: unchanged commands are not run again and nothing
already answered is asked again.

**Step 5 — Verify and report.** In a fresh session run `codex debug prompt-input` from the relevant working directories. Confirm the instructions and conditional rule pointers appear, the referenced files exist, and their scopes match the intended files. Report three lists — created,
repaired, left alone — plus any decision candidates from Step 2 and Step 4's own
report (or the line saying the capturing skill is not installed), and close by
flagging the setup as a proposal for the team to review, not a finished artifact.

## Self-check Before Handoff

```text
- [ ] managing-claude-context's procedure ran in full, inventory first, self-check included
- [ ] No existing file was overwritten wholesale; every revision is reported
- [ ] Every artifact was written under its owning skill's rules, loaded not recalled
- [ ] A decision index exists, at the default or the repository's own location
- [ ] No decision record was invented; candidates are listed for a human
- [ ] The maintenance section is in root AGENTS.md — conditional, backticked, no bare @
- [ ] The project's checks were captured, or the report says the capturing skill was absent
- [ ] The fresh rendered prompt contains the expected instructions and scoped rule pointers
- [ ] The report lists created / repaired / left alone and calls the result a proposal
```
