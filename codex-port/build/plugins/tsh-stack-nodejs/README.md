# TSH Stack: Node.js for Codex

TSH conventions for TypeScript on Node.js: compiler configuration for a Node runtime, and NestJS API implementation and review.

## Use in a project

This plugin is enabled in the standalone collection. Extract the ZIP, run `git init` in the extracted folder, open it as a trusted Codex project and start a fresh chat. Review the project hooks when Codex prompts.

To enable this plugin in another trusted Git repository, run these commands from the **distribution root** containing `codex-port/`. Replace the target path with that repository's path.

```sh
codex plugin marketplace add .
python3 codex-port/plugin.py enable tsh-stack-nodejs --project "/path/to/project"
```

Register the marketplace once per distribution. Start a fresh chat in the target project after changing plugin state. For a plugin with workers, trust the project’s TSH role synchronization hook. After a native toggle or update it refreshes the workers and asks you to reopen the chat if the role list changed. You can also run `python3 codex-port/plugin.py sync tsh-stack-nodejs --project "/path/to/project"` before opening the chat.

## Skills

Use the qualified name in a Codex chat.

- [configuring-typescript-for-nodejs](skills/configuring-typescript-for-nodejs/SKILL.md) · `$tsh-stack-nodejs:configuring-typescript-for-nodejs`
- [implementing-nestjs-api](skills/implementing-nestjs-api/SKILL.md) · `$tsh-stack-nodejs:implementing-nestjs-api`
- [modelling-types-for-nodejs](skills/modelling-types-for-nodejs/SKILL.md) · `$tsh-stack-nodejs:modelling-types-for-nodejs`

[Original TSH guide for Claude Code](UPSTREAM-README.md) · [TSH release history](CHANGELOG.md)
