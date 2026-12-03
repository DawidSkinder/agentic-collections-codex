# TSH Stack: Serverless for Codex

TSH practices for AWS Lambda services on OSLS: which libraries we use and which we avoid, how a serverless project is structured, TypeScript and bundler configuration for a Lambda runtime, handler implementation with middleware, event validation and structured logging, and the service definition itself — least-privilege IAM, reserved concurrency, secrets resolved at runtime, Step Functions task rules, and checks over the packaged CloudFormation template. No bootstrap and no example project: the practices are what make a service come out TSH-shaped.

## Use in a project

This plugin is enabled in the standalone collection. Extract the ZIP, run `git init` in the extracted folder, open it as a trusted Codex project and start a fresh chat. Review the project hooks when Codex prompts.

To enable this plugin in another trusted Git repository, run these commands from the **distribution root** containing `codex-port/`. Replace the target path with that repository's path.

```sh
codex plugin marketplace add .
python3 codex-port/plugin.py enable tsh-stack-serverless --project "/path/to/project"
```

Register the marketplace once per distribution. Start a fresh chat in the target project after changing plugin state. For a plugin with workers, trust the project’s TSH role synchronization hook. After a native toggle or update it refreshes the workers and asks you to reopen the chat if the role list changed. You can also run `python3 codex-port/plugin.py sync tsh-stack-serverless --project "/path/to/project"` before opening the chat.

## Skills

Use the qualified name in a Codex chat.

- [configuring-serverless-service](skills/configuring-serverless-service/SKILL.md) · `$tsh-stack-serverless:configuring-serverless-service`
- [configuring-typescript-for-serverless](skills/configuring-typescript-for-serverless/SKILL.md) · `$tsh-stack-serverless:configuring-typescript-for-serverless`
- [implementing-lambda-functions](skills/implementing-lambda-functions/SKILL.md) · `$tsh-stack-serverless:implementing-lambda-functions`

## Bundled MCP servers

`tsh-stack-serverless-questions`.

[Original TSH guide for Claude Code](UPSTREAM-README.md) · [TSH release history](CHANGELOG.md)
