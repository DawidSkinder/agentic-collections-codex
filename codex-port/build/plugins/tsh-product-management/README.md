# TSH Product Management for Codex

The business-analysis workflow end to end: discovery workshop materials — transcripts, Figma, PDFs, codebase context — become Jira-ready epics and user stories, a per-product domain dictionary and an outcome-based delivery roadmap, behind five human review gates, with a hook that, while a business-analysis session is open in the repository, refuses Jira writes to a project until the push gate is approved for that project. Also imports an existing Jira backlog for local iteration, and sets up a project's knowledge base — a `<project>-context` repository every code repository and role reads with cited sources and changes only through a branch and a pull request, with a second hook that guards the owner-managed project-context pointer. Seven read-only worker subagents keep the heavy reading out of the conversation.

## Use in a project

This plugin is enabled in the standalone collection. Extract the ZIP, run `git init` in the extracted folder, open it as a trusted Codex project and start a fresh chat. Review the project hooks when Codex prompts.

To enable this plugin in another trusted Git repository, run these commands from the **distribution root** containing `codex-port/`. Replace the target path with that repository's path.

```sh
codex plugin marketplace add .
python3 codex-port/plugin.py enable tsh-product-management --project "/path/to/project"
```

Register the marketplace once per distribution. Start a fresh chat in the target project after changing plugin state. For a plugin with workers, trust the project’s TSH role synchronization hook. After a native toggle or update it refreshes the workers and asks you to reopen the chat if the role list changed. You can also run `python3 codex-port/plugin.py sync tsh-product-management --project "/path/to/project"` before opening the chat.

## Try a workshop

Save workshop notes in `specifications/inputs/workshop.md`. In a fresh Codex chat, enter:

```text
$tsh-product-management:explore-materials specifications/inputs/workshop.md
```

The workshop owner reviews scope (0), extraction (1), quality suggestions (1.5), the roadmap (1.75) and the Jira push (2). The workflow records each decision before acting on it. For Jira, enable the core plugin's Atlassian connection, use an interactive client for the approval forms, and review the project's hooks. The push gate applies to the named project and scope. Hook trust and connector sign-in are separate from that decision.

## Skills

Use the qualified name in a Codex chat.

- [adding-project-context-workspace](skills/adding-project-context-workspace/SKILL.md) · `$tsh-product-management:adding-project-context-workspace`
- [analyze-materials](skills/analyze-materials/SKILL.md) · `$tsh-product-management:analyze-materials`
- [analyzing-discovery-context](skills/analyzing-discovery-context/SKILL.md) · `$tsh-product-management:analyzing-discovery-context`
- [domain-dictionary](skills/domain-dictionary/SKILL.md) · `$tsh-product-management:domain-dictionary`
- [explore-materials](skills/explore-materials/SKILL.md) · `$tsh-product-management:explore-materials`
- [extracting-epics-and-stories](skills/extracting-epics-and-stories/SKILL.md) · `$tsh-product-management:extracting-epics-and-stories`
- [formatting-jira-issues](skills/formatting-jira-issues/SKILL.md) · `$tsh-product-management:formatting-jira-issues`
- [initializing-project-context](skills/initializing-project-context/SKILL.md) · `$tsh-product-management:initializing-project-context`
- [managing-domain-dictionaries](skills/managing-domain-dictionaries/SKILL.md) · `$tsh-product-management:managing-domain-dictionaries`
- [navigating-project-context](skills/navigating-project-context/SKILL.md) · `$tsh-product-management:navigating-project-context`
- [orchestrating-business-analysis](skills/orchestrating-business-analysis/SKILL.md) · `$tsh-product-management:orchestrating-business-analysis`
- [planning-delivery-roadmaps](skills/planning-delivery-roadmaps/SKILL.md) · `$tsh-product-management:planning-delivery-roadmaps`
- [processing-workshop-transcripts](skills/processing-workshop-transcripts/SKILL.md) · `$tsh-product-management:processing-workshop-transcripts`
- [repairing-project-context-links](skills/repairing-project-context-links/SKILL.md) · `$tsh-product-management:repairing-project-context-links`
- [reviewing-backlog-quality](skills/reviewing-backlog-quality/SKILL.md) · `$tsh-product-management:reviewing-backlog-quality`
- [writing-project-knowledge](skills/writing-project-knowledge/SKILL.md) · `$tsh-product-management:writing-project-knowledge`

## Workers

The owning workflow dispatches these native Codex roles.

- `tsh-product-management--backlog-extractor`
- `tsh-product-management--backlog-quality-reviewer`
- `tsh-product-management--discovery-analyst`
- `tsh-product-management--jira-formatter`
- `tsh-product-management--roadmap-planner`
- `tsh-product-management--terminology-extractor`
- `tsh-product-management--transcript-cleaner`

## Bundled MCP servers

`tsh-questions`.

[Original TSH guide for Claude Code](UPSTREAM-README.md) · [TSH release history](CHANGELOG.md)
