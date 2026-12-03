import { spawnSync } from "node:child_process";
import { randomBytes } from "node:crypto";
import { closeSync, openSync, readFileSync, writeSync } from "node:fs";
import { isatty } from "node:tty";
import { fileURLToPath } from "node:url";

// A PreToolUse "ask" fails open in Codex. Ask the person before releasing this
// particular call, then leave Codex's ordinary MCP permissions in effect.
const dialog = `on run argv
  set answer to display dialog (item 1 of argv) with title "TSH Jira approval" buttons {"Keep blocked", "Allow once"} default button "Keep blocked" cancel button "Keep blocked" giving up after 120
  if gave up of answer then return "blocked"
  return button returned of answer
end run`;

const uiOptions = { encoding: "utf8", timeout: 125_000 };

function confirmInTerminal(message) {
  // The hook's stdin belongs to Codex. Only a separate controlling terminal
  // can answer, and a fresh challenge prevents pending keystrokes from granting a call.
  let input, output;
  try {
    input = openSync(process.platform === "win32" ? "CONIN$" : "/dev/tty", "r");
    output = openSync(process.platform === "win32" ? "CONOUT$" : "/dev/tty", "w");
    if (!isatty(input) || !isatty(output)) return false;
    const challenge = "Allow " + randomBytes(3).toString("hex");
    const display = message.replace(/[\u0000-\u0009\u000b-\u001f\u007f-\u009f]/g, " ");
    writeSync(output, "\nTSH Jira approval\n" + display + "\nType " + challenge + " to allow this one call. Enter keeps it blocked.\n");
    const readAnswer = 'const fs = require("node:fs"); const buf = Buffer.alloc(256); ' +
      'const size = fs.readSync(0, buf, 0, buf.length); ' +
      'process.exitCode = buf.subarray(0, size).toString().trim() === process.argv[1] ? 0 : 1;';
    return spawnSync(process.execPath, ["-e", readAnswer, challenge], { stdio: [input, output, output], timeout: 120_000 }).status === 0;
  } catch { return false; }
  finally {
    if (input !== undefined) closeSync(input);
    if (output !== undefined) closeSync(output);
  }
}

function confirmCall(event, reason) {
  const message = [reason, event.tool_name, event.cwd, JSON.stringify(event.tool_input, null, 2)].join("\n\n");
  if (process.env.SSH_CONNECTION) return confirmInTerminal(message);
  if (process.platform === "win32") {
    const script = 'Add-Type -AssemblyName System.Windows.Forms; $m=[Console]::In.ReadToEnd(); ' +
      '$r=[System.Windows.Forms.MessageBox]::Show($m, "Allow this one TSH Jira call?", "YesNo", "Question", "Button2"); ' +
      'if ($r -eq "Yes") { exit 0 } else { exit 1 }';
    const response = spawnSync("powershell.exe", ["-NoProfile", "-NonInteractive", "-EncodedCommand",
      Buffer.from(script, "utf16le").toString("base64")], { ...uiOptions, input: message });
    return response.status === 0;
  }
  if (process.platform === "darwin") {
    const reply = spawnSync("/usr/bin/osascript", ["-e", dialog, "--", message], uiOptions);
    return reply.status === 0 && reply.stdout.trim() === "Allow once";
  }
  if (process.env.DISPLAY || process.env.WAYLAND_DISPLAY) {
    const gui = spawnSync("zenity", ["--question", "--no-markup", "--title=TSH Jira approval",
      "--ok-label=Allow once", "--cancel-label=Keep blocked", "--default-cancel", "--timeout=120", "--text=" + message], uiOptions);
    if (gui.error?.code !== "ENOENT") return gui.status === 0;
  }
  return confirmInTerminal(message);
}

function deny(reason) {
  return JSON.stringify({ hookSpecificOutput: {
    hookEventName: "PreToolUse", permissionDecision: "deny", permissionDecisionReason: reason,
  } });
}

function translate(event, policy) {
  if (policy.error || policy.status !== 0) return deny("The TSH Jira guard could not run. Restore it before retrying.");
  if (!policy.stdout.trim()) return "";
  const result = JSON.parse(policy.stdout).hookSpecificOutput;
  if (result?.permissionDecision === "deny") return policy.stdout;
  if (result?.permissionDecision !== "ask") return deny("The TSH Jira guard returned an unreadable decision.");
  const reason = result.permissionDecisionReason;
  if (confirmCall(event, reason)) return "";
  return deny(reason + " This call did not receive one-time human confirmation. Keep it blocked.");
}

function check(input) {
  const event = JSON.parse(input);
  if (event.agent_type?.startsWith("tsh-product-management--")) {
    const roles = JSON.parse(readFileSync(new URL("./worker-roles.json", import.meta.url), "utf8"));
    const allowed = roles[event.agent_type]?.allow;
    if (allowed?.length && !allowed.includes(event.tool_name)) {
      return deny(`${event.agent_type} receives Jira context from the orchestrator and cannot make this call.`);
    }
  }
  const guard = fileURLToPath(new URL("./guard-jira-write.mjs", import.meta.url));
  const policy = spawnSync(process.execPath, [guard], { input, encoding: "utf8" });
  return translate(event, policy);
}

try {
  process.stdout.write(check(readFileSync(0, "utf8")));
} catch {
  process.stdout.write(deny("The TSH Jira decision could not be verified. Keep this call blocked."));
}
