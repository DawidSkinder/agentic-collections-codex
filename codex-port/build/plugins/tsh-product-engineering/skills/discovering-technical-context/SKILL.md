---
name: discovering-technical-context
description: "Establishes which conventions a change must follow before it is written, in priority order: the plan's persisted technical context, then project instructions (AGENTS.md, applicable scoped rules, decision records), then existing codebase patterns, then external documentation. Use to answer 'how does this project do X' or to fill a plan's Technical Context section. Trigger on: 'how does this project do X', 'what are the conventions here', two parts of one repository disagreeing on a convention, choosing the pattern new code or tests should follow, or populating a plan's Technical Context. Conventions only: implementing is orchestrating-feature-implementation, planning is creating-implementation-plans."
---

## Codex execution

- Read the inputs from the current request. Treat `$plugin:skill` references as Codex skills. Read the indicated skill's complete instructions and relevant references before applying its procedure.
- Use the session's file readers, search, patch, shell and plan tools for the equivalent upstream tools. Whenever the upstream workflow calls for the Codex user-input tool, submit exactly its original group of questions, headers, choices, descriptions and selection modes. Use the local `tsh-product-engineering-questions` server's `ask_user` tool whenever available, including for single workshop gates. In project setup pass the fixed group ID. Supply the offered choices only, since the form provides Other. Use submitted answers for approvals. A decline grants no approval. For advisory discovery, follow the original workflow’s explicit declined-answer branch, if it has one. Cancellation or an unavailable complete form leaves the dependent step pending. When the adapter is absent, use a native structured question tool only if it represents the complete group. Never split groups, infer consent, or substitute a prose question.
- Dispatch a named TSH worker with its `<tsh-plugin>--<worker>` role and `fork_turns="none"`. The assignment is the worker's entire conversation context. Include the inputs TSH requires. Keep the main session's ownership, explicit delegation approvals, independent checks and merge order. Use the user's approved model and reasoning effort. Dispatch only when its plugin appears in this session’s enabled skill catalog and the project role matches the installed package. If stale, synchronize and reopen the project. Before dispatching a restricted role, verify its owning worker hook is trusted and active (the project hook for the repository's change reviewer). If the fresh context, role or required boundary is unavailable, stop that delegation. Use an in-chat path only where TSH permits one.
- If an example uses `$TSH_PLUGIN_ROOT` or `$TSH_SKILL_DIR`, set those variables in the same shell call from the loaded `SKILL.md` path. The skill directory contains `SKILL.md`; its grandparent is the plugin root. `$TSH_PROJECT_ROOT` is the current project's root. Resolve paths before running commands and quote them.

# Discovering Technical Context

A systematic way to learn how a project does things before changing it, so new code
is consistent with what exists and conventions are followed rather than reinvented.
The output is often persisted into a plan's Technical Context section, where it saves
every later agent from rediscovering the same facts.

## When to Use

- Before implementing any feature or fix in code you have not worked in recently.
- Before writing tests — unit, integration, or e2e — in an unfamiliar project.
- When two parts of the repository disagree and you must pick a convention.
- When filling the Technical Context section of an implementation plan.

## Applicability and Precedence

This skill is itself a precedence rule: project instructions outrank existing
patterns, which outrank industry best practice. Nothing here overrides an explicit
instruction from the user.

## Non-negotiable Rules

| Severity | Rule |
| --- | --- |
| MUST | Check the plan's Technical Context first. If it is populated, use it as-is and re-discover only what it does not cover. |
| MUST | Treat project instructions (`AGENTS.md`, path-scoped rules, decision records) as the primary source of truth when they exist. |
| MUST | Mirror existing codebase patterns when instructions are silent — consistency with the code beats theoretical best practice. |
| MUST | Check the exact dependency versions in the project's manifest before consulting external documentation. |
| NEVER | Introduce a new pattern unless the user or the plan explicitly asks for one. |

## Discovery Procedure

Copy this checklist and track progress:

```text
Discovery progress:
- [ ] 0. Persisted context in the plan
- [ ] 1. Project instructions
- [ ] 2. Existing codebase patterns
- [ ] 3. External documentation (only if needed)
- [ ] 4. Apply the decision hierarchy
```

**Step 0 — Persisted context.** If a `*.plan.md` exists for the task and its
Technical Context section is populated, use it and skip to Step 4. Run Steps 1–2 only
for aspects it does not cover.

**Step 1 — Project instructions.** Read, where present: the root `AGENTS.md` and any
nested ones near the touched files; applicable rule files named by these instructions;
decision records (`docs/decisions/` or similar); `CONTRIBUTING.md` or equivalent.
These are the primary source for coding standards, architecture and layering,
stack versions, testing strategy, and naming. When the project ships its own
verification or security-invariant skill — named in `AGENTS.md`'s
`tsh:project-checks` block, or a project skill whose description covers them — read
it too: it is the source for the verification commands, their boundaries and the
project's security rules.

**Step 2 — Existing codebase patterns.** For whatever the instructions leave
unstated, find the nearest similar implementation and replicate its approach:

- **Architecture** — folder structure, layering, module organization.
- **Style and idiom** — naming, formatting, import conventions.
- **Error handling and validation** — how failures are caught, logged, surfaced.
- **Testing** — structure, mocking strategy, assertions, fixtures, test data.
- **Persistence** — migrations, entities, query patterns.
- **API surface** — response shapes, status codes, documentation style.
- **Configuration** — env vars, feature flags, secrets handling.

**Step 3 — External documentation.** Only when neither instructions nor codebase
answer (greenfield project, first use of a pattern): read the official docs for the
exact versions the manifest pins, apply industry standards (OWASP for security,
SOLID and established design patterns where they fit), and document the decisions you
make so they become the project's pattern.

**Step 4 — Apply the decision hierarchy.**

| Context available | Action |
| --- | --- |
| Project instructions cover it | Follow them strictly — they outrank general best practice. |
| Instructions silent, codebase has a pattern | Mirror the existing pattern exactly. |
| Neither exists | Apply documented best practice and record the decision for the next person. |

## Related Skills

Ships in this plugin — if this skill loaded, it is installed.

- [`creating-implementation-plans`](../creating-implementation-plans/SKILL.md) —
  persists what this skill discovers into the plan's Technical Context.

For each touched directory, read the applicable Codex project instructions from the root to that directory. In each directory use the first nonempty `AGENTS.override.md`, `AGENTS.md`, or configured fallback. Read the rule sources those files name for the touched paths. In an attached project also read the existing TSH pointer in `CLAUDE.md` or `CLAUDE.local.md` when locating its project-checks or knowledge-base records.
