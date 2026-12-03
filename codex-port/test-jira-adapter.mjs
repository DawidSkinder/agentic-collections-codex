import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import { mkdtempSync, mkdirSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { fileURLToPath } from "node:url";
import { after, test } from "node:test";

const adapter = fileURLToPath(new URL("./build/plugins/tsh-product-management/hooks/jira-pre-tool-use.mjs", import.meta.url));
const root = mkdtempSync(join(tmpdir(), "tsh-jira-dialog-"));
after(() => rmSync(root, { recursive: true, force: true }));
mkdirSync(join(root, "specifications/workshop"), { recursive: true });
writeFileSync(join(root, "specifications/workshop/jira-tasks.md"), "# Draft\n");

// Replace only the OS dialog in the test child. Exercise the installed entry
// point and original policy process, including the actual request and UI text.
function run(tool, reply, platform = "darwin", role) {
  const shims = `
    import child from "node:child_process";
    import { syncBuiltinESMExports } from "node:module";
    import assert from "node:assert/strict";
    const original = child.spawnSync;
    Object.defineProperty(process, "platform", { value: ${JSON.stringify(platform)} });
    child.spawnSync = (command, args, options) => {
      if (command === process.execPath) return original(command, args, options);
      let shown;
      switch (command) {
        case "/usr/bin/osascript":
          assert.equal(args.at(-2), "--");
          shown = args.at(-1);
          break;
        case "zenity":
          assert.ok(args.includes("--default-cancel") && args.includes("--no-markup"));
          shown = args.at(-1);
          break;
        case "powershell.exe":
          assert.equal(args.at(-2), "-EncodedCommand");
          assert.match(Buffer.from(args.at(-1), "base64").toString("utf16le"), /Button2/);
          shown = options.input;
          break;
        default: throw Error("Unexpected UI " + command);
      }
      assert.match(shown, /mcp__atlassian__unknown/);
      assert.match(shown, /ACME-5/);
      process.stderr.write("dialog reached");
      return ${JSON.stringify(reply)};
    };
    syncBuiltinESMExports();
  `;
  const result = spawnSync(process.execPath, ["--import", "data:text/javascript," + encodeURIComponent(shims), adapter], {
    input: JSON.stringify({ cwd: root, agent_type: role, tool_name: "mcp__atlassian__" + tool, tool_input: { issueIdOrKey: "ACME-5" } }),
    env: { ...process.env, SSH_CONNECTION: "", DISPLAY: ":fixture" }, encoding: "utf8",
  });
  assert.equal(result.status, 0, result.stderr);
  return [result.stdout ? JSON.parse(result.stdout).hookSpecificOutput.permissionDecision : "continue", result.stderr];
}

test("an unknown call continues only on one-time human consent", () => {
  assert.deepEqual(run("unknown", { status: 0, stdout: "Allow once\n" }), ["continue", "dialog reached"]);
  for (const reply of [{ status: 0, stdout: "blocked\n" }, { status: 1, stdout: "" }, { status: null, stdout: "" }]) {
    assert.deepEqual(run("unknown", reply), ["deny", "dialog reached"]);
  }
});
test("policy denials and reads never open a confirmation dialog", () => {
  assert.deepEqual(run("editJiraIssue", {}), ["deny", ""]);
  assert.deepEqual(run("getJiraIssue", {}), ["continue", ""]);
});

test("the BA worker cannot open a Jira dialog or read the board, while its parent can", () => {
  const role = "tsh-product-management--discovery-analyst";
  const affirmative = { status: 0, stdout: "Allow once\n" };
  assert.deepEqual(run("unknown", affirmative, "darwin", role), ["deny", ""]);
  assert.deepEqual(run("getJiraIssue", affirmative, "darwin", role), ["deny", ""]);
  assert.deepEqual(run("unknown", affirmative), ["continue", "dialog reached"]);
  assert.deepEqual(run("getJiraIssue", affirmative), ["continue", ""]);
});

test("Linux and Windows native dialogs require an explicit one-time affirmative response", () => {
  for (const host of ["linux", "win32"]) {
    assert.deepEqual(run("unknown", { status: 0, stdout: "" }, host), ["continue", "dialog reached"]);
    assert.deepEqual(run("unknown", { status: 1, stdout: "" }, host), ["deny", "dialog reached"]);
    assert.deepEqual(run("unknown", { status: null, stdout: "" }, host), ["deny", "dialog reached"]);
    assert.deepEqual(run("editJiraIssue", {}, host), ["deny", ""]);
  }
});
