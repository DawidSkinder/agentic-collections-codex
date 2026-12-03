---
name: capturing-project-checks
description: "Writes a repository's own verification and security-invariant skills into `.agents/skills/` and points `AGENTS.md` at them: which checks each kind of change needs, the full pre-merge gate as CI runs it, the boundaries every check must respect, and the project's non-negotiable security rules, each traced to its source. Review, audit, planning and debugging then apply the project's own bar even without a plan. Use when checks are re-discovered every session, nobody has written down how to verify a change, or the project's security rules live in people's heads. Trigger on: 'write down how to verify changes in this repo', 'which checks should run for which change', capturing the project's PR gate or its definition of verified, recording client or project security rules so every review applies them, or repairing a project verification or security-review skill that drifted from CI. Setting up `CLAUDE.md` and path-scoped rules in general is tsh-core's managing-claude-context; writing any other skill, hook or subagent is tsh-core's authoring-claude-extensions; running a review is reviewing-code; a security audit is auditing-application-security."
---

## Codex execution

- Read the inputs from the current request. Treat `$plugin:skill` references as Codex skills. Read the indicated skill's complete instructions and relevant references before applying its procedure.
- Use the session's file readers, search, patch, shell and plan tools for the equivalent upstream tools. Whenever the upstream workflow calls for the Codex user-input tool, submit exactly its original group of questions, headers, choices, descriptions and selection modes. Use the local `tsh-product-engineering-questions` server's `ask_user` tool whenever available, including for single workshop gates. In project setup pass the fixed group ID. Supply the offered choices only, since the form provides Other. Use submitted answers for approvals. A decline grants no approval. For advisory discovery, follow the original workflow’s explicit declined-answer branch, if it has one. Cancellation or an unavailable complete form leaves the dependent step pending. When the adapter is absent, use a native structured question tool only if it represents the complete group. Never split groups, infer consent, or substitute a prose question.
- Dispatch a named TSH worker with its `<tsh-plugin>--<worker>` role and `fork_turns="none"`. The assignment is the worker's entire conversation context. Include the inputs TSH requires. Keep the main session's ownership, explicit delegation approvals, independent checks and merge order. Use the user's approved model and reasoning effort. Dispatch only when its plugin appears in this session’s enabled skill catalog and the project role matches the installed package. If stale, synchronize and reopen the project. Before dispatching a restricted role, verify its owning worker hook is trusted and active (the project hook for the repository's change reviewer). If the fresh context, role or required boundary is unavailable, stop that delegation. Use an in-chat path only where TSH permits one.
- If an example uses `$TSH_PLUGIN_ROOT` or `$TSH_SKILL_DIR`, set those variables in the same shell call from the loaded `SKILL.md` path. The skill directory contains `SKILL.md`; its grandparent is the plugin root. `$TSH_PROJECT_ROOT` is the current project's root. Resolve paths before running commands and quote them.

Use root or nested `AGENTS.md` for Codex discovery. In a client repository with local-only wiring, keep the existing untracked pointer and decline edits to tracked targets. The local pointer must be read explicitly when Codex has no local instruction layer.

# Capturing Project Checks

Every skill in this plugin defers to the project's own commands and security rules,
but a project rarely writes them down where a session can find them. Without a plan,
each review, fix or audit re-derives the checks from scratch, and the project's
security rules stay in people's heads. This skill records both as **project skills**
— procedures, so a skill rather than the active `AGENTS.md`, by tsh-core's own layer predicate —
and names them in the effective Codex instruction file so every session finds them.

It records what the repository already holds. It does not decide what the checks or
the rules *should* be.

## Applicability and Precedence

- An existing project skill that already covers verification or security is
  **revised in place** under its own name, never replaced by a new one. When its
  `SKILL.md` only points at another file, edit the file that holds the content.
  Repair changes facts, not shape: another tool may read that file. In local mode a
  tracked skill is not edited at all.
- What CI runs is the source of truth for the full gate. A local command that runs
  less than CI is recorded as a subset, never as the gate.
- the effective Codex instruction file hard rules, `Accepted` decision records, `SECURITY.md` and written
  client requirements are the sources of security invariants. The code shows how
  things are done today, not what must stay true; an invariant seen only in code is a
  candidate the user confirms.
