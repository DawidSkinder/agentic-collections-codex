# TSH Agentic Collections for Codex — parity audit

This report records the pre-fix installation. See the [subsequent remediation and verification](VERIFICATION.md) for the current state.

**Verdict, 3 December 2026.** The installed project checkout contains the complete upstream plugin and skill inventory. It does **not** meet the requirement to preserve all TSH workflows and approval gates. The clearest failures are reproducible in a fresh project. They affect which skills Codex discovers, who can access external tools, how a project knowledge base is attached, and how a person gives setup approval. The business-analysis ledger and Jira decision policy have stronger evidence of fidelity than those parts of the port.

The comparison uses macOS, Codex CLI `0.173.0-alpha.4.1`, the installed plugin cache, and upstream commit `c6abe8ec81c7e538263425d616d98f66bee65c70`. That commit matched the local checkout and the remote `main` when checked. A package counts as installed when Codex actually lists it. A workflow counts as exercised only through the last action or human decision observed. [Pinned upstream source](https://github.com/TheSoftwareHouse/agentic-collections/tree/c6abe8ec81c7e538263425d616d98f66bee65c70)

The native runtime checks used the Codex executable bundled inside the installed ChatGPT desktop app. The already-open desktop chat advertised the two repository maintenance skills and omitted the 66 TSH plugin skill IDs from its supplied skill list. A newly opened desktop chat's picker and the complete interactive workshop were not independently exercised. The fresh native app-server inventory below establishes installation in the test project.

## What passed

| Area | Evidence | Limit |
| --- | --- | --- |
| Project installation | Codex listed 16 enabled packages, 66 skills, and four trusted hooks. All 16 installed package trees matched their generated copies file for file. An unrelated directory under the same profile loaded zero TSH skills and hooks. | This verifies the collection installation. A separately scaffolded project's shared plugin has a different result below. |
| Roles | The native dispatch tool advertised all 18 plugin workers and the repository change reviewer. One named discovery analyst ran under GPT‑6.2 Sol at xhigh, read its designated skill and reference, and returned findings from the synthetic workshop. | Only that role was exercised with a real model in this audit. |
| Business-analysis gates | The installed five-gate ledger reference and Jira guard program matched upstream byte for byte. The earlier real-model workshop produced the Explore summary and intent brief, recorded all five gates as pending and stopped at Gate 0 before extracting tasks. | The earlier test used the installed instructions. It did not establish automatic routing or the later human decisions. |
| Jira and review hooks | Both native MCP dispatch and Codex code-mode dispatch passed loopback tests. Permitted reads and an approved write reached the fixture. A missing Gate 2, wrong project, protected issue and unconfirmed unfamiliar operation blocked the call. Startup context, normal and protected edits, and the missing/present branch-review marker passed. | Jira used a local recording server. One-time macOS allow, cancel and timeout used simulated dialog responses. |
| Connectors and capture | Six servers returned tool inventories. A local page produced a real PNG, accessibility snapshot and computed styles through the documented Playwright fallback. | Live Jira publishing, Figma-backed signoff and cloud mutations were outside this test. |
| Tests and build | Passed 10 port contract tests, two Jira adapter tests, 82 upstream Jira tests, 72 repository Python tests, 46 project-context tests and 47 scaffold checks. The upstream description lint and routing-case coverage check passed. The supplied builder reproduced the packages, role definitions and marketplace in an independent checkout. | The upstream routing coverage check inspects case definitions. The 90 prompts were not executed against Codex. |

[Port contract tests](test-port.py) · [Jira adapter tests](test-jira-adapter.mjs) · [Upstream gate ledger](../plugins/tsh-product-management/skills/orchestrating-business-analysis/references/review-gates-and-ledger.md) · [Upstream Jira policy](../plugins/tsh-product-management/hooks/guard-jira-write.mjs)

## Findings

### 1. A worker can inherit capabilities TSH assigns exclusively to the orchestrator

TSH specifies that a business-analysis worker starts with an empty conversation, receives external extracts in its assignment, returns findings in memory, and has no Jira or design tools. The seven BA roles do request Codex's read-only filesystem sandbox. Their generated profiles turn off apps but do not restrict direct MCP servers to the upstream tool list. The native dispatch schema defaults to inheriting the parent conversation. The generated delegation instructions do not require a fresh context. Engineering also explicitly assumes that workers have no prior conversation. [TSH delegation contract](../plugins/tsh-product-management/skills/orchestrating-business-analysis/references/delegating-to-workers.md) · [Engineering handoff](../plugins/tsh-product-engineering/skills/orchestrating-feature-implementation/SKILL.md) · [Role generator and dispatch instructions](build.py) · [Codex subagents](https://developers.openai.com/codex/subagents/)

The isolated discovery test used a real parent and one real worker, both GPT‑6.2 Sol at xhigh. The worker read the correct preload before synthesizing the workshop. Its turn resolved both mock Figma and mock Atlassian catalogs. Neither server received a tool call. Neither the worker nor the parent echoed the random parent-only reference, so this run demonstrated **no disclosure** and did not establish whether the child received the reference. The configured default and missing restriction remain material independently of that outcome.

Across the 18 plugin workers, 16 preload declarations became instructions to open files, seven explicit tool lists became behavioral instructions plus read-only filesystem settings, and seven explicit tool-denial lists became behavioral instructions. The original model tiers and one explicit effort setting are recorded as comments. The requested Codex model takes precedence. Proving the role's permitted work and information boundaries remains necessary regardless of model choice.

### 2. Attaching a knowledge base does not preserve project scope

A disposable knowledge base contained a real shared skill, an owned team repository, a client-local repository and an unrelated control. The original scaffold and native catalog validation succeeded. The supplied wiring procedure wrote the expected Claude team and local files. Fresh Codex inventories then showed the shared skill in **neither attached repository**. Following the documented default native marketplace installation made it available in **both attached repositories and the unrelated control** in that profile. This happened with synthetic content only. The installed collection itself passed its scope check. [Attachment adapter](adapters/context-initialization.md) · [Original wiring modes](../plugins/tsh-product-management/skills/initializing-project-context/scripts/wire_repos.py)

There is a second discovery difference in linked worktrees. By inspection, the startup hook reads only the current Git root. TSH's locator can also find local wiring in the main checkout and committed wiring in the default remote branch. Invoking the original locator explicitly retains those lookup paths. [Startup hook](adapters/load-project-context.mjs) · [TSH locator](../plugins/tsh-product-management/shared/locate_project_context.py)

### 3. Codex does not receive TSH's full routing instructions when choosing a skill

TSH treats the description and `when_to_use` as joint selection metadata. Exact-text comparison across all 60 automatically selectable skills found **zero of 60** complete original trigger texts in either the Codex skill descriptions or the rendered initial prompt. The generator generally puts the trigger inside the skill body, which becomes available after selection. Descriptions still provide some routing information. The audit established loss of the designed selection signal, not a measured misrouting rate. The six explicit-only entries correctly stayed out of the initial automatic list. [Upstream description checker](../scripts/lint-descriptions.py) · [Port generator](build.py) · [Claude skill selection fields](https://code.claude.com/docs/en/skills#frontmatter-reference)

The frontend, Node.js and serverless TypeScript skills also lost their `paths` conditions. All three appeared in the initial catalog without a matching file being read. The two internal UI contracts lost their user-invocation visibility setting, the navigation skill lost its argument hint, and the BA orchestrator's skill-level permission preapproval has no direct mapping. The scan found no *new* broken literal local Markdown references in the shared documents and skills it checked. [Example TypeScript source](../plugins/tsh-stack-frontend/skills/configuring-typescript-for-frontend/SKILL.md) · [Upstream routing cases](../evals/routing)

### 4. The project setup approval form contradicts its own adapter

TSH requires fixed question groups, headers, option order, and structured input. The first creation group includes four questions and a multi-select for project layers. Later groups use multi-select to decide which repositories are connected and which must stay client-local. The converted skill retains this requirement. Its shared Codex preamble also permits prose questions or splitting a group. The tested asynchronous question tool has no multi-select or separate option-description fields. The plan-mode question tool accepts at most three questions. Exact interaction parity is unavailable through these native controls as tested. This affects an actual ownership decision. It does not show that a workshop Gate 2 was skipped. [Upstream setup contract](../plugins/tsh-product-management/skills/initializing-project-context/references/question-contract.md) · [Installed setup instructions](build/plugins/tsh-product-management/skills/initializing-project-context/SKILL.md) · [Adapter preamble](build.py)

### 5. Repository setup and maintenance omit upstream obligations

The project root has a binding upstream `CLAUDE.md` and nine Claude rule files. It has no project `AGENTS.md` or `AGENTS.override.md`. The active Codex configuration declared no fallback instruction filenames, and the rendered startup prompt lacked the checked repository-specific instruction. The two repository maintenance skills can explicitly read those rules once selected. They do not provide equivalent automatic discovery during other work. [Repository instructions](../CLAUDE.md) · [Repository rules](../.claude/rules) · [Codex instruction discovery](https://developers.openai.com/codex/guides/agents-md/)

There are also avoidable differences in the translated workflows. Upstream core initialization requires the final report to identify what was left alone and to present the setup as a proposal for human review. The Codex overlay does not require either. The context-maintenance overlay softens an explicit 200-line limit to an aim. The generated engineering check-capture skill first designates `AGENTS.md` as the team pointer, then instructs an agent to create `CLAUDE.md` in the same common starting conditions. A successful write can therefore leave future Codex chats without the intended instructions. [Upstream init](../plugins/tsh-core/skills/init/SKILL.md) · [Codex init](overlays/tsh-core/init/SKILL.md) · [Codex context maintenance](overlays/tsh-core/managing-claude-context/SKILL.md) · [Generated check capture](build/plugins/tsh-product-engineering/skills/capturing-project-checks/SKILL.md)

### 6. The hook adapters produce different decisions in some environments

In a synthetic protected file with Windows line endings, the original hook allowed an edit to an ordinary note outside the protected block while preserving its bytes. The Codex patch adapter denied the same logical edit. Its reconstruction normalizes line endings before comparing protected text. Ordinary Unix-line-ending edits and direct protected-block edits passed their respective controls. The adapter also needs destination-aware review for file moves before its protected-file behavior can be certified. [Original context guard](../plugins/tsh-product-management/hooks/guard-project-context-block.mjs) · [Codex context guard](adapters/guard-project-context.mjs)

For an unfamiliar Jira operation, the upstream guard can request a human decision. The Codex adapter offers a one-use confirmation in a local macOS dialog. It keeps the action blocked over SSH, on another OS, or when the dialog times out. This preserves the denial when consent is missing, but changes availability of the approval path. The tested Jira transport was direct MCP, including direct dispatch through code mode. A different connector surface needs its own enforcement evidence. [Jira adapter](adapters/jira-pre-tool-use.mjs) · [Codex hooks](https://developers.openai.com/codex/hooks/)

### 7. A clean clone cannot reproduce this installation from its committed files

The port source, native marketplace and project configuration are untracked in this checkout. A clean local clone at the audited revision contained none of them. After separately supplying the builder, adapters and overlays, repeated builds reproduced the generated package and role contents. That establishes reproducibility of the conversion when its inputs are supplied. A teammate cloning the recorded commit receives only the upstream collection. [Build and install guide](README.md) · [Builder](build.py)

## Remaining acceptance evidence

| Workflow | Last verified point | What would establish parity |
| --- | --- | --- |
| Business analysis | Real-model Explore through the Gate 0 stop. Original ledger and fixture-backed Gate 2 enforcement. | Carry a disposable workshop through scope revision, extraction, quality dispositions, roadmap approval, Jira draft approval, restart/resume, verification and archive. Check the persisted approval and artifact after each decision. |
| Dictionary, backlog and roadmap | The source workflows are present, including dictionary gates D1, D2 and D3. | Exercise acceptance, rejection and revision paths and verify which approved decision permits each durable change. |
| Engineering, testing and platform | Catalog, dispatch schemas and local browser capture passed. | Exercise the plan-to-implementation handoff, independent review, UI evidence and signoff, and fixture-backed platform confirmation through the normal entry points. |
| Routing and behavior | 90 upstream routing case definitions cover all 60 automatically selectable skills. Three upstream plugin behavior cases also exist. Upstream runtime evaluation targets Claude. | Execute the upstream cases against the Codex skill-selection surface with the intended plugin combinations and expected outcomes. Keep results separate from static coverage. |
| Project ownership | Both the team/local attachment failure and profile-wide visibility were reproduced. | Demonstrate a team attachment that survives a fresh checkout, a client attachment that stays local, and an unrelated repository that cannot see the shared skill. Check linked-worktree discovery. |
| Worker boundaries | Named discovery worker and one preload passed. Direct mock MCP catalogs reached the worker's runtime. | Verify a fresh assignment context, only the authorized tools, preload availability, and the correct artifact owner for each distinct role configuration. |

The five workshop decisions remain **0** for scope, **1** for extracted tasks, **1.5** for quality dispositions, **1.75** for the roadmap and **2** for pushing the named Jira project. The upstream guard checks the final row and protected Jira operations. An approved-write fixture cannot attest that a human visited the preceding decisions. The first corrections should restore worker and project scope, skill discovery, and the fixed setup contract. Those results are prerequisites for claiming the port preserves TSH's design. [TSH gate rules](../plugins/tsh-product-management/skills/orchestrating-business-analysis/references/review-gates-and-ledger.md) · [Dictionary gates](../plugins/tsh-product-management/skills/managing-domain-dictionaries/SKILL.md) · [Upstream eval workflow](../.github/workflows/plugin-evals.yml)

## Installed inventory by plugin

| TSH plugin | Skills | Plugin workers | MCP servers |
| --- | ---: | ---: | ---: |
| Core | 6 | 0 | 3 |
| Product Engineering | 10 | 7 | 0 |
| Product Testing | 2 | 1 | 0 |
| Product Management | 16 | 7 | 0 |
| Product Design | 0 | 0 | 0 |
| Platform Engineering | 7 | 2 | 0 |
| Frontend | 3 | 0 | 0 |
| Node.js | 3 | 0 | 0 |
| PostgreSQL | 3 | 0 | 0 |
| MySQL | 3 | 0 | 0 |
| AWS | 2 | 0 | 1 |
| Azure | 2 | 0 | 0 |
| Google Cloud | 2 | 0 | 3 |
| Python | 2 | 0 | 0 |
| PHP | 2 | 1 | 0 |
| Serverless | 3 | 0 | 0 |
| **Total** | **66** | **18** | **7** |

Product Design is an intentionally empty upstream scaffold. The nineteenth native role is the repository's change reviewer. The two repository maintenance skills are separate from the 66 marketplace skills. [Upstream catalog](../.claude-plugin/marketplace.json) · [Product Design scaffold](../plugins/tsh-product-design/README.md)
