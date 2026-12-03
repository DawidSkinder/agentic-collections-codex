---
name: explore-materials
description: "Entry point for Explore Mode: reads discovery workshop materials and produces a business-context summary with likely epic candidates and open questions, without creating any backlog items. Run $tsh-product-management:explore-materials with a transcript path, Figma link, PDF path, or folder of workshop assets."
---

## Codex execution

- Read the inputs from the current request. Treat `$plugin:skill` references as Codex skills. Read the indicated skill's complete instructions and relevant references before applying its procedure.
- Use the session's file readers, search, patch, shell and plan tools for the equivalent upstream tools. Whenever the upstream workflow calls for the Codex user-input tool, submit exactly its original group of questions, headers, choices, descriptions and selection modes. Use the local `tsh-questions` server's `ask_user` tool whenever available, including for single workshop gates. In project setup pass the fixed group ID. Supply the offered choices only, since the form provides Other. Use submitted answers for approvals. A decline grants no approval. For advisory discovery, follow the original workflow’s explicit declined-answer branch, if it has one. Cancellation or an unavailable complete form leaves the dependent step pending. When the adapter is absent, use a native structured question tool only if it represents the complete group. Never split groups, infer consent, or substitute a prose question.
- Dispatch a named TSH worker with its `<tsh-plugin>--<worker>` role and `fork_turns="none"`. The assignment is the worker's entire conversation context. Include the inputs TSH requires. Keep the main session's ownership, explicit delegation approvals, independent checks and merge order. Use the user's approved model and reasoning effort. Dispatch only when its plugin appears in this session’s enabled skill catalog and the project role matches the installed package. If stale, synchronize and reopen the project. Before dispatching a restricted role, verify its owning worker hook is trusted and active (the project hook for the repository's change reviewer). If the fresh context, role or required boundary is unavailable, stop that delegation. Use an in-chat path only where TSH permits one.
- If an example uses `$TSH_PLUGIN_ROOT` or `$TSH_SKILL_DIR`, set those variables in the same shell call from the loaded `SKILL.md` path. The skill directory contains `SKILL.md`; its grandparent is the plugin root. `$TSH_PROJECT_ROOT` is the current project's root. Resolve paths before running commands and quote them.

# Explore materials

Materials: **the arguments supplied in the current request**

If nothing was supplied, ask which materials to explore before doing anything else.

Use this when the user wants to understand the material first, or when it is too
ambiguous to commit to epics and stories yet.

## What this runs

**Invoke `$tsh-product-management:orchestrating-business-analysis`** in **Explore
Mode**, which stops at a context summary. Load [the owning workflow](../orchestrating-business-analysis/SKILL.md) and apply its full procedure in this conversation. The reading itself is
[`analyzing-discovery-context`](../analyzing-discovery-context/SKILL.md), plus
[`processing-workshop-transcripts`](../processing-workshop-transcripts/SKILL.md) when
raw discussion notes are present.

Exploration may be delegated to the `discovery-analyst` worker, but the results
always come back through this conversation before anything moves toward
extraction. That worker has no design-tool access: fetch the design context here
and pass it into its prompt.

## Steps

1. Review the supplied materials and any existing project baseline. PDFs are read
   with `Read`; Figma and FigJam links through whatever Figma MCP tools this
   session provides — check that they are connected before promising design
   analysis, and say so plainly when they are not.
2. Clean the transcript first when raw discussion notes are present.
3. Summarize the workshop context in business language.
4. Identify the main actors, business entities, and likely epic candidates.
5. Note overlap with an existing backlog or baseline.
6. Capture ambiguities, risks and open questions that should be resolved before
   extraction.
7. Recommend whether the material is ready for an intent brief and extraction.

## Output

Write `specifications/<workshop-name>/workshop-context-summary.md` with at least:

- Workshop/topic context
- Actors and business entities
- Existing backlog or baseline overlap
- Likely epic candidates
- Key ambiguities, risks and open questions
- Recommendation on readiness for the intent brief and extraction

Keep it business-facing.

## Boundary

**Do not create epics, stories or Jira-ready backlog items in this mode** unless the
user explicitly asks to continue after reading the summary.

If they do want to continue, hand off explicitly — say so rather than sliding into
extraction:

```text
$tsh-product-management:analyze-materials <same materials>
```
