---
name: releasing-a-plugin-change
description: Prepare the version, changelog, documentation and validation for a release of a TSH source plugin. Use for an authorized release or when explaining how teammates receive an update.
---

# Releasing a plugin change

Read and apply the [upstream change-release workflow](../../../.claude/skills/releasing-a-plugin-change/SKILL.md). Preserve its affected-plugin versioning, changelog, source validation, documentation and release rules. The Claude commands in that workflow describe the upstream release.

For Codex distribution, regenerate the native projection after source changes and run [the port checks](../../../codex-port/README.md). Codex users refresh their native catalog or reinstall the changed package as documented there. A port-only change belongs in the port source and does not change an upstream plugin's version. If you need a release operation, check the user's authorization for that operation.
