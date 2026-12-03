"""Translate instructions for engineering discovery while retaining TSH's attachment records."""

from pathlib import Path


DISCOVERY_SKILLS = {
    "discovering-technical-context", "reviewing-code", "auditing-application-security",
    "capturing-ui-evidence", "managing-decision-records", "managing-git-worktrees",
    "architecting-php-code", "implementing-symfony-applications",
}
DISCOVERY = (
    "For each touched directory, read the applicable Codex project instructions from the root "
    "to that directory. In each directory use the first nonempty `AGENTS.override.md`, "
    "`AGENTS.md`, or configured fallback. Read the rule sources those files name for the "
    "touched paths. In an attached project also read the existing TSH pointer in `CLAUDE.md` "
    "or `CLAUDE.local.md` when locating its project-checks or knowledge-base records."
)


def engineering_context(text: str, relative: Path) -> str:
    """Apply Codex discovery to each skill and to both copies of a native role's instructions."""
    if relative.parts[:2] == ("skills", "capturing-project-checks"):
        return project_checks(text, relative)
    if relative == Path("agents/change-reviewer.md"):
        return text.replace(
            "Read `CLAUDE.md` and each `.claude/rules/*.md` whose `paths` match a\nchanged file.",
            DISCOVERY + " Read TSH's original `CLAUDE.md` and the matching source "
            "rules for changes to upstream content.",
        )
    discovery = (
        relative.parts[0] == "skills" and relative.parts[1] in DISCOVERY_SKILLS
        or relative in {Path("agents/security-auditor.md"), Path("shared/discovering-infrastructure-context.md")}
    )
    if not discovery or "CLAUDE.md" not in text:
        return text
    # The original product knowledge-base documents and settings still carry
    # real ownership and protected blocks. Only translate discovery guidance.
    text = text.replace("`AGENTS.md`/`CLAUDE.md`", "`AGENTS.md`")
    text = text.replace("CLAUDE.md", "AGENTS.md")
    text = text.replace("AGENTS.md, .claude/rules", "AGENTS.md, applicable scoped rules")
    text = text.replace("path-scoped rules under `.claude/rules/`", "applicable rule files named by these instructions")
    text = text.replace("its `.claude/rules/`", "its referenced scoped rules")
    text = text.replace("`AGENTS.md`, `.claude/rules/`", "`AGENTS.md`, referenced scoped rules")
    text = text.replace("a path-scoped rule where it is loaded automatically", "a scoped rule referenced for the applicable paths")
    if "\n" in text:
        return text.rstrip() + "\n\n" + DISCOVERY + "\n"
    return text


def project_checks(text: str, relative: Path) -> str:
    """The project-checks block follows the effective team file or its private local pointer."""
    text = text.replace(".claude/skills/", ".agents/skills/")
    text = text.replace("`CLAUDE.md` or `AGENTS.md`", "the effective Codex instruction file")
    text = text.replace("the project’s `CLAUDE.md`", "the project's active Codex instruction file")
    text = text.replace("The project's `CLAUDE.md`", "The project's active Codex instruction file")
    text = text.replace("it may cite `CLAUDE.md`", "it may cite the effective instruction file")
    text = text.replace("repository's `.claude/`", "repository's `.agents/skills/`")
    if relative.name != "SKILL.md":
        return text.replace(
            "Read the block and the generated skills **from disk**: HTML comments are stripped\n"
            "from the copy in context, so only the files show the record line.",
            "Read the block, its complete record line and the generated skills directly from disk.",
        )
    text = text.replace("points `CLAUDE.md`", "points `AGENTS.md`")
    text = text.replace("rather than `CLAUDE.md`", "rather than the active `AGENTS.md`")
    text = text.replace("names them in `CLAUDE.md`", "names them in the effective Codex instruction file")
    text = text.replace("`CLAUDE.md` and `.claude/rules/` in general", "Project instructions and scoped rules in general")
    text = text.replace("the traps `CLAUDE.md` or the README name", "the traps the effective project instructions or README name")
    if "| MUST | Read `CLAUDE.md`, `CLAUDE.local.md`" in text:
        start = text.index("| MUST | Read `CLAUDE.md`, `CLAUDE.local.md`")
        end = text.index("A `tsh:project-context` block", start)
        text = (text[:start] + "| MUST | " + DISCOVERY + " Read the effective instructions and "
                "both existing TSH pointer files from disk, including all fence markers and record lines. "
                "Read `.codex/config.toml`, `.claude/settings.json` and `.claude/settings.local.json` "
                "for the recorded attachment choice. " + text[end:])
        text = text.replace("read the four files in the main checkout too", "read the same files in the main checkout too")
    text = text.replace("root `CLAUDE.md`\nin a repository", "the effective root Codex instruction file\nin a repository")
    if "- A committed repository with **only" in text:
        start = text.index("- A committed repository with **only")
        end = text.index("\n```markdown", start)
        text = (text[:start] + "- In team mode, use the active root override, native file or configured fallback. "
                "Preserve existing links and their owner. With no active file, create `AGENTS.md` containing "
                "this block and identify core context setup as the owner of the remaining instructions.\n" + text[end:])
    return text.replace("with `/context` in a\nfresh session",
                        "in a fresh Codex skills inventory and rendered project instructions")
