# TSH Product Testing for Codex

Quality assurance: Playwright end-to-end tests proven stable by repeated headless runs, and WCAG 2.1 AA accessibility audits that report the success criterion behind every finding.

## Use in a project

This plugin is enabled in the standalone collection. Extract the ZIP, run `git init` in the extracted folder, open it as a trusted Codex project and start a fresh chat. Review the project hooks when Codex prompts.

To enable this plugin in another trusted Git repository, run these commands from the **distribution root** containing `codex-port/`. Replace the target path with that repository's path.

```sh
codex plugin marketplace add .
python3 codex-port/plugin.py enable tsh-product-testing --project "/path/to/project"
```

Register the marketplace once per distribution. Start a fresh chat in the target project after changing plugin state. For a plugin with workers, trust the project’s TSH role synchronization hook. After a native toggle or update it refreshes the workers and asks you to reopen the chat if the role list changed. You can also run `python3 codex-port/plugin.py sync tsh-product-testing --project "/path/to/project"` before opening the chat.

## Skills

Use the qualified name in a Codex chat.

- [auditing-accessibility](skills/auditing-accessibility/SKILL.md) · `$tsh-product-testing:auditing-accessibility`
- [writing-playwright-e2e-tests](skills/writing-playwright-e2e-tests/SKILL.md) · `$tsh-product-testing:writing-playwright-e2e-tests`

## Workers

The owning workflow dispatches these native Codex roles.

- `tsh-product-testing--e2e-engineer`

## Bundled MCP servers

`tsh-product-testing-questions`.

[Original TSH guide for Claude Code](UPSTREAM-README.md) · [TSH release history](CHANGELOG.md)
