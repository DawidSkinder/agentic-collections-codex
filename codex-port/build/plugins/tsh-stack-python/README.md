# TSH Stack: Python for Codex

TSH conventions for modern Python 3.12+: general implementation and review practices, and Pydantic v2/dataclass/SQLModel/SQLAlchemy 2.0 data modeling.

## Use in a project

This plugin is enabled in the standalone collection. Extract the ZIP, run `git init` in the extracted folder, open it as a trusted Codex project and start a fresh chat. Review the project hooks when Codex prompts.

To enable this plugin in another trusted Git repository, run these commands from the **distribution root** containing `codex-port/`. Replace the target path with that repository's path.

```sh
codex plugin marketplace add .
python3 codex-port/plugin.py enable tsh-stack-python --project "/path/to/project"
```

Register the marketplace once per distribution. Start a fresh chat in the target project after changing plugin state. If you update the package or change its native Codex switch directly, run `python3 codex-port/plugin.py sync tsh-stack-python --project "/path/to/project"` from the distribution root first.

## Skills

Use the qualified name in a Codex chat.

- [writing-data-models](skills/writing-data-models/SKILL.md) · `$tsh-stack-python:writing-data-models`
- [writing-modern-python](skills/writing-modern-python/SKILL.md) · `$tsh-stack-python:writing-modern-python`

[Original TSH guide for Claude Code](UPSTREAM-README.md) · [TSH release history](CHANGELOG.md)
