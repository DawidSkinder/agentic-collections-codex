---
name: implementing-observability
description: "Select for changes to telemetry, SLOs, alerting or diagnostics. A delivery pipeline can use an existing health check without changing observability. Implements metrics, logs, traces and alerting to a standard that supports an on-call rotation: choosing a stack (Prometheus/Grafana, Loki, Tempo or Jaeger, CloudWatch, Datadog, OpenTelemetry), RED and USE metrics, SLOs with error budgets, alerts that fire on user-visible symptoms and link to runbooks, and structured logging with trace correlation. Use when adding monitoring to a service, defining SLOs, writing alert rules, or fixing an alerting setup that pages too often. Trigger on: adding monitoring, metrics, logging or tracing to a service or cluster, choosing between Prometheus, CloudWatch, Datadog or OpenTelemetry, defining SLOs, SLIs or error budgets, writing or tuning Prometheus alert rules, alert fatigue and noisy pages, building a Grafana dashboard, distributed tracing across services, structured or JSON logging and trace-ID propagation, log retention and cost, or an incident that showed the team could not see what happened."
---

## Codex execution

- Read the inputs from the current request. Treat `$plugin:skill` references as Codex skills. Read the indicated skill's complete instructions and relevant references before applying its procedure.
- Use the session's file readers, search, patch, shell and plan tools for the equivalent upstream tools. Whenever the upstream workflow calls for the Codex user-input tool, submit exactly its original group of questions, headers, choices, descriptions and selection modes. Use the local `tsh-platform-engineering-questions` server's `ask_user` tool whenever available, including for single workshop gates. In project setup pass the fixed group ID. Supply the offered choices only, since the form provides Other. Use submitted answers for approvals. A decline grants no approval. For advisory discovery, follow the original workflow’s explicit declined-answer branch, if it has one. Cancellation or an unavailable complete form leaves the dependent step pending. When the adapter is absent, use a native structured question tool only if it represents the complete group. Never split groups, infer consent, or substitute a prose question.
- Dispatch a named TSH worker with its `<tsh-plugin>--<worker>` role and `fork_turns="none"`. The assignment is the worker's entire conversation context. Include the inputs TSH requires. Keep the main session's ownership, explicit delegation approvals, independent checks and merge order. Use the user's approved model and reasoning effort. Dispatch only when its plugin appears in this session’s enabled skill catalog and the project role matches the installed package. If stale, synchronize and reopen the project. Before dispatching a restricted role, verify its owning worker hook is trusted and active (the project hook for the repository's change reviewer). If the fresh context, role or required boundary is unavailable, stop that delegation. Use an in-chat path only where TSH permits one.
- If an example uses `$TSH_PLUGIN_ROOT` or `$TSH_SKILL_DIR`, set those variables in the same shell call from the loaded `SKILL.md` path. The skill directory contains `SKILL.md`; its grandparent is the plugin root. `$TSH_PROJECT_ROOT` is the current project's root. Resolve paths before running commands and quote them.

# Implementing Observability

The test of an observability setup is whether someone woken at 3am can tell what is
broken and what to do about it. Dashboards nobody opens and alerts nobody can act on
both fail that test while looking like coverage.

## Applicability and Precedence

Read `$TSH_PLUGIN_ROOT/shared/discovering-infrastructure-context.md` first —
section 5 detects the stack already in place. **Extend the existing stack.** A second
metrics system means two places to look during an incident, which is worse than one
imperfect place.

## Non-negotiable Rules

| Severity | Rule |
| --- | --- |
| MUST | Alert on user-visible symptoms, not on causes. A CPU threshold that pages nobody about a working service is how alert fatigue starts, and fatigue is what makes the real page get ignored. |
| MUST | Give every alert an owner, a severity, and a runbook link. An alert with no documented response is not actionable, and unactionable alerts get muted. |
| MUST | Propagate trace context across every service boundary. A trace that stops at the first hop cannot answer the question traces exist for. |
| MUST | Exclude PII, secrets, tokens and full request bodies from logs. Logs are widely readable, retained, and shipped to third parties. |
| MUST | Set a retention policy on every log stream and metric series. Unbounded retention is an unbounded bill and, for personal data, a compliance problem. |
| MUST | Emit structured logs with a consistent field set. Free-text logs cannot be queried when it matters. |
| NEVER | Define an SLO without an error budget, or set a target of 100%. A budget nobody can spend is a target nobody can make decisions against. |
| NEVER | Leave debug-level logging on in production as a default. |

