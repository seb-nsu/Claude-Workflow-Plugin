// Runs a Claude Code hook of this plugin under Codex or Cursor.
//
//   node adapter.mjs codex  <hook>.mjs     (hooks/codex-hooks.json)
//   node adapter.mjs cursor <hook>.mjs     (hooks/cursor-hooks.json)
//
// The hooks themselves stay as they are and keep reading the input of Claude Code. This file
// translates in both directions:
//
//   in   the program's input into one or more inputs in the shape of Claude Code
//        (event, tool name, file path, command, role as agent_type),
//   out  the hook's answer into the program's answer (deny, follow-up message, rewritten command).
//
// Codex: same events and answers as Claude Code. Different: file changes come as one patch
// (apply_patch) that can touch several files; each file is checked on its own, and one
// denial stops the patch.
// Cursor: own event names (preToolUse, beforeShellExecution, subagentStart, subagentStop) and
// its own answer {"permission": "deny", "user_message", "agent_message"}.
//
// The role: Claude Code names it in every call of a role as agent_type. Where the program only
// names it at the start of a role (SubagentStart, subagentStart), this file remembers it under
// the role's id and adds it to later calls that carry the same id. Whether Codex and Cursor
// pass such an id in the calls of a role is not checked yet (evals/trial-run.md); without it the
// call counts as one of the main session, as in Claude Code without a role.
//
// Fail open on an error of its own (the call goes through, the reason goes to stderr). The
// hook it runs keeps its own rules: an unreadable input is handed over unchanged, so that the
// guard rules deny it (fail closed). A patch whose files cannot be read is denied for a role.
//
// This file is the same in the daily plugin and the workflow plugin (test:
// tools/test_shared_parts.py). Node standard library only.

import { spawnSync } from "node:child_process";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { fileURLToPath } from "node:url";

const HERE = path.dirname(fileURLToPath(import.meta.url));
const PLUGIN = path.dirname(HERE);
const STORE = path.join(os.tmpdir(), "workflow-roles");
const TWO_DAYS = 2 * 24 * 3600 * 1000;

const CURSOR_EVENTS = {
  preToolUse: "PreToolUse",
  beforeShellExecution: "PreToolUse",
  subagentStart: "SubagentStart",
  subagentStop: "SubagentStop",
  sessionStart: "SessionStart",
};
const WRITE_TOOLS = /^(write|edit|delete|multiedit|notebookedit|apply_patch|str_replace|create_file)$/i;

function readStdin() {
  try {
    return fs.readFileSync(0, "utf8");
  } catch {
    return "";
  }
}

function warn(text) {
  process.stderr.write(`workflow adapter: ${text}\n`);
}

/** Files that an apply_patch text touches. null if the text is not a readable patch. */
export function patchFiles(text) {
  if (typeof text !== "string" || !text.includes("*** Begin Patch")) return null;
  const files = [];
  for (const line of text.split(/\r?\n/)) {
    const m = /^\*\*\* (?:Add File|Update File|Delete File|Move to): (.+?)\s*$/.exec(line);
    if (m) files.push(m[1]);
  }
  return files.length ? files : null;
}

// --- Memory of the roles: id -> role name ---------------------------------------------------

const safe = (value) => String(value).replace(/[^\w.-]/g, "_").slice(0, 120);

function remember(key, role) {
  if (!key || !role) return;
  try {
    fs.mkdirSync(STORE, { recursive: true });
    fs.writeFileSync(path.join(STORE, safe(key)), String(role));
    if (Math.random() < 0.05) {
      const limit = Date.now() - TWO_DAYS;
      for (const name of fs.readdirSync(STORE)) {
        const file = path.join(STORE, name);
        try {
          if (fs.statSync(file).mtimeMs < limit) fs.rmSync(file, { force: true });
        } catch { /* removed at the same time */ }
      }
    }
  } catch (error) {
    warn(`role not remembered (${error.message})`);
  }
}

function recall(...keys) {
  for (const key of keys) {
    if (!key) continue;
    try {
      return fs.readFileSync(path.join(STORE, safe(key)), "utf8").trim() || null;
    } catch { /* not known */ }
  }
  return null;
}