- Project instructions and scoped rules in general belong to `managing-claude-context`.
  This skill writes only its own fenced block there.
- **A repository attached to a project knowledge base** (a `tsh:project-context`
  block in `CLAUDE.md` or `CLAUDE.local.md`) keeps its decision records there. This
  skill reads them and writes nothing in the knowledge base: every invariant stays in
  the repository's own skill, the ones the team confirms as project-wide are marked,
  and a draft for the project's `<slug>-shared` plugin goes in the report for a
  person to add. Read
  [`security-invariants-skill.md`](./references/security-invariants-skill.md) §6.
- **A repository the team may not commit to** (local mode: the block is in
  `CLAUDE.local.md` and the plugin entry in `.claude/settings.local.json`, a client's
  repository) gets no tracked file and no change to one, and is not asked again:
  wiring recorded the answer. In a linked worktree of one, nothing is written. Read
  [`local-mode-and-reruns.md`](./references/local-mode-and-reruns.md) §1 before
  writing anything there.

## Non-negotiable Rules

| Severity | Rule |
| --- | --- |
| MUST | For each touched directory, read the applicable Codex project instructions from the root to that directory. In each directory use the first nonempty `AGENTS.override.md`, `AGENTS.md`, or configured fallback. Read the rule sources those files name for the touched paths. In an attached project also read the existing TSH pointer in `CLAUDE.md` or `CLAUDE.local.md` when locating its project-checks or knowledge-base records. Read the effective instructions and both existing TSH pointer files from disk, including all fence markers and record lines. Read `.codex/config.toml`, `.claude/settings.json` and `.claude/settings.local.json` for the recorded attachment choice. A `tsh:project-context` block, or an enabled `<slug>-shared@<slug>-context` plugin, marks an attached repository; found only in the `.local` files, it marks one the team may not commit to. In a linked worktree (`.git` is a file), read the same files in the main checkout too, the first entry of `git worktree list`: the `.local` files exist only there. |
| MUST | Inventory before writing: `.agents/skills/`, an existing `tsh:project-checks` block, CI workflows, task runners, test configuration, `docs/decisions/`, `SECURITY.md`. Report it before changing anything. |
| MUST | Read a command before running it: the script or job it expands to, the environment it resolves (`.env`, exported variables, CI secrets) and the traps the effective project instructions or README name. A pipeline job that deploys, publishes or applies is never part of the gate and is never run. |
| MUST | Run every check command before writing it down, unless it writes (next rows), is destructive, costs money, needs a service or credential that is not available, or reaches a real external system or a shared environment. Such a command is written with what it needs and marked not run in the report. |
| NEVER | Run a check against production, a real third-party service or a shared environment, or start a long-running server, to prove a command works. A database or emulator counts as local only when the project's own tooling starts it. |
| NEVER | Run a command that writes to tracked files or to a database that may hold someone's data: a fixer (`--fix`, `--write`, a format script, a snapshot update such as `jest -u`), a regenerate step, an install that can rewrite the lockfile, a migration, a seed or a suite that resets tables. Run its read-only variant (`--check`, `--dry-run`, a frozen-lockfile install) or record it as not run. Run `git status --porcelain` before the first command and after the last, and report every difference without reverting it. |
| NEVER | Copy a secret or a connection-string value into a generated file or the report. Name the variable and what it resolves to ("`DATABASE_URL` resolves to a non-local host"). |
| NEVER | Invent a check, a boundary or an invariant. Each one traces to a file, or to a confirmation the team gave during capture; anything inferred only from code is proposed to the user and written only on a yes. |
| NEVER | Copy the universal security baseline or generic OWASP advice into the invariants skill. It holds only what is specific to this project; the baseline already runs in every review. |
| NEVER | Commit, stage or push. Write the files and leave them for the team to review. In a project knowledge base, write nothing and run no git: a change there belongs to that knowledge base's own process and its owners. |
| MUST | Keep each generated skill under ~100 lines, model-invocable, with a description that names the project and what the skill covers. |
| MUST | Write the pointer only inside the `tsh:project-checks` block (Step 4 names the file), paths in backticks, never an `@` import, and rewrite that block whole on every run, carrying its record line forward. |
| MUST | End with a report: created, repaired, left alone; commands run and not run; invariants confirmed, declined and still open; in an attached repository, the decision records read or not read and the shared-plugin draft. Present the result as a proposal. |