## Reference Loading

| Reference | Load when | Covers |
| --- | --- | --- |
| [Choosing a stack](./references/choosing-a-stack.md) | No stack exists, or one is being replaced or extended | Metrics, logging and tracing options by scenario; the Kubernetes OpenTelemetry topology |
| [Metrics and SLOs](./references/metrics-and-slos.md) | Deciding what to measure, or defining SLOs | RED and USE methods, SLI queries, SLO and error-budget definition |
| [Alerting](./references/alerting.md) | Writing or tuning alert rules | Severity levels, alert quality rules, Prometheus rule template, runbook expectations |
| [Structured logging](./references/structured-logging.md) | Implementing or fixing logging | JSON format, required fields, trace correlation, what must never be logged |

Read [alerting.md](./references/alerting.md) before writing any alert rule — the
symptom-versus-cause distinction is the whole difference between a useful rotation and
an ignored one.

## The three pillars

| Pillar | Answers | Common tools |
| :-- | :-- | :-- |
| Metrics | Is it broken, and how badly? | Prometheus, CloudWatch, Datadog, Grafana |
| Logs | What exactly happened in this one case? | Loki, ELK, CloudWatch Logs, Splunk |
| Traces | Where in the request path did it go wrong? | Tempo, Jaeger, X-Ray, Datadog APM |

They are complementary, and the value comes from correlation: an alert fires on a
metric, the trace shows which hop is slow, the logs for that `trace_id` say why. A
setup where the three cannot be joined by a shared identifier is three setups.

## Procedure

1. **Discover** — the shared context file. Identify what already exists and extend it.
2. **Choose the stack** where nothing exists — see
   [choosing-a-stack.md](./references/choosing-a-stack.md).
3. **Instrument** — OpenTelemetry SDK or auto-instrumentation, so the backend stays
   replaceable.
4. **Configure collection** — collectors, exporters, storage, and retention.
5. **Define SLOs** — SLIs, targets, error budgets. See
   [metrics-and-slos.md](./references/metrics-and-slos.md).
6. **Write alerts** from the SLOs, each with a runbook. See
   [alerting.md](./references/alerting.md).
7. **Build dashboards** — one per service, answering "is this healthy" without
   scrolling.
8. **Write the runbooks.** An alert delivered without its runbook is unfinished work.

## Checklist

- [ ] Services emit metrics, logs and traces
- [ ] Trace IDs propagated across every service boundary
- [ ] Logs structured, with a consistent field set
- [ ] Logs, metrics and traces correlatable by a shared identifier
- [ ] SLOs defined with error budgets
- [ ] Every alert actionable, owned, and linked to a runbook
- [ ] Dashboards show service health at a glance
- [ ] Retention configured for logs and metrics
- [ ] PII and secrets excluded from logs
- [ ] On-call rotation defined for critical alerts

## Anti-Patterns

| Don't | Do |
| :-- | :-- |
| Alert on every threshold | Alert on user-impacting symptoms |
| Debug logging in production | Appropriate levels, raisable on demand |
| Unstructured messages | Structured JSON |
| Drop trace context at a boundary | Propagate it everywhere |
| Dashboards with fifty panels | One focused dashboard per service |
| Alerts without runbooks | Every alert links to its response |
| Keep logs forever | Retention driven by need and compliance |
| Measure only infrastructure | Measure what users experience |

## Related skills in this plugin

- [Deploying to Kubernetes](../deploying-to-kubernetes/SKILL.md) — cluster-level
  collection and workload metrics
- [Implementing CI/CD pipelines](../implementing-ci-cd-pipelines/SKILL.md) —
  deployment markers and pipeline visibility
- [Managing secrets](../managing-secrets/SKILL.md) — credentials for observability
  backends
- [Optimizing cloud cost](../optimizing-cloud-cost/SKILL.md) — log ingestion and
  metric cardinality are real line items
