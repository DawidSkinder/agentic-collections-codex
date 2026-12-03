import { readFileSync } from "node:fs";
import { basename, resolve } from "node:path";

const blockPattern = /<!-- tsh:project-context START[\s\S]*?<!-- tsh:project-context END -->/g;
const contextNames = new Set(["AGENTS.md", "AGENTS.override.md", "CLAUDE.md", "CLAUDE.local.md"]);
const operationHeader = /^\*\*\* (Add|Delete|Update) File: (.+)$/;

function operations(command) {
  const entries = [];
  for (const line of command.split("\n")) {
    const header = operationHeader.exec(line);
    if (header) entries.push({ kind: header[1], file: header[2], lines: [] });
    else if (line === "*** End Patch") break;
    else if (entries.length) entries.at(-1).lines.push(line);
  }
  return entries;
}

function update(original, patchLines) {
  const crlf = original.includes("\r\n");
  if (crlf && /(?<!\r)\n/.test(original)) return null;
  const separator = crlf ? "\r\n" : "\n";
  const lines = original.split(/\r?\n/);
  if (lines.at(-1) === "") lines.pop();
  let position = 0;
  for (let cursor = 0; cursor < patchLines.length;) {
    const header = patchLines[cursor];
    if (header === "@@" || header.startsWith("@@ ")) {
      const context = header.slice(3);
      if (context) {
        const anchor = lines.indexOf(context, position);
        if (anchor < 0) return null;
        position = anchor + 1;
      }
      cursor++;
    }

    const before = [];
    const after = [];
    while (cursor < patchLines.length && !patchLines[cursor].startsWith("@")) {
      const line = patchLines[cursor];
      if (line === "*** End of File") break;
      if (![" ", "-", "+"].includes(line[0])) return null;
      if (line[0] !== "+") before.push(line.slice(1));
      if (line[0] !== "-") after.push(line.slice(1));
      cursor++;
    }
    const atEnd = patchLines[cursor] === "*** End of File";
    if (atEnd) cursor++;
    if (!before.length && !after.length) return null;

    const start = atEnd || !before.length ? lines.length - before.length : position;
    const stop = atEnd || !before.length ? start : lines.length - before.length;
    const matches = [];
    for (let index = start; index <= stop; index++) {
      if (index >= position && before.every((line, offset) => lines[index + offset] === line)) {
        matches.push(index);
      }
    }
    if (matches.length !== 1) return null;
    const [index] = matches;
    lines.splice(index, before.length, ...after);
    position = index + after.length;
  }
  return lines.join(separator) + separator;
}

function existing(file, cwd) {
  try {
    return readFileSync(resolve(cwd, file), "utf8");
  } catch (error) {
    if (error.code === "ENOENT") return "";
    throw error;
  }
}

function preservesContext(event) {
  const patch = event.tool_input?.command ?? event.tool_input?.patch;
  if (event.tool_name !== "apply_patch" || typeof patch !== "string") return true;
  const processed = new Set();
  const cwd = event.cwd || process.cwd();
  for (const { kind, file, lines } of operations(patch)) {
    const move = lines.find(line => line.startsWith("*** Move to: "));
    if (move) {
      const destination = move.slice("*** Move to: ".length);
      if (contextNames.has(basename(destination)) && existing(destination, cwd).match(blockPattern)) return false;
    }
    if (!contextNames.has(basename(file))) continue;
    const path = resolve(cwd, file);
    const original = existing(file, cwd);
    const protectedBlocks = original.match(blockPattern);
    if (!protectedBlocks) continue;
    if (processed.has(path) || kind === "Delete" || lines.some(line => line.startsWith("*** Move to:"))) {
      return false;
    }
    processed.add(path);
    const next = kind === "Add" ? lines.map(line => line.slice(1)).join("\n") : update(original, lines);
    const remaining = next?.match(blockPattern);
    if (!remaining || !protectedBlocks.every((block, index) => block === remaining[index])) return false;
  }
  return true;
}

try {
  if (preservesContext(JSON.parse(readFileSync(0, "utf8")))) process.exit(0);
} catch (error) {
  console.error(`Could not verify the TSH project-context block: ${error.message}`);
  process.exit(2);
}
process.stdout.write(JSON.stringify({
  hookSpecificOutput: {
    hookEventName: "PreToolUse",
    permissionDecision: "deny",
    permissionDecisionReason: "Cannot prove this patch preserves the TSH project-context block. Leave that block intact and apply an unambiguous patch to the rest of the file. Use the context-initialization workflow to change the attachment.",
  },
}));
