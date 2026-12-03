# TSH Stack: MySQL for Codex

TSH practices for MySQL 8.0, 8.4 and 9.7 with InnoDB, Aurora MySQL included, whatever ORM sits on top: schema migrations that run against live traffic without blocking it or stalling replicas, finding and fixing slow queries from performance_schema and EXPLAIN ANALYZE, and table design with types, collations and constraints that keep bad data out.

## Use in a project

This plugin is enabled in the standalone collection. Extract the ZIP, run `git init` in the extracted folder, open it as a trusted Codex project and start a fresh chat. Review the project hooks when Codex prompts.

To enable this plugin in another trusted Git repository, run these commands from the **distribution root** containing `codex-port/`. Replace the target path with that repository's path.

```sh
codex plugin marketplace add .
python3 codex-port/plugin.py enable tsh-stack-mysql --project "/path/to/project"
```

Register the marketplace once per distribution. Start a fresh chat in the target project after changing plugin state. For a plugin with workers, trust the project’s TSH role synchronization hook. After a native toggle or update it refreshes the workers and asks you to reopen the chat if the role list changed. You can also run `python3 codex-port/plugin.py sync tsh-stack-mysql --project "/path/to/project"` before opening the chat.

## Skills

Use the qualified name in a Codex chat.

- [designing-mysql-schemas](skills/designing-mysql-schemas/SKILL.md) · `$tsh-stack-mysql:designing-mysql-schemas`
- [migrating-mysql-schemas](skills/migrating-mysql-schemas/SKILL.md) · `$tsh-stack-mysql:migrating-mysql-schemas`
- [optimizing-mysql-queries](skills/optimizing-mysql-queries/SKILL.md) · `$tsh-stack-mysql:optimizing-mysql-queries`

[Original TSH guide for Claude Code](UPSTREAM-README.md) · [TSH release history](CHANGELOG.md)
