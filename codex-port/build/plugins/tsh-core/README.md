# TSH Core for Codex

What every TSH teammate needs regardless of discipline or stack: safe Git worktree lifecycle management, the house standard for writing technical documents, authoring Claude Code extensions, Codex project instructions, the decision-record format and lifecycle, a one-command project setup that wires them all together, and three bundled MCP servers: Atlassian for Jira, Confluence and Bitbucket Cloud, Figma for design context, and Context7 for library documentation.

## Use in a project

This plugin is enabled in the standalone collection. Extract the ZIP, run `git init` in the extracted folder, open it as a trusted Codex project and start a fresh chat. Review the project hooks when Codex prompts.

To enable this plugin in another trusted Git repository, run these commands from the **distribution root** containing `codex-port/`. Replace the target path with that repository's path.

```sh
codex plugin marketplace add .
python3 codex-port/plugin.py enable tsh-core --project "/path/to/project"
```

Register the marketplace once per distribution. Start a fresh chat in the target project after changing plugin state. For a plugin with workers, trust the project’s TSH role synchronization hook. After a native toggle or update it refreshes the workers and asks you to reopen the chat if the role list changed. You can also run `python3 codex-port/plugin.py sync tsh-core --project "/path/to/project"` before opening the chat.

## Connecting tools

The package supplies the remote Atlassian, Figma and Context7 servers. Use Codex's MCP settings to connect the accounts needed for your task. For the optional Figma desktop server, enable it in the Figma app first, then register its local address from a terminal:

```sh
codex mcp add figma-desktop --url http://127.0.0.1:3845/mcp
```

The context-maintenance skills use Codex project instructions. The extension-authoring skill keeps its original purpose of creating Claude Code extensions.

## Skills

Use the qualified name in a Codex chat.

- [authoring-claude-extensions](skills/authoring-claude-extensions/SKILL.md) · `$tsh-core:authoring-claude-extensions`
- [init](skills/init/SKILL.md) · `$tsh-core:init`
- [managing-claude-context](skills/managing-claude-context/SKILL.md) · `$tsh-core:managing-claude-context`
- [managing-decision-records](skills/managing-decision-records/SKILL.md) · `$tsh-core:managing-decision-records`
- [managing-git-worktrees](skills/managing-git-worktrees/SKILL.md) · `$tsh-core:managing-git-worktrees`
- [writing-technical-documents](skills/writing-technical-documents/SKILL.md) · `$tsh-core:writing-technical-documents`

## Bundled MCP servers

`atlassian`, `figma`, `context7`.

[Original TSH guide for Claude Code](UPSTREAM-README.md) · [TSH release history](CHANGELOG.md)
