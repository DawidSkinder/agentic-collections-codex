---
name: implementing-ci-cd-pipelines
description: "Owns release strategy in the delivery workflow: rollout stages, traffic promotion, health thresholds and rollback. Select this skill alone for a pipeline change that deploys to an existing cluster. Add a Kubernetes or telemetry skill only for separately requested changes to those artifacts. Designs and implements CI/CD pipelines on GitHub Actions, GitLab CI, Bitbucket Pipelines, Azure Pipelines or Jenkins: stage structure and caching, deployment strategy (rolling, blue-green, canary), OIDC federation for cloud credentials instead of stored keys, monorepo affected-only builds, and the plan-artifact and approval gates an infrastructure-as-code pipeline requires. Use when creating or changing a pipeline, wiring deployment or cloud authentication, or reviewing pipeline changes. Trigger on: creating or modifying a workflow or pipeline file, adding a deploy stage, choosing between rolling, blue-green and canary deployment, setting up OIDC so CI can reach AWS, Azure or GCP, speeding up a slow pipeline with caching or affected-only builds in an Nx or Turborepo monorepo, adding a Terraform plan-and-apply pipeline with approval gates, GitOps promotion between environments, or reviewing a pull request that touches CI configuration."
---

## Codex execution

- Read the inputs from the current request. Treat `$plugin:skill` references as Codex skills. Read the indicated skill's complete instructions and relevant references before applying its procedure.
- Use the session's file readers, search, patch, shell and plan tools for the equivalent upstream tools. Whenever the upstream workflow calls for the Codex user-input tool, submit exactly its original group of questions, headers, choices, descriptions and selection modes. Use the local `tsh-platform-engineering-questions` server's `ask_user` tool whenever available, including for single workshop gates. In project setup pass the fixed group ID. Supply the offered choices only, since the form provides Other. Use submitted answers for approvals. A decline grants no approval. For advisory discovery, follow the original workflow’s explicit declined-answer branch, if it has one. Cancellation or an unavailable complete form leaves the dependent step pending. When the adapter is absent, use a native structured question tool only if it represents the complete group. Never split groups, infer consent, or substitute a prose question.
- Dispatch a named TSH worker with its `<tsh-plugin>--<worker>` role and `fork_turns="none"`. The assignment is the worker's entire conversation context. Include the inputs TSH requires. Keep the main session's ownership, explicit delegation approvals, independent checks and merge order. Use the user's approved model and reasoning effort. Dispatch only when its plugin appears in this session’s enabled skill catalog and the project role matches the installed package. If stale, synchronize and reopen the project. Before dispatching a restricted role, verify its owning worker hook is trusted and active (the project hook for the repository's change reviewer). If the fresh context, role or required boundary is unavailable, stop that delegation. Use an in-chat path only where TSH permits one.
- If an example uses `$TSH_PLUGIN_ROOT` or `$TSH_SKILL_DIR`, set those variables in the same shell call from the loaded `SKILL.md` path. The skill directory contains `SKILL.md`; its grandparent is the plugin root. `$TSH_PROJECT_ROOT` is the current project's root. Resolve paths before running commands and quote them.

# Implementing CI/CD Pipelines

Match the project's platform and existing structure before adding anything. Two
pipelines built to different conventions in one repository cost more than either
saves.

## Applicability and Precedence

Read `$TSH_PLUGIN_ROOT/shared/discovering-infrastructure-context.md` first —
section 1 detects the platform. When a `*.plan.md` exists, its Technical Context
section is the primary source; do not re-discover what it already records.

## Non-negotiable Rules

| Severity | Rule |
| --- | --- |
| MUST | Use OIDC federation for cloud authentication on any platform that supports it. A stored long-lived cloud access key requires an explicit recorded reason. |
| MUST | Pin every action, image and tool version. `@latest` or `:latest` in a pipeline makes builds non-reproducible and turns an upstream release into an outage. |
| MUST | Gate production deployment behind environment protection with required reviewers. |
| MUST | Look up platform syntax against the version the project pins, with `context7`. Action input names change between majors and a stale snippet fails at runtime, not at review. |
| MUST | Document the rollback procedure for any deployment stage you add. A deploy with no stated rollback is not finished. |
| NEVER | Echo, print, or write a secret into pipeline output or an artifact. |
| NEVER | Skip or disable tests to make a pipeline pass. Report the failure instead. |

