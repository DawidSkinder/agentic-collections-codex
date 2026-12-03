# TSH Stack: PHP for Codex

TSH conventions for PHP 7.4–8.5 and Symfony 5.4–8.x: version-aware design and implementation (YAGNI and KISS first, justified patterns, refactoring, PSR-12), Symfony framework features with their version differences, and a PHP code reviewer agent.

## Use in a project

This plugin is enabled in the standalone collection. Extract the ZIP, run `git init` in the extracted folder, open it as a trusted Codex project and start a fresh chat. Review the project hooks when Codex prompts.

To enable this plugin in another trusted Git repository, run these commands from the **distribution root** containing `codex-port/`. Replace the target path with that repository's path.

```sh
codex plugin marketplace add .
python3 codex-port/plugin.py enable tsh-stack-php --project "/path/to/project"
```

Register the marketplace once per distribution. Start a fresh chat in the target project after changing plugin state. For a plugin with workers, trust the project’s TSH role synchronization hook. After a native toggle or update it refreshes the workers and asks you to reopen the chat if the role list changed. You can also run `python3 codex-port/plugin.py sync tsh-stack-php --project "/path/to/project"` before opening the chat.

## Skills

Use the qualified name in a Codex chat.

- [architecting-php-code](skills/architecting-php-code/SKILL.md) · `$tsh-stack-php:architecting-php-code`
- [implementing-symfony-applications](skills/implementing-symfony-applications/SKILL.md) · `$tsh-stack-php:implementing-symfony-applications`

## Workers

The owning workflow dispatches these native Codex roles.

- `tsh-stack-php--php-code-reviewer`

[Original TSH guide for Claude Code](UPSTREAM-README.md) · [TSH release history](CHANGELOG.md)