/**
 * Roles of the sub-plugins are called "workflow-game:<name>" in Claude Code. Codex and Cursor
 * name them without the prefix; the hooks find them only with it.
 */
export function withPrefix(role) {
  if (!role || String(role).includes(":")) return role;
  const name = String(role).split("/").pop().replace(/\.md$/, "");
  if (!/^[A-Za-z0-9_-]+$/.test(name)) return role;
  if (fs.existsSync(path.join(PLUGIN, "agents", `${name}.md`))) return name;
  let modules = [];
  try {
    modules = fs.readdirSync(path.join(PLUGIN, "plugins")).filter((d) => /^workflow-[a-z0-9-]+$/.test(d));
  } catch { /* daily plugin: no sub-plugins */ }
  for (const module of modules.sort()) {
    if (fs.existsSync(path.join(PLUGIN, "plugins", module, "agents", `${name}.md`))) return `${module}:${name}`;
  }
  return name;
}

// --- In: program -> Claude Code ---------------------------------------------------------------

function fromCodex(input) {
  const out = { ...input };
  if (input.hook_event_name === "SubagentStart") remember(input.agent_id, input.agent_type);
  if (!out.agent_type) out.agent_type = recall(input.agent_id, input.thread_id, input.session_id) || undefined;
  if (out.agent_type) out.agent_type = withPrefix(out.agent_type);
  if (input.hook_event_name !== "PreToolUse" || !/^apply_patch$/i.test(String(input.tool_name || ""))) return [out];

  const tool = input.tool_input;
  const text = typeof tool === "string" ? tool : tool?.command ?? tool?.patch ?? tool?.input;
  const files = patchFiles(text);
  if (!files) return [{ ...out, tool_name: "Write", tool_input: {}, unreadablePatch: true }];
  return files.map((file) => ({ ...out, tool_name: "Write", tool_input: { file_path: file } }));
}

function fromCursor(input) {
  const event = CURSOR_EVENTS[input.hook_event_name] || input.hook_event_name;
  const cwd = input.cwd || input.tool_input?.working_directory || (input.workspace_roots || [])[0] || process.cwd();
  const id = input.subagent_id || input.tool_call_id || "";
  const out = {
    ...input,
    hook_event_name: event,
    cwd,
    session_id: "cursor",
    tool_use_id: input.tool_use_id || input.generation_id,
  };
  if (event === "SubagentStart" || event === "SubagentStop") {
    const role = input.subagent_type || input.agent_type;
    let agent = id;
    if (event === "SubagentStart") {
      remember(id, role);
      remember(`${input.parent_conversation_id || input.conversation_id}-${role}`, id);
    } else if (!agent) {
      agent = recall(`${input.parent_conversation_id || input.conversation_id}-${role}`) || role;
    }
    out.agent_type = withPrefix(role);
    out.agent_id = agent || role;
    out.stop_hook_active = Number(input.loop_count || 0) > 0;
    return [out];
  }
  const role = input.agent_type || input.subagent_type || recall(input.subagent_id, input.conversation_id);
  if (role) out.agent_type = withPrefix(role);

  if (input.hook_event_name === "beforeShellExecution") {
    return [{ ...out, tool_name: "Bash", tool_input: { command: input.command } }];
  }
  const tool = String(input.tool_name || "");
  if (/^(shell|bash|terminal)$/i.test(tool)) {
    return [{ ...out, tool_name: "Bash", tool_input: { ...input.tool_input, command: input.tool_input?.command } }];
  }
  if (WRITE_TOOLS.test(tool)) {
    const t = input.tool_input || {};
    const file = t.file_path || t.path || t.target_file || t.filePath;
    return [{ ...out, tool_name: "Write", tool_input: file ? { file_path: file } : {} }];
  }
  return [out];
}

// --- Run the hook ------------------------------------------------------------------------------

