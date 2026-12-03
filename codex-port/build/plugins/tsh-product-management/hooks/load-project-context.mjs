import { execFileSync } from "node:child_process";
import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";

const locator = fileURLToPath(new URL("../skills/initializing-project-context/scripts/wire_codex.py", import.meta.url));

function attachment(cwd) {
  return execFileSync("python3", ["-B", locator, "--startup", cwd], {
    encoding: "utf8", stdio: ["ignore", "pipe", "pipe"], timeout: 10000,
  }).trim();
}

try {
  const event = JSON.parse(readFileSync(0, "utf8"));
  const file = attachment(event.cwd || process.cwd());
  if (file) {
    process.stdout.write(JSON.stringify({
      hookSpecificOutput: {
        hookEventName: "SessionStart",
        additionalContext: `This repository has a TSH project knowledge-base attachment. Its configured pointer is ${file}. For work involving decisions, scope, glossary terms, the data model or new dependencies, use $tsh-product-management:navigating-project-context. Keep the locator's approval and permissions rules. If the skill is unavailable, report that and ask for the approved attachment procedure before relying on project knowledge or cloning a repository.`,
      },
    }));
  }
} catch (error) {
  console.error(`TSH project context check: ${error.message}`);
}
