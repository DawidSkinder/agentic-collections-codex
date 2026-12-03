# TSH Stack: Azure for Codex

Azure-specific infrastructure guidance: Terraform module patterns for VNet, AKS, Flexible Server, Blob Storage, Application Gateway and Key Vault, Managed Identity and private-endpoint defaults, and a full evidence-based Azure cost and tagging audit driven by Resource Graph and Cost Management.

## Use in a project

This plugin is enabled in the standalone collection. Extract the ZIP, run `git init` in the extracted folder, open it as a trusted Codex project and start a fresh chat. Review the project hooks when Codex prompts.

To enable this plugin in another trusted Git repository, run these commands from the **distribution root** containing `codex-port/`. Replace the target path with that repository's path.

```sh
codex plugin marketplace add .
python3 codex-port/plugin.py enable tsh-stack-azure --project "/path/to/project"
```

Register the marketplace once per distribution. Start a fresh chat in the target project after changing plugin state. For a plugin with workers, trust the project’s TSH role synchronization hook. After a native toggle or update it refreshes the workers and asks you to reopen the chat if the role list changed. You can also run `python3 codex-port/plugin.py sync tsh-stack-azure --project "/path/to/project"` before opening the chat.

## Skills

Use the qualified name in a Codex chat.

- [auditing-azure-cost](skills/auditing-azure-cost/SKILL.md) · `$tsh-stack-azure:auditing-azure-cost`
- [implementing-azure-terraform](skills/implementing-azure-terraform/SKILL.md) · `$tsh-stack-azure:implementing-azure-terraform`

[Original TSH guide for Claude Code](UPSTREAM-README.md) · [TSH release history](CHANGELOG.md)
