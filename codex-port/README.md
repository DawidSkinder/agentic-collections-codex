# TSH Agentic Collections for Codex

This directory builds a Codex marketplace from the upstream TSH plugins in this repository. The 16 packages supply all 66 upstream skills. Codex lists 65. The remaining one, `verifying-ui`, is an internal contract bundled for the UI reviewer. Product Design is an intentionally empty upstream scaffold. The [verification report](VERIFICATION.md) records the tested workflows and remaining differences.

The ready-built packages are tracked in this standalone repository. See the [installation guide](../README.md) for a new checkout or ZIP.

## Using the installed project

Open a fresh Codex chat inside this trusted repository. The [project configuration](../.codex/config.toml) selects the collection for this project. The upstream project instructions load from `CLAUDE.md`. Start an explicit TSH workflow by naming it and supplying the material it should use.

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

Open the trusted project in a fresh Codex session and review its hook definitions before using guarded workflows. The project contains 15 static routing supplements, five worker-boundary hooks, three Product Management hooks and one repository review hook. Rebuilding does not grant trust. The native version includes the upstream version and a reproducible fingerprint of the generated package, so corrections to an adapter reach the installed cache even when TSH retains its original release number. The generated package trees live under `codex-port/build/`.

To export native roles into a different, approved Git project, pass its root to `--agents-for`. The optional, repeatable `--plugin` selects which collection roles to export. The source checkout alone receives its repository change reviewer. Knowledge-base attachment uses the ownership, publication and local/team choices in the TSH setup workflow. Its [native wiring adapter](adapters/wire_codex.py) handles project-scoped plugin discovery.

## Host adapters

- **Skill selection.** The Codex description carries the upstream selection text. Separate package-local startup records give the model the full upstream trigger text for automatically eligible skills when Codex abbreviates the displayed catalog. The three TypeScript path conditions accompany those records. The native picker still has different visibility and path-trigger behavior.
- **Workers.** The 18 plugin roles and repository reviewer have native TOML definitions. Preloaded procedures are embedded in each role’s initial instructions. Named worker dispatch requires `fork_turns="none"`. Trusted tool hooks apply the role’s upstream permissions on supported tool paths. The project operator chooses the model and reasoning effort.
- **Questions.** Product Management includes a local stdio MCP form adapter. It preserves question groups, labels, descriptions, multiple selections, free text, cancellation, and the answer boundary between the model and the human. The seven upstream external MCP declarations are also packaged.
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
python3 codex-port/test-approval-forms.py --native
python3 codex-port/test-jira-terminal.py
node --test codex-port/test-jira-adapter.mjs
python3 codex-port/tests/transport.py
python3 codex-port/tests/worker.py
```

The two scripted native transport tests use the installed Codex model catalog to configure a loopback provider. The separate [workshop driver](tests/workshop.py) and [routing evaluations](tests/routing.py) use real model sessions and require the project owner's authorization. The workshop operator supplies each synthetic decision. Routing uses TSH's prompts, plugin combinations and graders and adapts its selection-tool interface to Codex. Both operate in disposable profiles. The [behavior and dictionary driver](tests/behaviour.py) uses the same approval requirement for real-model runs. The [verification report](VERIFICATION.md#routing-and-additional-workflows) links the results of all four checks.

The collection and its port carry the upstream [MIT license](../LICENSE).
