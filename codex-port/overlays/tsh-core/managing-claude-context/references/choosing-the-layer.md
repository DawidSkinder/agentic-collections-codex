# Choosing the layer

Use this reference before writing or moving any instruction. Every fact belongs to
exactly one layer, and picking the wrong one is the most expensive mistake in this
skill: the instruction still exists, still looks correct in review, and either taxes
every session forever or never loads at all.

## 1. The four layers

| Layer | Lives in | Loads | Holds |
| --- | --- | --- | --- |
| 1. Orientation | active root `AGENTS.md` | When included in the startup instruction chain | Repo shape, build and test commands, where the other layers are |
| 2. Conventions | a project rule with `paths:` | When the owning instruction directs Codex to read the matching rule | Per-technology and per-area conventions |
| 3. Locality | `<subdir>/AGENTS.md` | At startup on the working-directory chain or by an explicit read for work in that subtree | Conventions the directory's owners maintain, versioned with their code |
| 4. Decisions | `docs/decisions/` behind an index | When Codex follows the index | What was decided, why, and whether it still stands |

Every layer is thin and points downward. A layer that inlines what it should point
to has collapsed into the layer above it, and the whole structure stops paying off.

### The peer primitives this skill does not own

Memory files are not the whole space. Three siblings sit beside them, and the first
three questions of the predicate below exist to hand work to them:

| Primitive | Take it when |
| --- | --- |
| **Skill** | The guidance is a procedure, or is needed *before* the file it governs exists |
| **Hook** | The outcome must not depend on what Codex decides |
| **Subagent** | The work produces intermediate output nobody will re-read |

**Authoring any of those three belongs to
[`authoring-claude-extensions`](../../authoring-claude-extensions/SKILL.md).** This
skill routes to them and stops there.

## 2. The routing predicate

Ask in order. Stop at the first yes.

1. **Is it a multi-step procedure?** → a skill, not a memory file. `AGENTS.md` holds
   facts. A procedure written there is long, always loaded, and followed
   inconsistently anyway.
2. **Must it hold regardless of what Codex decides?** → a hook. Memory files are
   context, not enforcement. "Never push to main" in `AGENTS.md` is a suggestion; a
   `PreToolUse` hook is a block.
3. **Is it needed *before* the file it governs exists?** → a skill. Authoring,
   scaffolding, deciding where something belongs. A conditional pointer for work on existing files misses guidance needed before the file exists. See §4.
4. **Does it apply only to files matching a pattern, and only while editing files
   that already exist?** → a rule with a conditional pointer in the owning instruction file. Preserve an existing rule and its `paths:`.
5. **Does it apply only inside one directory, and does that directory's team own
   it?** → a nested `AGENTS.md` there. See
   [`monorepos-and-scale.md`](./monorepos-and-scale.md) for the ownership test.
6. **Is it a decision with a rationale and a status?** → an ADR behind the index.
   See [`indexing-decision-records.md`](./indexing-decision-records.md).
7. **Does every session genuinely need it?** → root `AGENTS.md`. This is the last
   resort, not the default.

If the answer to 7 is also no, the instruction does not belong anywhere. Drop it.

Questions 3 and 4 are deliberately adjacent, because they differ only in **timing**
and the subject matter can be identical. "How to write a new endpoint" and "what to
check in existing endpoints" are the same topic, the same glob, and different layers.

## 3. What never belongs in a memory file

Codex can read the repository. Anything derivable by reading costs context to
state and goes stale the moment the code moves:

- Directory listings and file trees
- Dependency inventories and version tables already in `package.json` or a lockfile
- Generated architecture overviews that restate what the module structure shows
- Anything a linter or formatter already enforces — the tool is the enforcement, and
  restating it in prose creates a second source of truth that will diverge

Keep instead what reading *cannot* reveal: pitfalls, rationale, conventions that
differ from the tool's defaults, and the commands a newcomer would guess wrong.

## 4. Check the effective context

A file link is a pointer. Write the condition for reading it next to the path. Keep whole-project requirements in the active root instructions and confirm they render within the instruction byte budget. At a package working directory, verify the expected root and package text together. When working downward from a root session, read the effective nested file and scoped rules for the touched files explicitly. After a scope change or compaction, consult those sources again as needed. Keep creation-time guidance in the skill that runs before the first file exists.

## 5. Rules versus skills

An edit-time rule holds a short constraint for matching existing paths. A skill holds a procedure, checklist or reference needed at a particular stage of work. Task descriptions or an explicit `$plugin:skill` invocation bring the skill into scope. Preserve the difference between authoring a new file and editing an existing one.

For a constraint that applies at both moments, keep one rule. The creation skill reads that rule, and the project's instructions point to it for matching existing files. The domain dictionary uses a small root vocabulary block for new names, the full dictionary on demand and a scoped pointer for edits. See [adopting a domain dictionary](./adopting-a-domain-dictionary.md).

## 6. Shared guidance

Commit shared project guidance under the team's ownership. The user's profile and private context serve the individual developer. A fresh teammate needs the project convention in the repository or its configured shared source.

## Sources

[Codex project instruction discovery](https://developers.openai.com/codex/guides/agents-md/)
