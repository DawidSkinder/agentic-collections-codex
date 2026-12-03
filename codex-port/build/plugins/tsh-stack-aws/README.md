# TSH Stack: AWS for Codex

AWS-specific infrastructure guidance: Terraform module patterns for VPC, EKS, RDS and S3, Well-Architected defaults, and a full evidence-based AWS cost and tagging audit that reads infrastructure code then validates it against the live account.

## Use in a project

This plugin is enabled in the standalone collection. Extract the ZIP, run `git init` in the extracted folder, open it as a trusted Codex project and start a fresh chat. Review the project hooks when Codex prompts.

To enable this plugin in another trusted Git repository, run these commands from the **distribution root** containing `codex-port/`. Replace the target path with that repository's path.

```sh
codex plugin marketplace add .
python3 codex-port/plugin.py enable tsh-stack-aws --project "/path/to/project"
```

Register the marketplace once per distribution. Start a fresh chat in the target project after changing plugin state. For a plugin with workers, trust the project’s TSH role synchronization hook. After a native toggle or update it refreshes the workers and asks you to reopen the chat if the role list changed. You can also run `python3 codex-port/plugin.py sync tsh-stack-aws --project "/path/to/project"` before opening the chat.

## AWS documentation

The bundled read-only documentation server requires `uvx` on your PATH. Access to live AWS resources, when the workflow calls for it, uses the operator's own credentials.

## Skills

Use the qualified name in a Codex chat.

- [auditing-aws-cost](skills/auditing-aws-cost/SKILL.md) · `$tsh-stack-aws:auditing-aws-cost`
- [implementing-aws-terraform](skills/implementing-aws-terraform/SKILL.md) · `$tsh-stack-aws:implementing-aws-terraform`

## Bundled MCP servers

`aws-documentation`.

[Original TSH guide for Claude Code](UPSTREAM-README.md) · [TSH release history](CHANGELOG.md)
