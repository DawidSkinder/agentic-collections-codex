# TSH Stack: PostgreSQL for Codex

TSH practices for PostgreSQL 14–18, whatever ORM sits on top: schema migrations that run against live traffic without blocking it, finding and fixing slow queries from pg_stat_statements and EXPLAIN plans, and table design with types and constraints that keep bad data out.

## Use in a project

This plugin is enabled in the standalone collection. Extract the ZIP, run `git init` in the extracted folder, open it as a trusted Codex project and start a fresh chat. Review the project hooks when Codex prompts.

To enable this plugin in another trusted Git repository, run these commands from the **distribution root** containing `codex-port/`. Replace the target path with that repository's path.

```sh
codex plugin marketplace add .
python3 codex-port/plugin.py enable tsh-stack-postgresql --project "/path/to/project"
```

Register the marketplace once per distribution. Start a fresh chat in the target project after changing plugin state. For a plugin with workers, trust the project’s TSH role synchronization hook. After a native toggle or update it refreshes the workers and asks you to reopen the chat if the role list changed. You can also run `python3 codex-port/plugin.py sync tsh-stack-postgresql --project "/path/to/project"` before opening the chat.

## Skills

Use the qualified name in a Codex chat.

- [designing-postgresql-schemas](skills/designing-postgresql-schemas/SKILL.md) · `$tsh-stack-postgresql:designing-postgresql-schemas`
- [migrating-postgresql-schemas](skills/migrating-postgresql-schemas/SKILL.md) · `$tsh-stack-postgresql:migrating-postgresql-schemas`
- [optimizing-postgresql-queries](skills/optimizing-postgresql-queries/SKILL.md) · `$tsh-stack-postgresql:optimizing-postgresql-queries`

[Original TSH guide for Claude Code](UPSTREAM-README.md) · [TSH release history](CHANGELOG.md)
