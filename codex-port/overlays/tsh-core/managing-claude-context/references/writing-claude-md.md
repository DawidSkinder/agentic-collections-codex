# Writing AGENTS.md

Use this reference when creating or trimming a `AGENTS.md`, root or nested. The
target is under 200 lines. Adherence drops as the file grows, so length is not a
style preference here — it is the property that makes the file work.

## 1. Where the file goes

| Path | Scope |
| --- | --- |
| `AGENTS.md` at the repository root | Shared project instructions |
| `<subdir>/AGENTS.md` | Instructions owned by that part of the repository |
| `$CODEX_HOME/AGENTS.md` (normally `~/.codex/AGENTS.md`) | The user's personal instructions across projects |

Resolve the active project instruction file before reading or editing `AGENTS.md`. Obtain authorization wherever the project reserves instruction edits. In client-local mode keep team-tracked instructions untouched. At each directory from the repository root to the working directory, Codex selects the first nonempty `AGENTS.override.md`, `AGENTS.md`, or configured fallback in order. Respect existing overrides, links and fallback ownership. For work in another subtree, inspect the applicable chain there. Retain TSH's fenced blocks byte for byte in every source file, including the original team or client-local Claude pointer.

Codex reads personal instructions from `AGENTS.override.md` when present and nonempty, otherwise from `AGENTS.md` in its home. Team setup must respect the existing owner and authorization for changes there. A client-local TSH pointer stays in its existing ignored file. Read it explicitly when the workflow calls for it.

## 2. The content contract

A root `AGENTS.md` answers four questions and stops:

1. **What is this repository?** One or two sentences. Not a feature tour.
2. **How do I build, test and run it?** The exact commands, verified by running
   them. Name the package manager. If commands must run from a subdirectory, say so.
3. **What would a newcomer get wrong?** The conventions that differ from the tool's
   defaults, the pitfalls, the things that look wrong but are deliberate.
4. **Where is everything else?** Pointers to the rules directory, the decision index,
   and any nested `AGENTS.md` files.

Everything else belongs to another layer. Check it against
[`choosing-the-layer.md`](./choosing-the-layer.md) before writing it here.

## 3. What to cut

Cut on sight:

- Directory trees and file listings — Codex reads the filesystem
- Dependency lists that restate the manifest
- Architecture overviews that restate the module structure
- Anything a linter, formatter or type-checker enforces
- Procedures longer than about three steps — move them to a skill
- Aspirational rules nobody follows; they teach the model the file is unreliable
- Workarounds for older model limitations, which become pure overhead once the
  limitation is gone

The test for keeping a line: would a competent newcomer get this wrong by reading
the code alone? If no, cut it.

**Never cut a tool-owned block.** Text between `<!-- tsh:<name> START` and
`<!-- tsh:<name> END -->` — the `tsh:project-context` pointer to a project's knowledge
base is one — belongs to the TSH tool that wrote it. Keep it byte for byte, wherever
it sits; trim around it. A plugin hook may deny an edit that touches it.

## 4. Write instructions the model can evaluate

Specific beats general, and checkable beats aspirational:

| Instead of | Write |
| --- | --- |
| Format code properly | Use 2-space indentation |
| Test your changes | Run `npm test` before committing |
| Keep files organised | API handlers live in `src/api/handlers/` |
| Handle errors well | Throw `AppError` subclasses; never return `null` for failure |

Group with headers and bullets rather than paragraphs. Contradictions are worse than
omissions — when two instructions conflict, the model picks one arbitrarily, so
re-read the whole file after editing any part of it.

## 5. Working-directory scope

Root instructions apply across the project. Closer instructions on the launch directory's ancestor chain refine them. Keep shared requirements in the root. A package that owns different conventions keeps only those differences in its own file. If you enter that package from a root session, read its effective file before working there. A fresh `codex debug prompt-input` in the package shows what a session started there receives.

## 6. Interoperability

Keep an existing Claude instruction file or link when the team still uses it. An explicit Codex fallback named in `project_doc_fallback_filenames` can select an existing team's source. Follow the established owner before changing it. When both hosts have instructions, keep each host's startup commands in its own file and direct both to shared policy sources as needed. Codex reads a referenced file when it receives an explicit direction to do so. Never create a self-reference.

## 7. Maintenance

Treat these files as code:

- Review `AGENTS.md` changes in pull requests, so conventions track the code
- Re-check after a major model release; instructions written around an older model's
  limitation become overhead once it is gone
- Inspect tool-owned HTML comments in the file on disk and preserve their exact bytes

When the file is already too large, [`auditing-for-drift.md`](./auditing-for-drift.md)
covers trimming an existing file rather than writing a new one.

## 8. The vocabulary block

A repository with a domain dictionary carries a dedicated block in the root file
instead of the artifact itself. Budget it at **~15 lines**:

- the canonical-language rule — read the dictionary before naming anything new
- the handful of banned substitutions that matter most, not the full term table
- a backticked pointer to the full dictionary, `docs/domain-dictionary.md` by
  default — never a bare `@` import, so the instruction explicitly names when to read the artifact

The full dictionary is never inlined here, at any size. See
[`adopting-a-domain-dictionary.md`](./adopting-a-domain-dictionary.md) for the
two-tier shape this block is half of.

## Sources

[Codex project instruction discovery](https://developers.openai.com/codex/guides/agents-md/)
