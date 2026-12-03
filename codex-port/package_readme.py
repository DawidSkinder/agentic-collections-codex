"""Write the teammate-facing README for an installed Codex package."""

import json


USAGE = {
    "tsh-product-management": """## Try a workshop

Save workshop notes in `specifications/inputs/workshop.md`. In a fresh Codex chat, enter:

```text
$tsh-product-management:explore-materials specifications/inputs/workshop.md
```

The workshop owner reviews scope (0), extraction (1), quality suggestions (1.5), the roadmap (1.75) and the Jira push (2). The workflow records each decision before acting on it. For Jira, enable the core plugin's Atlassian connection, use an interactive client for the approval forms, and review the project's hooks. The push gate applies to the named project and scope. Hook trust and connector sign-in are separate from that decision.""",
    "tsh-core": """## Connecting tools

The package supplies the remote Atlassian, Figma and Context7 servers. Use Codex's MCP settings to connect the accounts needed for your task. For the optional Figma desktop server, enable it in the Figma app first, then register its local address from a terminal:

```sh
codex mcp add figma-desktop --url http://127.0.0.1:3845/mcp
```

The context-maintenance skills use Codex project instructions. The extension-authoring skill keeps its original purpose of creating Claude Code extensions.""",
    "tsh-product-engineering": """## UI verification

For a Figma-backed review, enable the core package and sign in to its Figma server. Engineering supplies the complete URL, locale, authentication and design-conflict form in one round. The capture workflow uses the Playwright CLI and the UI reviewer owns the verification decision.""",
    "tsh-stack-aws": """## AWS documentation

The bundled read-only documentation server requires `uvx` on your PATH. Access to live AWS resources, when the workflow calls for it, uses the operator's own credentials.""",
    "tsh-stack-gcp": """## Google Cloud prerequisites

The bundled servers start through `npx`. The gcloud server needs the Google Cloud CLI and the operator's own credentials for live project data. The TSH workflows use it to inspect project state.""",
}


def render(package, manifest, user_skills):
    name = manifest["name"]
    sections = [f"# {manifest['interface']['displayName']} for Codex", manifest["description"]]
    sections.append(f"""## Use in a project

This plugin is enabled in the standalone collection. Extract the ZIP, run `git init` in the extracted folder, open it as a trusted Codex project and start a fresh chat. Review the project hooks when Codex prompts.

To enable this plugin in another trusted Git repository, run these commands from the **distribution root** containing `codex-port/`. Replace the target path with that repository's path.

```sh
codex plugin marketplace add .
python3 codex-port/plugin.py enable {name} --project "/path/to/project"
```

Register the marketplace once per distribution. Start a fresh chat in the target project after changing plugin state. For a plugin with workers, trust the project’s TSH role synchronization hook. After a native toggle or update it refreshes the workers and asks you to reopen the chat if the role list changed. You can also run `python3 codex-port/plugin.py sync {name} --project "/path/to/project"` before opening the chat.""")
    if name in USAGE:
        sections.append(USAGE[name])

    if user_skills:
        links = [f"- [{skill}](skills/{skill}/SKILL.md) · `${name}:{skill}`" for skill in user_skills]
        sections.append("## Skills\n\nUse the qualified name in a Codex chat.\n\n" + "\n".join(links))
    roles = sorted((package / "shared/codex/roles").glob("*.toml"))
    if roles:
        sections.append("## Workers\n\nThe owning workflow dispatches these native Codex roles.\n\n"
                        + "\n".join(f"- `{role.stem}`" for role in roles))
    if not user_skills and not roles:
        sections.append("This package is TSH's reserved scaffold for the discipline.")
    servers = package / ".mcp.json"
    if servers.is_file():
        names = json.loads(servers.read_text(encoding="utf-8"))["mcpServers"]
        sections.append("## Bundled MCP servers\n\n" + ", ".join(f"`{server}`" for server in names) + ".")

    links = ["[Original TSH guide for Claude Code](UPSTREAM-README.md)"]
    if (package / "CHANGELOG.md").is_file():
        links.append("[TSH release history](CHANGELOG.md)")
    sections.append(" · ".join(links))
    return "\n\n".join(sections) + "\n"
