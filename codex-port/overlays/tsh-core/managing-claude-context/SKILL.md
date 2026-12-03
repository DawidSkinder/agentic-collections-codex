---
name: managing-claude-context
description: "Set up and maintain the repository context Codex reads, including root and nested AGENTS.md, on-demand rules, a domain dictionary and the decision-record index. Use for bootstrap, context drift, migrating repository instructions, or splitting a growing monorepo's instructions by ownership."
---

# Codex host mapping

Apply the complete TSH procedure below. Resolve the active project instruction file using Codex precedence, including an existing override or a configured fallback. Inventory the original Claude files as well as native Codex instructions. Preserve the upstream attachment and owner-managed blocks. In client-local mode keep team-tracked instructions untouched.

Run `codex debug prompt-input` from the actual working directory before and after the change. Inspect the active configuration and compare the rendered instructions with the source files. Codex loads nested instructions along the path to the working directory. For read-triggered Claude rules, retain each source rule and its glob, and put an explicit conditional pointer in the owning instruction file. Verify the pointer and glob against the real tree. The references' Claude-only loader, import syntax, menus and commands map to that procedure. Obtain authorization where project policy reserves instruction edits.
