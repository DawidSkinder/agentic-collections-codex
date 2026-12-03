import { readFileSync } from "node:fs";
import { createInterface } from "node:readline";

// The form travels over Codex's own MCP connection. Only an elicitation response
// carrying this request's id supplies answers. Tool callers cannot supply them.
const questionSchema = {
  type: "object", additionalProperties: false, required: ["header", "question", "options", "multiSelect"],
  properties: {
    header: { type: "string", minLength: 1 },
    question: { type: "string", minLength: 1 },
    multiSelect: { type: "boolean" },
    options: { type: "array", maxItems: 4, items: {
      type: "object", additionalProperties: false, required: ["label", "description"],
      properties: { label: { type: "string", minLength: 1 }, description: { type: "string" } },
    } },
  },
};
const tool = {
  name: "ask_user",
  description: "Present one TSH question group to the user. Preserve the upstream headers, questions, option labels, descriptions, order and multi-select flags. A free-text Other choice is provided automatically. Wait for the accepted answers before acting. A cancelled, declined or failed form grants nothing.",
  inputSchema: { type: "object", additionalProperties: false, required: ["questions"],
    properties: { questions: { type: "array", minItems: 1, maxItems: 4, items: questionSchema },
      group: { type: "string", enum: ["M", "N1", "N2", "P", "A1", "A2"],
        description: "Fixed project-setup group, when running initializing-project-context." } } },
  annotations: { readOnlyHint: true },
};
const setup = { M: ["Mode"], N1: ["Project", "Owner", "Layout", "Layers"],
  N2: ["Scaffold", "Repos", "Client", "Remote"], P: ["Push"], A1: ["URL"], A2: Array(4).fill("Client") };
const attachmentFiles = "In a team repository, .claude/settings.json, the CLAUDE.md pointer, .agents/plugins/marketplace.json and .codex/config.toml go in your reviewed pull request. Read access may also use private .claude/settings.local.json. In client-local mode, .claude/settings.local.json, CLAUDE.local.md and .codex/config.toml stay private through local Git exclusions. An unpublished knowledge base uses local mode. Client-only caches stay in private Git metadata.";

function setupMessage({ group, questions }) {
  if (group === "P") {
    return "Review the named branch and empty destination below. Push publishes the existing branch. Choosing to push yourself leaves publication to you.";
  }
  if (group !== "A2" && group !== "N2") return "Review and submit your answers to continue the TSH workflow.";
  const policies = JSON.parse(readFileSync(new URL("../hooks/worker-roles.json", import.meta.url), "utf8"));
  const roles = Object.keys(policies).sort().map(role => ".codex/agents/" + role + ".toml");
  const workers = "When Product Management is enabled, the role listener (team .codex/hooks.json or client-local .codex/config.toml, with .codex/tsh/{role_lifecycle,plugin_roles,project_lock}.py) and these native worker files follow the selected repository ownership (private in client mode):\n" + roles.join("\n");
  if (group === "A2") return attachmentFiles + "\n\n" + workers;
  const scaffold = "The knowledge base’s first local commit includes AGENTS.md, .agents/plugins/marketplace.json, .codex/config.toml and .claude/settings.json. GUIDE.pdf is included when rendered. When enabled without a distribution URL, the first commit also includes the released company package under .agents/packages/tsh-product-management/. Stop leaves the scaffold unwritten.";
  const wiring = questions.some(q => q.header === "Repos" || q.header === "Client") ? "\n\n" + attachmentFiles : "";
  return scaffold + wiring + "\n\n" + workers;
}
const other = "__tsh_free_text__";
const text = value => typeof value === "string" && value.trim().length > 0;
const key = (i, suffix) => "q" + String(i + 1).padStart(2, "0") + "_" + suffix;

