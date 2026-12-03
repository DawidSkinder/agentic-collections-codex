# Writing path-scoped rules

Use this reference when recording a convention that applies to some files but not
all. This is the layer most repositories skip, and skipping it is why their
`AGENTS.md` grows until nobody trusts it.

## 1. Layout

Maintain one Markdown rule per concern. Retain the repository's existing location and owner, including a TSH source rule under `.claude/rules/`. For a new rule choose the project's documented reference directory. Place its condition in the active Codex project instructions. Personal guidance belongs in the user's `$CODEX_HOME/AGENTS.md` and is edited only when requested.

## 2. Scope every rule you can

For an existing TSH rule, preserve its glob frontmatter. Put an instruction such as “When editing an existing file matching `src/api/**/*.ts`, read `.claude/rules/api.md` first” in the owning `AGENTS.md`. A rule file by itself leaves no active Codex pointer. Keep truly universal requirements in project instructions or point to them unconditionally.

An example of the shared rule source follows.

```markdown
---
paths:
  - "src/api/**/*.ts"
---

# API development

- Every endpoint validates its input before touching the database
- Errors use the standard error response shape in `src/api/errors.ts`
- Public endpoints carry an OpenAPI documentation comment
```

Leave `paths` off only when the rule genuinely applies to every session regardless
of which files are open — and prefer putting that in `AGENTS.md` instead, where a
reader will look for it.

An edit-time domain dictionary rule is a worked instance of this scoping: `paths:`
over the source globs a canonical term would appear in, then **pointing at** the
dictionary rather than restating it — the file path in backticks plus the naming
constraint, not the term table copied into the rule body. See
[`adopting-a-domain-dictionary.md`](./adopting-a-domain-dictionary.md) §3 for the
exact form; restating the table here creates a second copy that drifts from the
first the next time only one of them is edited.

## 3. Glob patterns

| Pattern | Matches |
| --- | --- |
| `**/*.ts` | All TypeScript files in any directory |
| `src/**/*` | All files under `src/` |
| `*.md` | Markdown files in the project root only |
| `src/components/*.tsx` | React components in one directory, not nested |
| `src/**/*.{ts,tsx}` | Brace expansion across extensions |

For a rule with multiple patterns, apply the instruction when any one matches.

```yaml
---
paths:
  - "src/**/*.{ts,tsx}"
  - "lib/**/*.ts"
  - "tests/**/*.test.ts"
---
```

## 4. Check the patterns

Match the globs to real checked-in paths. Exercise each alternative in brace groups, nested directories, and literal brackets. Account for the glob engine used by the local check. If a glob returns zero matches, check for a typo or stale directory. When the rule governs creation of a file that has never existed, route that procedure to a skill.

## 5. Write the rule to stand alone

State each constraint completely and keep the rule short. Put requirements that must hold project-wide in the active root instructions. Make the edit-time rule point to the source of a convention, such as the dictionary, and give the condition for reading it.

## 6. Sharing rules

A team rule needs a versioned source that a fresh clone can read. Verify any symlink on each supported checkout and retain the existing team ownership. Keep private personal references outside the shared setup.

## 7. Verify the rule

1. Confirm every predicate matches at least one existing file. Check an unrelated path as a negative example.
2. Run `codex debug prompt-input` from the root and relevant package directory. Find the instruction that names both the path condition and the rule.
3. For an existing matching file, follow that instruction and confirm the referenced source is readable. For an unrelated path, confirm the instruction does not apply.
4. Distinguish a typo or obsolete glob from guidance needed at creation time. Fix the former and put the latter in the creation skill.

## Sources

[Codex project instruction discovery](https://developers.openai.com/codex/guides/agents-md/)
