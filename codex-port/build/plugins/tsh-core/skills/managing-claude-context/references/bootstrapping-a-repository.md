# Bootstrapping a repository

Use this reference when Step 1 found no existing context files. The goal of a first
pass is a small, entirely true `AGENTS.md` — not a complete one. Completeness is
what produces the 400-line file nobody trusts.

## 1. Inventory first

Use `$tsh-core:init` for the TSH setup workflow. Inspect any existing instruction files and the rendered prompt first. A generated draft is a starting point for the same verification and human review TSH requires.

## 2. Migrating from other agents

Inspect the project's native root and nested instructions, overrides, and active fallbacks. Also inventory Copilot's repository instructions, scoped `applyTo` files, Cursor rules, and existing Claude instructions. Preserve the team's ownership, verified meaning, and applicable paths. Put a directory-owned convention beside its code. Give centrally owned file-type rules an explicit conditional read instruction; keep procedures or semantic task triggers in a skill. Verify converted paths against existing files. Migration creates a maintenance obligation for each copy, so prefer a pointer to a shared source. Verify every claim before adopting it.

## 3. Inspection order

Read in this order, because each step tells you what the next one should confirm:

1. **`README.md` and `CONTRIBUTING.md`** — the conventions the team already wrote
   down. Do not restate them; note which are still true.
2. **The manifest** — `package.json`, `go.mod`, `pyproject.toml`, `composer.json`.
   Take the *scripts*, not the dependency list.
3. **CI configuration** — the most reliable source of the commands that actually
   have to pass. When CI and the README disagree, CI is right.
4. **Linter, formatter and type-checker configuration** — everything enforced here
   is something you must **not** write into `AGENTS.md`.
5. **Test setup** — how tests are located, named and run; what a test needs to have
   running before it passes.
6. **A representative slice of source** — two or three files in different areas,
   enough to see the conventions the tooling does not enforce.
7. **Existing `docs/decisions/`, `docs/adr/` or equivalent** — see
   [`indexing-decision-records.md`](./indexing-decision-records.md).

## 4. Run the commands

Every command that goes into `AGENTS.md` gets executed first. This is the single
highest-value step in a bootstrap and the one most often skipped.

Commands taken from a README are guesses until proven: they go stale, they assume a
package manager that changed, they omit a required environment variable, they need a
service that has to be running. A `AGENTS.md` whose build command fails teaches the
model that the file is unreliable, and it will weight the rest of it accordingly.

When a command cannot be run in the current environment, say so in the file rather
than asserting it works — "`npm run e2e` requires a local Postgres on 5432" is
useful; an unqualified `npm run e2e` that fails is not.

## 5. Ask rather than infer

A convention seen in one file is a coincidence. A convention seen in three files is
a pattern. A convention seen in three files that contradict each other is a question
for the team.

Ask when:

- Two areas of the codebase disagree and neither is obviously legacy
- A pattern looks deliberate but its rationale is not recoverable from the code
- The repository is mid-migration and both the old and new shapes are present

Never resolve these by picking the one you prefer. Write down what is settled, list
what is not, and let the team decide. An invented convention written confidently is
the worst possible outcome of this procedure — it is indistinguishable from a real
one and it propagates.

## 6. First pass, in order

1. Root `AGENTS.md`: what the repo is, the verified commands, the pitfalls, and
   pointers to the other layers. Under 200 lines, ideally far under.
2. One or two path-scoped rules for the conventions that clearly follow file types.
   Do not build the whole rule set up front — add rules when a convention is
   actually violated, so each one has evidence behind it.
3. A nested `AGENTS.md` per package **only** if the repository is already a monorepo
   with distinct owners. See [`monorepos-and-scale.md`](./monorepos-and-scale.md).
4. `docs/decisions/README.md` if decision records exist or the team wants them.
5. Verify with `codex debug prompt-input` at the root and affected subdirectories, then hand the result to a human who knows the project.
   A first pass is a proposal, not a finished artifact.

## Sources

[Codex project instruction discovery](https://developers.openai.com/codex/guides/agents-md/)
