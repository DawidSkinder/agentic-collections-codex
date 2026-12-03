# TSH Agentic Collections for Codex

This directory builds a Codex marketplace from the upstream TSH plugins in this repository. The 16 packages supply all 66 upstream skills. Codex lists 65. The remaining one, `verifying-ui`, is an internal contract bundled for the UI reviewer. Product Design is an intentionally empty upstream scaffold. The [verification report](VERIFICATION.md) records the tested workflows and remaining differences.

The ready-built packages are tracked in this standalone repository. See the [installation guide](../README.md) for a new checkout or ZIP.

## Using the installed project

Open a fresh Codex chat inside this trusted repository. The [project configuration](../.codex/config.toml) selects the collection for this project. Codex loads [AGENTS.md](../AGENTS.md) at the root. [CLAUDE.md](../CLAUDE.md) preserves the original TSH source conventions. Start an explicit TSH workflow by naming it and supplying the material it should use.

```text
$tsh-product-management:explore-materials specifications/inputs/workshop.md
```

The workshop owner makes each approval through a structured form. Approving a draft, trusting a hook, or signing in to a connector does not approve a push. TSH requires a fresh decision for the named Jira project and push scope. The native form adapter needs a Codex client that supports MCP elicitation and a mode that permits human input.

## Building another checkout

Use Python 3.11 or later, Node.js, Git and a Codex installation with local marketplaces, custom roles and hooks. A clone already contains the packages and project roles. To regenerate them after editing the port, run these commands from the repository root.

```sh
python3 codex-port/build.py --agents-for .
python3 codex-port/test-port.py
```

Open the trusted project in a fresh Codex session and review its hook definitions before using guarded workflows. The project contains 15 static routing supplements, five worker-boundary hooks, three Product Management hooks and a repository review hook. A separate project-owned startup hook synchronizes workers with enabled packages. Rebuilding does not grant trust. The native version includes the upstream version and a reproducible fingerprint of the generated package, so corrections to an adapter reach the installed cache even when TSH retains its original release number. The generated package trees live under `codex-port/build/`.

For another trusted repository, use `python3 codex-port/plugin.py enable <plugin> --project "<repository>"` after making the distribution marketplace available. `disable` updates the same project setting and removes matching port-owned workers. `sync` reconciles workers with the actual native plugin setting after a raw Codex UI or CLI change. Start a fresh session after changing plugin state. The trusted project hook also runs on startup. It stops before the model when it changes the role list. Open a fresh chat after that message. An existing chat retains its dispatch tool definitions. If several marketplaces provide the same plugin, give the full `name@marketplace`. The standalone checkout also includes the repository change reviewer.

The TSH knowledge-base setup handles its own scoped plugin and role installation. Team-mode files enter the code repository through its reviewed pull request. Client-local settings and worker files are Git-excluded. The setup preview identifies the native files before the existing decision. [Attachment adapter](adapters/wire_codex.py)

Project attachment selects a single Product Management source for that repository. A fresh teammate can use its project catalog directly. Re-running wiring also reconciles older projects that declared both company copies. When existing standalone settings contain custom plugin options that would lose their effect, the helper reports the conflict before wiring. Preserve those options for the project-qualified package and repeat the attachment. An unknown inventory leaves existing workers in place.

During wiring, the setup reads worker definitions from the selected company package. A different worker file list requires the matching installer so that the setup preview can name the right files. A later native package update can move ahead of the checked-in worker files. The trusted project hook reconciles workers on startup. If they change, open a fresh chat when prompted. Include changed team-owned files in normal review. P publishes the existing local commit to the named empty remote.

A teammate needs read access to the knowledge base. If it references a separate company distribution, the teammate also needs read access to that Git repository. The port’s distribution URL is distinct from the project knowledge-base URL. For a release received as a ZIP or a checkout without a portable origin, `TSH_CODEX_DISTRIBUTION_URL` supplies the credential-free HTTPS or SSH URL of a Git repository containing the port. The recipient’s own Git credential helper handles authentication. Without a distribution source, N2 includes the release files of the enabled company package in the first knowledge-base commit under `.agents/packages/tsh-product-management/`. A later P publishes that commit unchanged. For a legacy catalog pointing into `.git/`, review and commit self-wiring separately before P.