## Reference Loading

| Reference | Load when | Covers |
| --- | --- | --- |
| [Deployment strategies](./references/deployment-strategies.md) | Adding or changing how a release reaches an environment | Rolling, blue-green, canary, recreate — mechanics, rollback, database-migration interaction |
| [IaC pipelines](./references/iac-pipelines.md) | The pipeline runs Terraform, Terragrunt, or any other IaC tool | Plan/apply split, plan artifacts, remote state, security scanning, OIDC wiring, approval gates |

Read [iac-pipelines.md](./references/iac-pipelines.md) before writing any pipeline
that runs `terraform` — the plan-artifact rule there is the difference between
applying what was reviewed and applying something else.

## Pipeline structure

```text
Lint → Test → Build → Deploy (staging) → Deploy (production)
                ↓
        Artifacts & caching
```

Each stage independent and cacheable. A stage that cannot run on its own cannot be
retried on its own.

## Deployment strategy

| Strategy | Use when | Rollback | Risk |
| :-- | :-- | :-- | :-- |
| Rolling | Stateless, tolerates mixed versions in flight | Slow | Low |
| Blue-green | Instant rollback needed, or database migrations involved | Instant | Low |
| Canary | High traffic, gradual validation wanted | Instant | Very low |
| Recreate | Dev and test only, or a genuinely breaking change | Slow | High |

Mechanics in [deployment-strategies.md](./references/deployment-strategies.md).

## Credentials

| Scenario | Approach |
| :-- | :-- |
| AWS, Azure or GCP from GitHub Actions or GitLab CI | OIDC federation |
| AWS from Bitbucket Pipelines | OIDC — `oidc: true` on the step, a web-identity role trusting Bitbucket's identity provider |
| Multi-cloud | Vault with CI/CD auth |
| Small team, single platform | Platform-native secret store |

Implementation detail lives in
[managing secrets](../managing-secrets/SKILL.md).

## Monorepo builds

| Tool | Detected by | Approach |
| :-- | :-- | :-- |
| Nx | `nx.json` | `nx affected --target=build` |
| Turborepo | `turbo.json` | `turbo run build --filter=...[origin/main]` |
| Neither | — | Path filtering in the CI config |

## Procedure

1. **Discover** — read the shared context file and the plan's Technical Context.
   Identify the platform, branching strategy, and deployment targets.
2. **Look up syntax** for the pinned platform version with `context7`.
3. **Choose the deployment strategy** from the table above.
4. **Configure credentials** — OIDC first.
5. **Implement** the stages, with caching and pinned versions.
6. **Validate** before delivering: lint the config, and run the pipeline in dry-run or
   plan mode. For IaC pipelines, walk the checklist in
   [iac-pipelines.md](./references/iac-pipelines.md) — this is not optional.

## Checklist

- [ ] Secrets in the platform secret store, never in the config
- [ ] Dependency caching configured
- [ ] Branch protection on the default branch
- [ ] Required reviewers on the production environment
- [ ] Rollback procedure documented
- [ ] All versions pinned
- [ ] Artifact verified before deploy
- [ ] Pipeline validated in dry-run

## Output

Report the change as:

```markdown
## CI/CD Pipeline Summary

### Current state
### Proposed pipeline
- Platform, stages, deployment strategy

### Required setup
| Secret / Variable | Purpose | Where to configure |

### How to validate
### Files changed
```

Anything the user must configure outside the repository — a secret, an environment,
a cloud trust policy — belongs in **Required setup**. A pipeline that cannot run
until someone sets an unnamed variable is a broken delivery.

## Anti-Patterns

| Don't | Do |
| :-- | :-- |
| Secrets in config or logs | Platform secret store, referenced |
| `latest` tags and unpinned actions | Pinned versions everywhere |
| Skip tests for a quick fix | Fix the test or report the failure |
| Deploy without verifying the artifact | Verify, then deploy |
| Direct pushes to the default branch | Branch protection |
| One monolithic job | Independent, cacheable, retryable stages |

## Related skills in this plugin

- [Managing secrets](../managing-secrets/SKILL.md) — OIDC and secret store wiring
- [Implementing Terraform modules](../implementing-terraform-modules/SKILL.md) — what
  an IaC pipeline runs
- [Deploying to Kubernetes](../deploying-to-kubernetes/SKILL.md) — the deploy target
