---
name: analyze-materials
description: "Entry point for the full business-analysis workflow: processes discovery workshop materials into Jira-ready epics and user stories, or imports an existing Jira backlog to iterate on. Run $tsh-product-management:analyze-materials with a transcript path, Figma link, PDF path, folder, Jira issue keys, or a project key."
---

## Codex execution

- Read the inputs from the current request. Treat `$plugin:skill` references as Codex skills. Read the indicated skill's complete instructions and relevant references before applying its procedure.
- Use the session's file readers, search, patch, shell and plan tools for the equivalent upstream tools. Whenever the upstream workflow calls for the Codex user-input tool, submit exactly its original group of questions, headers, choices, descriptions and selection modes. Use the local `tsh-questions` server's `ask_user` tool whenever available, including for single workshop gates. In project setup pass the fixed group ID. Supply the offered choices only, since the form provides Other. Use submitted answers for approvals. A decline grants no approval. For advisory discovery, follow the original workflow’s explicit declined-answer branch, if it has one. Cancellation or an unavailable complete form leaves the dependent step pending. When the adapter is absent, use a native structured question tool only if it represents the complete group. Never split groups, infer consent, or substitute a prose question.
- Dispatch a named TSH worker with its `<tsh-plugin>--<worker>` role and `fork_turns="none"`. The assignment is the worker's entire conversation context. Include the inputs TSH requires. Keep the main session's ownership, explicit delegation approvals, independent checks and merge order. Use the user's approved model and reasoning effort. Dispatch only when its plugin appears in this session’s enabled skill catalog and the project role matches the installed package. If stale, synchronize and reopen the project. Before dispatching a restricted role, verify its owning worker hook is trusted and active (the project hook for the repository's change reviewer). If the fresh context, role or required boundary is unavailable, stop that delegation. Use an in-chat path only where TSH permits one.
- If an example uses `$TSH_PLUGIN_ROOT` or `$TSH_SKILL_DIR`, set those variables in the same shell call from the loaded `SKILL.md` path. The skill directory contains `SKILL.md`; its grandparent is the plugin root. `$TSH_PROJECT_ROOT` is the current project's root. Resolve paths before running commands and quote them.

# Analyze materials

Materials or target: **the arguments supplied in the current request**

If nothing was supplied, ask what to process before doing anything else — a
transcript path, a Figma or FigJam link, a PDF or a folder of documents, Jira issue
keys, or a Jira project key.

## What this runs

**Invoke `$tsh-product-management:orchestrating-business-analysis`** and follow it end
to end. It owns the procedure, the five review gates, the delegation to worker
subagents, and the Jira push.

Load [the owning workflow](../orchestrating-business-analysis/SKILL.md) and apply its full procedure in this conversation.

## Which entry point applies

| What the user supplied | Where the workflow starts |
| --- | --- |
| A transcript, designs, PDFs, notes | The standard workflow, from transcript processing |
| Jira issue keys or a project key | Import Mode in `formatting-jira-issues`, then quality review |
| Materials too ambiguous to commit to a backlog | Say so, and offer `$tsh-product-management:explore-materials` first |

## What you should end up with

In `specifications/<workshop-name>/`, named after the workshop topic in kebab-case
(for example `specifications/user-onboarding/`):

- `.gates.md` — the gate ledger, created first and updated as each gate is approved
- `cleaned-transcript.md` — when a raw transcript was supplied
- `intent-brief.md` — approved at Gate 0 before extraction begins
- `extracted-tasks.md` — the epic and story breakdown, updated after quality review
- `quality-review.md` — every suggestion and its disposition
- `.roadmap-proposal.md` — the draft reviewed at the Roadmap Review gate
- `jira-tasks.md` — the Jira-ready tasks

And at project level, surviving the session:

- `specifications/projects/<project-name>/roadmap.md` — written only after Roadmap
  Review approval
- `specifications/projects/<project-name>/task-baseline.md` — refreshed after a
  verified push

## Before you start

The workflow needs the Atlassian MCP server for anything Jira, and Figma MCP for
design links. Check what this session actually has and say so up front, rather than
discovering it at the push.