## Host adapters

- **Skill selection.** The Codex description carries the upstream selection text. Separate package-local startup records give the model the full upstream trigger text for automatically eligible skills when Codex abbreviates the displayed catalog. The three TypeScript path conditions accompany those records. The native picker still has different visibility and path-trigger behavior.
- **Workers.** The 18 plugin roles and repository reviewer have native TOML definitions. Preloaded procedures are embedded in each role’s initial instructions. Named worker dispatch requires `fork_turns="none"`. Trusted tool hooks apply the role’s upstream permissions on supported tool paths. The project operator chooses the model and reasoning effort.
- **Questions.** Each of the five packages that asks TSH structured questions includes a local stdio MCP form adapter with its own server name. It preserves question groups, labels, descriptions, multiple selections, free text, cancellation, and the answer boundary between the model and the human. The seven upstream external MCP declarations are also packaged.
- **Jira and protected files.** The original Jira policy makes the project, status and ledger decisions. The adapter handles one-time consent through a supported graphical dialog or a controlling terminal. With no human interface an unfamiliar call stays blocked. Use the trusted direct MCP transport, including verified code-mode dispatch. The protected-context adapter handles Codex patches and checks existing protected destinations. After Jira read-back, the orchestrator prepares the baseline and uses the [local closeout helper](adapters/close_workshop.py) to publish it with the workshop archive. If local publication is interrupted, the same command resumes the pending filesystem work.
- **Repository context.** The core setup uses the original procedures, reference-loading sequence, ownership, 200-line limit, decision-index rules and final human-review handoff. Codex reads its active root and nested instruction files according to the working directory. File-pattern rules retain explicit conditional pointers.
- **Maintenance.** The repository’s two maintenance skills load its original contribution and release instructions. The branch-review interlock covers both the upstream and native layouts. The upstream source and fixtures remain canonical.

## Verification

The [results](VERIFICATION.md) identify the exact Codex version and distinguish live-model results, local transport checks and account-dependent workflows. The following fixture tests run without a paid model session.

```sh
python3 codex-port/test-port.py
python3 codex-port/test-close-workshop.py
python3 codex-port/test-worker-policy.py
python3 codex-port/test-context-wiring.py
python3 -B codex-port/test-context-guidance.py --native
python3 codex-port/test-plugin-roles.py --native
python3 codex-port/test-approval-forms.py --native
python3 codex-port/test-jira-terminal.py
node --test codex-port/test-jira-adapter.mjs
python3 codex-port/tests/transport.py
python3 codex-port/tests/worker.py
```

The native role, transport and worker checks read tool definitions bundled in the installed Codex CLI. Their scripted providers run on localhost. A fresh teammate or CI runner can run them before signing in. The separate [workshop driver](tests/workshop.py) and [routing evaluations](tests/routing.py) use real model sessions and require the project owner's authorization. The workshop operator supplies each synthetic decision. Routing uses TSH's prompts, plugin combinations and graders and adapts its selection-tool interface to Codex. Both operate in disposable profiles. The [behavior and dictionary driver](tests/behaviour.py) uses the same approval requirement for real-model runs. The [verification report](VERIFICATION.md#routing-and-additional-workflows) links the results of all four checks.

## Pull-request checks

The Quality workflow runs TSH’s source, plugin, Jira, project-context and website checks. The Codex distribution workflow rebuilds the native packages and runs local adapter tests. For a relevant same-repository pull request, a passing Quality run can trigger a paid evaluation on its exact head commit. The repository owner supplies `OPENAI_API_KEY` for Codex or `ANTHROPIC_API_KEY` for Claude and needs access to the configured model. Both evaluators use the trusted default-branch runner and candidate routing declarations. A fork, a dependency-bot branch or a missing key skips the corresponding paid run. The workflows must already be on the hosted default branch.

To reproduce the Codex routing job with an authorized local login and the release-tested CLI, use new directories outside this checkout.

```sh
ruby codex-port/tests/ci-routing.rb . /path/to/new-routing-inputs
python3 -B /path/to/new-routing-inputs/codex-port/tests/routing.py --results /path/to/new-routing-results
```

The collection and its port carry the upstream [MIT license](../LICENSE).