function run(script, input) {
  const env = { ...process.env, CLAUDE_PLUGIN_ROOT: process.env.CLAUDE_PLUGIN_ROOT || PLUGIN };
  if (!env.CLAUDE_PROJECT_DIR && input && typeof input === "object" && input.cwd) env.CLAUDE_PROJECT_DIR = input.cwd;
  const result = spawnSync(process.execPath, [path.join(HERE, script)], {
    input: typeof input === "string" ? input : JSON.stringify(input),
    encoding: "utf8",
    env,
    timeout: 1190 * 1000,
    maxBuffer: 16 * 1024 * 1024,
  });
  if (result.stderr) process.stderr.write(result.stderr);
  if (result.error) throw result.error;
  const text = (result.stdout || "").trim();
  if (result.status === 2) return { deny: (result.stderr || "").trim() || "Denied by the workflow hook." };
  if (!text) return {};
  try {
    const answer = JSON.parse(text);
    const specific = answer.hookSpecificOutput || {};
    if (specific.permissionDecision === "deny") return { deny: specific.permissionDecisionReason || "Denied." };
    if (answer.decision === "block") return { block: answer.reason || "" };
    return { answer };
  } catch {
    warn(`answer of ${script} is not JSON; ignored`);
    return {};
  }
}

// --- Out: Claude Code -> program -------------------------------------------------------------

function toCodex(results) {
  const denial = results.find((r) => r.deny);
  if (denial) {
    return {
      hookSpecificOutput: {
        hookEventName: "PreToolUse", permissionDecision: "deny", permissionDecisionReason: denial.deny,
      },
    };
  }
  const blocked = results.find((r) => r.block !== undefined);
  if (blocked) return { decision: "block", reason: blocked.block };
  const answer = results.find((r) => r.answer)?.answer;
  if (!answer) return null;
  // Never pass on an approval or a rewritten command: Codex takes a rewritten command only
  // together with "allow", and that would go past the approvals the human set in Codex.
  const { updatedInput, permissionDecision, permissionDecisionReason, ...specific } = answer.hookSpecificOutput || {};
  const left = { ...answer };
  delete left.hookSpecificOutput;
  if (Object.keys(specific).some((key) => key !== "hookEventName")) left.hookSpecificOutput = specific;
  return Object.keys(left).length ? left : null;
}

function toCursor(results, event) {
  const denial = results.find((r) => r.deny);
  if (denial) {
    return { continue: true, permission: "deny", user_message: denial.deny, agent_message: denial.deny };
  }
  const blocked = results.find((r) => r.block !== undefined);
  if (blocked && event === "subagentStop") return { followup_message: blocked.block };
  const message = results.map((r) => r.answer?.systemMessage).filter(Boolean).join("\n");
  if (message) return { user_message: message };
  return {};
}

function main() {
  const [program, script] = process.argv.slice(2);
  if (!["codex", "cursor"].includes(program) || !/^[a-z-]+\.mjs$/.test(script || "")) {
    warn("usage: node adapter.mjs codex|cursor <hook>.mjs");
    process.exit(0);
  }
  const text = readStdin();
  let input = null;
  try {
    input = JSON.parse(text);
  } catch { /* handed over unchanged below */ }
  if (!input || typeof input !== "object") {
    const result = run(script, text);
    const answer = program === "codex" ? toCodex([result]) : toCursor([result], "");
    process.stdout.write(JSON.stringify(answer || {}));
    process.exit(0);
  }

  const inputs = program === "codex" ? fromCodex(input) : fromCursor(input);
  const results = [];
  for (const one of inputs) {
    if (one.unreadablePatch) {
      delete one.unreadablePatch;
      if (one.agent_type) {
        results.push({ deny: "The patch is not readable, so the files it changes are unknown. For a role the call is denied; write the files one by one." });
        break;
      }
      continue;
    }
    const result = run(script, one);
    results.push(result);
    if (result.deny) break;
  }
  if (program === "codex") {
    const answer = toCodex(results);
    if (answer) process.stdout.write(JSON.stringify(answer));
  } else {
    process.stdout.write(JSON.stringify(toCursor(results, input.hook_event_name)));
  }
  process.exit(0);
}

function startedDirectly() {
  try {
    return fs.realpathSync(process.argv[1]) === fs.realpathSync(fileURLToPath(import.meta.url));
  } catch {
    return false;
  }
}

const started = startedDirectly();
if (started) {
  try {
    main();
  } catch (error) {
    warn(`skipped (${error.message})`);
    if (process.argv[2] === "cursor") process.stdout.write("{}");
    process.exit(0);
  }
}
