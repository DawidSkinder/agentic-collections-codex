# TSH Platform Engineering for Codex

Infrastructure, CI/CD and deployment the TSH way: Terraform modules, pipelines with OIDC and plan gates, production-shaped Kubernetes workloads, observability with SLOs, secrets management, and evidence-based cloud cost audits.

## Use in a project

This plugin is enabled in the standalone collection. Extract the ZIP, run `git init` in the extracted folder, open it as a trusted Codex project and start a fresh chat. Review the project hooks when Codex prompts.

To enable this plugin in another trusted Git repository, run these commands from the **distribution root** containing `codex-port/`. Replace the target path with that repository's path.

```sh
codex plugin marketplace add .
python3 codex-port/plugin.py enable tsh-platform-engineering --project "/path/to/project"
```

Register the marketplace once per distribution. Start a fresh chat in the target project after changing plugin state. For a plugin with workers, trust the project’s TSH role synchronization hook. After a native toggle or update it refreshes the workers and asks you to reopen the chat if the role list changed. You can also run `python3 codex-port/plugin.py sync tsh-platform-engineering --project "/path/to/project"` before opening the chat.

## Skills

Use the qualified name in a Codex chat.

- [deploying-to-kubernetes](skills/deploying-to-kubernetes/SKILL.md) · `$tsh-platform-engineering:deploying-to-kubernetes`
- [designing-multi-cloud-architecture](skills/designing-multi-cloud-architecture/SKILL.md) · `$tsh-platform-engineering:designing-multi-cloud-architecture`
- [implementing-ci-cd-pipelines](skills/implementing-ci-cd-pipelines/SKILL.md) · `$tsh-platform-engineering:implementing-ci-cd-pipelines`
- [implementing-observability](skills/implementing-observability/SKILL.md) · `$tsh-platform-engineering:implementing-observability`
- [implementing-terraform-modules](skills/implementing-terraform-modules/SKILL.md) · `$tsh-platform-engineering:implementing-terraform-modules`
- [managing-secrets](skills/managing-secrets/SKILL.md) · `$tsh-platform-engineering:managing-secrets`
- [optimizing-cloud-cost](skills/optimizing-cloud-cost/SKILL.md) · `$tsh-platform-engineering:optimizing-cloud-cost`

## Workers

The owning workflow dispatches these native Codex roles.

- `tsh-platform-engineering--devops-engineer`
- `tsh-platform-engineering--infrastructure-auditor`

## Bundled MCP servers

`tsh-platform-engineering-questions`.

[Original TSH guide for Claude Code](UPSTREAM-README.md) · [TSH release history](CHANGELOG.md)
