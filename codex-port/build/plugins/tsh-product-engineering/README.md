# TSH Product Engineering for Codex

Spec-driven feature implementation: committed plan files, delegated implementer subagents, a Figma-backed UI verification gate driven by Playwright-CLI capture, root-cause bug fixing guarded by a regression test, and TSH's structured pre-merge code review.

## Use in a project

This plugin is enabled in the standalone collection. Extract the ZIP, run `git init` in the extracted folder, open it as a trusted Codex project and start a fresh chat. Review the project hooks when Codex prompts.

To enable this plugin in another trusted Git repository, run these commands from the **distribution root** containing `codex-port/`. Replace the target path with that repository's path.

```sh
codex plugin marketplace add .
python3 codex-port/plugin.py enable tsh-product-engineering --project "/path/to/project"
```

Register the marketplace once per distribution. Start a fresh chat in the target project after changing plugin state. For a plugin with workers, trust the project’s TSH role synchronization hook. After a native toggle or update it refreshes the workers and asks you to reopen the chat if the role list changed. You can also run `python3 codex-port/plugin.py sync tsh-product-engineering --project "/path/to/project"` before opening the chat.

## UI verification

For a Figma-backed review, enable the core package and sign in to its Figma server. Engineering supplies the complete URL, locale, authentication and design-conflict form in one round. The capture workflow uses the Playwright CLI and the UI reviewer owns the verification decision.

## Skills

Use the qualified name in a Codex chat.

- [auditing-application-security](skills/auditing-application-security/SKILL.md) · `$tsh-product-engineering:auditing-application-security`
- [capturing-project-checks](skills/capturing-project-checks/SKILL.md) · `$tsh-product-engineering:capturing-project-checks`
- [creating-implementation-plans](skills/creating-implementation-plans/SKILL.md) · `$tsh-product-engineering:creating-implementation-plans`
- [debugging-code](skills/debugging-code/SKILL.md) · `$tsh-product-engineering:debugging-code`
- [discovering-technical-context](skills/discovering-technical-context/SKILL.md) · `$tsh-product-engineering:discovering-technical-context`
- [orchestrating-feature-implementation](skills/orchestrating-feature-implementation/SKILL.md) · `$tsh-product-engineering:orchestrating-feature-implementation`
- [reviewing-code](skills/reviewing-code/SKILL.md) · `$tsh-product-engineering:reviewing-code`
- [reviewing-ui](skills/reviewing-ui/SKILL.md) · `$tsh-product-engineering:reviewing-ui`

## Workers

The owning workflow dispatches these native Codex roles.

- `tsh-product-engineering--code-reviewer`
- `tsh-product-engineering--feature-verifier`
- `tsh-product-engineering--security-auditor`
- `tsh-product-engineering--software-engineer`
- `tsh-product-engineering--ui-capture-worker`
- `tsh-product-engineering--ui-engineer`
- `tsh-product-engineering--ui-reviewer`

## Bundled MCP servers

`tsh-product-engineering-questions`.

[Original TSH guide for Claude Code](UPSTREAM-README.md) · [TSH release history](CHANGELOG.md)
