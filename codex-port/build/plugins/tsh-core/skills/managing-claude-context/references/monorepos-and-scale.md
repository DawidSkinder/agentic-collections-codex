# Monorepos and scale

Use this reference when the repository has packages or subsystems with different
owners. The defaults are tuned for a single small project; at scale they fill the
context window with instructions unrelated to the task, which costs tokens and
degrades the model's output.

## 1. The split trigger

One root `AGENTS.md` covering every subsystem has two failure modes and no third
option: it grows until it costs every session dearly and adherence collapses, or it
stays short by staying generic and stops being useful.

**Split downward when the root file starts growing per-package or per-subsystem
sections.** That is the signal, and it arrives well before the 200-line limit. A
root file with an "API conventions" heading and a "Frontend conventions" heading has
already outgrown its layer, even at 80 lines.

After the split, the root file orients and the leaves specify:

- **Root** — what the repository is, where the packages are, which commands run
  where, and pointers to the other layers
- **Per-package or per-subsystem** — that area's stack, commands and conventions

In a monorepo that is one file per package. In a large single tree it is one per
subsystem — `src/db/`, `src/api/` — and everything on this page applies unchanged.

**Bounded contexts are a split trigger too.** When a term means something different
per package — `packages/billing` calls it an `Invoice`, `packages/support` calls the
same concept a `Case` — a domain dictionary's per-context slice belongs in that
package's nested `AGENTS.md`, not a second root-level dictionary. Whether it lives
there or stays centrally maintained is the ownership question §2 already answers; it
is not a new predicate.

## 2. Nested AGENTS.md or a path-scoped rule?

Both target instructions at part of the tree. They differ in where the file lives
and when it loads.

| Approach | File location | Loads when | Use when |
| --- | --- | --- | --- |
| Per-directory `AGENTS.md` | Inside the directory, beside its code | When it is on the launch directory chain, or explicitly read for work there | The directory's owners maintain their own conventions and want them versioned with the code |
| Centrally owned path-scoped rule | The project’s shared rules directory | When the active instruction directs Codex to the rule for a matching file | Conventions are maintained centrally, or one rule applies to many scattered paths |

**The deciding question is ownership, not file count.** A rule the platform team
maintains for everyone belongs in the shared rules directory, however many directories it
touches. A convention the payments team owns belongs in `packages/payments/AGENTS.md`,
where their reviewers will see it change.

Two secondary tie-breakers, when ownership does not decide it:

- A convention that follows a *file type* wherever it appears — every `*.test.ts` in
  the repo — is a rule. A convention that follows a *place* is a nested file.
- Directory guidance applies throughout its subtree. Scope a central rule to specific path patterns. When the constraint is about one file type inside one package, the rule is
  the sharper instrument.

## 3. Working-directory scope

Starting in `packages/api/` includes the applicable root and API instructions. From the root, read the effective instructions for any deeper target directory before working there. Scope belongs to the task directory and the actual files. File-read permissions come from the active sandbox. Compare `codex debug prompt-input` at the root and in the package to see the startup difference.

## 4. Focusing on a package

Open a fresh Codex session at the package you need. Keep unrelated package guidance in its own directory. Preserve global policy and team instructions, and check the actual scope of any configuration before proposing a change.

## 5. Per-directory skills

The repository can keep package-owned skills in `<subdir>/.agents/skills/` and shared skills in root `.agents/skills/`. Inspect the skill inventory from the package's working directory. For guidance specific to a file pattern, name that condition and when to load the skill in the appropriate project instructions.

## 6. Skill listings at scale

Lead skill descriptions with the words used in real requests. Keep shared procedures at the root and publish reusable versioned procedures in plugins. Native plugin skills use names such as `$tsh-core:managing-claude-context`. Check the skill inventory and startup prompt from the intended working directory.

## 7. When layering stops scaling

Per-directory files eventually become hard to govern: conventions drift, files go
stale, and nobody owns the root. At that point the fix is ownership, not more files.
Move reference content out of always-loaded memory files into mechanisms that load
on demand — skills for procedures, a plugin for versioned bundles a platform team
maintains centrally.

If the repository already uses a trusted Codex startup hook for scoped context, verify its output in a fresh session.

## Sources

[Codex project instruction discovery](https://developers.openai.com/codex/guides/agents-md/)
