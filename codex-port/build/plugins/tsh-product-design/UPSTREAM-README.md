> Original TSH guide for Claude Code. For this package use the [Codex guide](README.md).

# TSH Product Design

UI/UX design work, design systems, design review and Figma-driven flows.

## Install

```shell
/plugin marketplace add TheSoftwareHouse/agentic-collections
/plugin install tsh-product-design@tsh-agentic-collections
```

## What's in it

Nothing yet — this is a scaffold. `agents/` and `skills/` are empty on purpose.

## Contributing

Add an agent as `agents/<agent-name>.md`, a skill as `skills/<skill-name>/SKILL.md`.
Start from [`templates/agent.md`](https://github.com/TheSoftwareHouse/agentic-collections/blob/c6abe8ec81c7e538263425d616d98f66bee65c70/templates/agent.md) or
[`templates/SKILL.md`](https://github.com/TheSoftwareHouse/agentic-collections/blob/c6abe8ec81c7e538263425d616d98f66bee65c70/templates/SKILL.md), and read
[`CLAUDE.md`](https://github.com/TheSoftwareHouse/agentic-collections/blob/c6abe8ec81c7e538263425d616d98f66bee65c70/CLAUDE.md) for the conventions and the local test loop.

Once installed, components from this plugin are invoked as
`@tsh-product-design:<agent>` and `/tsh-product-design:<skill>`.
