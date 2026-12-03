# TSH Stack: Frontend for Codex

TSH conventions for browser-targeted frontend code: TypeScript compiler configuration for bundler-resolved applications, implementation conventions for any change to frontend code — React imports, components and hooks, module boundaries, and a Figma-first workflow when a design exists — and WCAG 2.1 AA accessibility implementation.

## Use in a project

This plugin is enabled in the standalone collection. Extract the ZIP, run `git init` in the extracted folder, open it as a trusted Codex project and start a fresh chat. Review the project hooks when Codex prompts.

To enable this plugin in another trusted Git repository, run these commands from the **distribution root** containing `codex-port/`. Replace the target path with that repository's path.

```sh
codex plugin marketplace add .
python3 codex-port/plugin.py enable tsh-stack-frontend --project "/path/to/project"
```

Register the marketplace once per distribution. Start a fresh chat in the target project after changing plugin state. For a plugin with workers, trust the project’s TSH role synchronization hook. After a native toggle or update it refreshes the workers and asks you to reopen the chat if the role list changed. You can also run `python3 codex-port/plugin.py sync tsh-stack-frontend --project "/path/to/project"` before opening the chat.

## Skills

Use the qualified name in a Codex chat.

- [configuring-typescript-for-frontend](skills/configuring-typescript-for-frontend/SKILL.md) · `$tsh-stack-frontend:configuring-typescript-for-frontend`
- [ensuring-accessibility](skills/ensuring-accessibility/SKILL.md) · `$tsh-stack-frontend:ensuring-accessibility`
- [implementing-frontend](skills/implementing-frontend/SKILL.md) · `$tsh-stack-frontend:implementing-frontend`

[Original TSH guide for Claude Code](UPSTREAM-README.md) · [TSH release history](CHANGELOG.md)