## Reference Loading

| Reference | Load when | Covers |
| --- | --- | --- |
| [Verification skill](./references/verification-skill.md) | Step 2, every run | Where checks come from, mapping change types to checks, the full gate, boundaries, the generated skill's template |
| [Security invariants skill](./references/security-invariants-skill.md) | Step 3, every run | Sources of invariants, the confirm-before-writing rule for code-only candidates, the generated skill's template |
| [Local mode and re-runs](./references/local-mode-and-reruns.md) | Step 1 in local mode; Step 4 every run | Writing nothing tracked in a client's repository, linked worktrees, the record line, what a re-run skips and asks |

## Procedure

```text
Project checks:
- [ ] 1. Inventory
- [ ] 2. Verification skill
- [ ] 3. Security invariants skill
- [ ] 4. Pointer block
- [ ] 5. Verify and report
```

**Step 1 — Inventory.** List what the Non-negotiable Rules name, and note any project
skill whose description covers verifying changes or security review. Each one found
switches its step to repair mode: compare it with the sources, correct what drifted,
keep what still holds.

**Step 2 — Verification skill.** Read
[`verification-skill.md`](./references/verification-skill.md) before deriving
anything. Default location: `.agents/skills/verifying-changes/SKILL.md`.

**Step 3 — Security invariants skill.** Read
[`security-invariants-skill.md`](./references/security-invariants-skill.md) first.
Default location: `.agents/skills/reviewing-security-invariants/SKILL.md`. In an
attached repository follow §6 of the reference: read the decision records through
`$tsh-product-management:navigating-project-context`, or say they were not read when
that skill is not in this session; keep every invariant in the repository's skill;
ask in one batch which hold project-wide, mark those, and put the shared-plugin draft
in the report. When no source yields an invariant and the user confirms none, write
no skill and say so — an empty invariants skill is noise.

**Step 4 — Pointer block.** The target file depends on the mode: the effective root Codex instruction file
in a repository the team commits to; `CLAUDE.local.md` in local mode, where
`CLAUDE.md` is never created or edited; none in a linked worktree of a local-mode
repository. Add or rewrite this block near the end of the target, after the
orientation content, naming the skills by their actual names and paths and dropping
the line for a skill that does not exist.

- In team mode, use the active root override, native file or configured fallback. Preserve existing links and their owner. With no active file, create `AGENTS.md` containing this block and identify core context setup as the owner of the remaining instructions.

```markdown
<!-- tsh:project-checks START — only $tsh-product-engineering:capturing-project-checks edits this block. -->
Verifying a change: the `verifying-changes` skill (`.agents/skills/verifying-changes/SKILL.md`); its checks and boundaries apply to every change, with or without a plan. Security invariants: the `reviewing-security-invariants` skill (`.agents/skills/reviewing-security-invariants/SKILL.md`); they outrank generic security checklists. When CI, task runners or security rules change, re-run `$tsh-product-engineering:capturing-project-checks`; without that plugin, update the two skills by hand in the same change.
<!-- tsh:project-checks record: captured at <commit>; declined: …; not project-wide: …; confirmed, drafted only: … -->
<!-- tsh:project-checks END -->
```

The record line is this skill's memory between runs; write it as
[`local-mode-and-reruns.md`](./references/local-mode-and-reruns.md) §2 says, with
`captured at` set to the current `HEAD`.

**Step 5 — Verify and report.** Confirm each file is where the block says, in the
same target file Step 4 chose, then re-read each generated skill against the rules
above. Skills load at session start, so ask the user to confirm in a fresh Codex skills inventory and rendered project instructions. Report in the shape the last rule names.

A second run on an unchanged repository changes nothing and asks nothing already
answered; [`local-mode-and-reruns.md`](./references/local-mode-and-reruns.md) §3
says what it skips.

## Related Skills

Ships in this plugin — if this skill loaded, it is installed.

- [`discovering-technical-context`](../discovering-technical-context/SKILL.md) —
  reads the skills this one writes as project instructions, so plans carry their
  commands.
- [`reviewing-code`](../reviewing-code/SKILL.md) and
  [`auditing-application-security`](../auditing-application-security/SKILL.md) —
  apply the verification checks and the security invariants.
