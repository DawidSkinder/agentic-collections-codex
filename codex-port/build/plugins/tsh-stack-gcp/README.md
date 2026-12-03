# TSH Stack: GCP for Codex

GCP-specific infrastructure guidance: Terraform module patterns for VPC, GKE, Cloud SQL, Cloud Storage and Cloud Run, Workload Identity and CMEK defaults, and a full evidence-based GCP cost and labelling audit that reads infrastructure code then validates it against the live project.

## Use in a project

This plugin is enabled in the standalone collection. Extract the ZIP, run `git init` in the extracted folder, open it as a trusted Codex project and start a fresh chat. Review the project hooks when Codex prompts.

To enable this plugin in another trusted Git repository, run these commands from the **distribution root** containing `codex-port/`. Replace the target path with that repository's path.

```sh
codex plugin marketplace add .
python3 codex-port/plugin.py enable tsh-stack-gcp --project "/path/to/project"
```

Register the marketplace once per distribution. Start a fresh chat in the target project after changing plugin state. For a plugin with workers, trust the project’s TSH role synchronization hook. After a native toggle or update it refreshes the workers and asks you to reopen the chat if the role list changed. You can also run `python3 codex-port/plugin.py sync tsh-stack-gcp --project "/path/to/project"` before opening the chat.

## Google Cloud prerequisites

The bundled servers start through `npx`. The gcloud server needs the Google Cloud CLI and the operator's own credentials for live project data. The TSH workflows use it to inspect project state.

## Skills

Use the qualified name in a Codex chat.

- [auditing-gcp-cost](skills/auditing-gcp-cost/SKILL.md) · `$tsh-stack-gcp:auditing-gcp-cost`
- [implementing-gcp-terraform](skills/implementing-gcp-terraform/SKILL.md) · `$tsh-stack-gcp:implementing-gcp-terraform`

## Bundled MCP servers

`gcp-gcloud`, `gcp-observability`, `gcp-storage`.

[Original TSH guide for Claude Code](UPSTREAM-README.md) · [TSH release history](CHANGELOG.md)
