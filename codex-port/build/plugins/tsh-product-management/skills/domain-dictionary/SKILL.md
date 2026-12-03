---
name: domain-dictionary
description: "Entry point for producing, reviewing and maintaining a per-product domain dictionary — the canonical business-term glossary, not domain-driven design. Run $tsh-product-management:domain-dictionary with a project name, a workshop directory of transcripts, PDFs or designs, a repository path to reconcile against, or nothing."
---

## Codex execution

- Read the inputs from the current request. Treat `$plugin:skill` references as Codex skills. Read the indicated skill's complete instructions and relevant references before applying its procedure.
- Use the session's file readers, search, patch, shell and plan tools for the equivalent upstream tools. Whenever the upstream workflow calls for the Codex user-input tool, submit exactly its original group of questions, headers, choices, descriptions and selection modes. Use the local `tsh-questions` server's `ask_user` tool whenever available, including for single workshop gates. In project setup pass the fixed group ID. Supply the offered choices only, since the form provides Other. Use submitted answers for approvals. A decline grants no approval. For advisory discovery, follow the original workflow’s explicit declined-answer branch, if it has one. Cancellation or an unavailable complete form leaves the dependent step pending. When the adapter is absent, use a native structured question tool only if it represents the complete group. Never split groups, infer consent, or substitute a prose question.
- Dispatch a named TSH worker with its `<tsh-plugin>--<worker>` role and `fork_turns="none"`. The assignment is the worker's entire conversation context. Include the inputs TSH requires. Keep the main session's ownership, explicit delegation approvals, independent checks and merge order. Use the user's approved model and reasoning effort. Dispatch only when its plugin appears in this session’s enabled skill catalog and the project role matches the installed package. If stale, synchronize and reopen the project. Before dispatching a restricted role, verify its owning worker hook is trusted and active (the project hook for the repository's change reviewer). If the fresh context, role or required boundary is unavailable, stop that delegation. Use an in-chat path only where TSH permits one.
- If an example uses `$TSH_PLUGIN_ROOT` or `$TSH_SKILL_DIR`, set those variables in the same shell call from the loaded `SKILL.md` path. The skill directory contains `SKILL.md`; its grandparent is the plugin root. `$TSH_PROJECT_ROOT` is the current project's root. Resolve paths before running commands and quote them.

# Domain dictionary

Target: **the arguments supplied in the current request**

If nothing was supplied, ask what to work on before doing anything else — a project
name, a workshop directory of transcripts, PDFs or designs, or a repository path to
reconcile terms against.

## What this runs

**Invoke `$tsh-product-management:managing-domain-dictionaries`** and follow it end to
end. It owns the three modes, the elicitation protocol, the review passes and the
handoff.

Load [the owning workflow](../managing-domain-dictionaries/SKILL.md) and apply its full procedure in this conversation.

## Which mode starts

| What was supplied | Mode that starts |
| --- | --- |
| Nothing on disk for the project | Interview |
| Transcripts, PDFs, designs or an existing backlog | Harvest |
| A codebase path | Reconcile |

On a live project the modes compose in order: Harvest, then Reconcile, then Interview
for whatever is still missing.

## Before you start

Check what this session actually has connected, and say so up front rather than
discovering it at the handoff:

- **Figma MCP** — needed when Harvest reads design material.
- **Atlassian MCP** — needed only if the handoff menu's Confluence option is chosen;
  committing into a repository or handing the file over directly need neither server.

## What you should end up with

- `specifications/projects/<project-name>/domain-dictionary.md` — the source of truth,
  outlives the session
- `specifications/projects/<project-name>/.dictionary-gates.md` — the gate ledger
  (`D1`–`D3`)
- `specifications/<workshop-name>/.dictionary-delta.md` — this session's proposal,
  merged into the project file only after approval
- `docs/domain-dictionary.md` (default) — the projection in the adopting repository,
  written on the `$tsh-core:managing-claude-context` side of the handoff