function form(args) {
  const { questions, group } = args;
  if (Object.keys(args).some(k => !["questions", "group"].includes(k)) ||
      !Array.isArray(questions) || !questions.length || questions.length > 4) throw Error("Invalid question group.");
  if (group !== undefined && (!tool.inputSchema.properties.group || !Object.hasOwn(setup, group))) throw Error("Unknown setup group.");
  const properties = {}, required = [];
  let previous = -1;
  for (const [i, q] of questions.entries()) {
    if (!text(q.header) || !text(q.question) || typeof q.multiSelect !== "boolean" ||
        !Array.isArray(q.options) || q.options.length > 4 ||
        q.options.some(o => !text(o.label) || typeof o.description !== "string" || [other, "Other"].includes(o.label)) ||
        new Set(q.options.map(o => o.label)).size !== q.options.length) throw Error("Invalid question or options.");
    if (group) {
      // Explicitly supplied answers may omit fields, per TSH's question contract.
      previous = setup[group].indexOf(q.header, previous + 1);
      const isMulti = (group === "N1" && q.header === "Layers") || (group === "N2" && ["Repos", "Client"].includes(q.header));
      if (previous < 0 || q.multiSelect !== isMulti) throw Error("Question order, header or selection mode differs from the setup contract.");
    }
    const choice = key(i, "choice"), free = key(i, "other");
    const field = { title: q.header, description: q.question };
    if (q.options.length) {
      const options = q.options.map(o => ({ const: o.label, title: o.description ? o.label + " — " + o.description : o.label }));
      options.push({ const: other, title: "Other" });
      properties[choice] = q.multiSelect ? { ...field, type: "array", items: { anyOf: options }, minItems: 1 } :
        { ...field, type: "string", oneOf: options };
      properties[free] = { type: "string", title: q.header + " — Other", description: "Enter your answer if you selected Other." };
      required.push(choice);
    } else {
      properties[free] = { ...field, type: "string", minLength: 1 };
      required.push(free);
    }
  }
  return { type: "object", properties, required };
}

function answers(questions, schema, response) {
  const { action, content } = response;
  if (action === "decline" || action === "cancel") return { action };
  if (action !== "accept" || !content || typeof content !== "object" || Array.isArray(content) ||
      Object.keys(content).some(k => !Object.hasOwn(schema.properties, k))) throw Error("Invalid or incomplete form response.");
  return { action, answers: questions.map((q, i) => {
    const raw = content[key(i, "choice")], free = content[key(i, "other")];
    const chosen = q.options.length ? (q.multiSelect ? raw : [raw]) : [other];
    const allowed = new Set([...q.options.map(o => o.label), other]);
    if (!Array.isArray(chosen) || !chosen.length || new Set(chosen).size !== chosen.length ||
        chosen.some(item => !allowed.has(item)) || chosen.includes(other) !== text(free) ||
        (free != null && typeof free !== "string")) throw Error("Missing or inconsistent form answer for " + q.header + ".");
    return { header: q.header, selected: chosen.filter(x => x !== other), ...(text(free) ? { other: free } : {}) };
  }) };
}

if (process.argv.includes("--workflow-only")) {
  delete tool.inputSchema.properties.group;
}
let clientForms = false, sequence = 0;
const pending = new Map();
const send = msg => process.stdout.write(JSON.stringify({ jsonrpc: "2.0", ...msg }) + "\n");
const result = (id, value) => send({ id, result: value });
const output = (id, value, isError = false) => result(id, { content: [{ type: "text", text: JSON.stringify(value) }], isError });
for await (const line of createInterface({ input: process.stdin, crlfDelay: Infinity })) {
  let m;
  try {
    m = JSON.parse(line);
    if (!Object.hasOwn(m, "id")) {
      if (m.method === "notifications/cancelled") {
        for (const [id, request] of pending) if (request.id === m.params?.requestId) {
          pending.delete(id);
          send({ method: "notifications/cancelled", params: { requestId: id } });
        }
      }
      continue;
    }
    if (!m.method) {
      const request = pending.get(m.id);
      if (!request) continue;
      pending.delete(m.id);
      try {
        if (m.error) throw Error("The client could not present this form.");
        output(request.id, answers(request.questions, request.schema, m.result));
      } catch (e) { output(request.id, { action: "unavailable", reason: e.message }, true); }
    } else if (m.method === "initialize") {
      const elicitation = m.params.capabilities?.elicitation;
      clientForms = !!elicitation && (Object.keys(elicitation).length === 0 || Object.hasOwn(elicitation, "form"));
      result(m.id, { protocolVersion: m.params.protocolVersion, capabilities: { tools: {} },
        serverInfo: { name: "tsh-questions", version: "1.0.0" } });
    } else if (m.method === "tools/list") result(m.id, { tools: [tool] });
    else if (m.method === "ping") result(m.id, {});
    else if (m.method === "tools/call" && m.params.name === tool.name) {
      if (!clientForms) throw Error("This client did not advertise form elicitation.");
      const schema = form(m.params.arguments);
      const id = "form-" + ++sequence;
      pending.set(id, { id: m.id, questions: m.params.arguments.questions, schema });
      send({ id, method: "elicitation/create", params: { mode: "form",
        message: setupMessage(m.params.arguments), requestedSchema: schema } });
    } else send({ id: m.id, error: { code: -32601, message: "Method or tool unavailable." } });
  } catch (e) {
    if (m?.method === "tools/call") output(m.id, { action: "unavailable", reason: e.message }, true);
    else send({ id: m?.id ?? null, error: { code: -32600, message: "Invalid request." } });
  }
}
