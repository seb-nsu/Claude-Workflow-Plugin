// Hook for SubagentStart and SubagentStop: check afterwards via git status.
//
// write-access.mjs checks Write and Edit before they run. Through the shell (`echo > file`,
// `sed -i`) a role can still write (trial run 2.12.2026). The post-check closes this
// gap:
//
//   SubagentStart  For roles with "write_access", record the state: every changed or new
//                  file according to `git status`, with the hash of its content.
//   SubagentStop   Read the state again. Every file that is newly changed, deleted or different
//                  since the start is checked against the role's area (checkArea,
//                  locked paths, guard targets). If one is outside, the role does not end
//                  yet: it gets the list and undoes its own changes.
//
// While a role runs, the main session or other roles can change files too. So the role
// only undoes what it changed itself and names the rest in its report. The hook does not stop
// the same role a second time; it then reports the files to the main session.
//
// Fail open: without git, without a state from the start or on an error of its own, the hook
// checks nothing. The gate before writing remains write-access.mjs; this is the check afterwards.

import crypto from "node:crypto";
import { execFileSync } from "node:child_process";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { checkArea, findRole, findRoot, matches, readConfig, readInput } from "./common.mjs";
import { checkTarget } from "./guard.mjs";

const LARGE = 20 * 1024 * 1024;
const STORE = path.join(os.tmpdir(), "workflow-post-check");
const AT_MOST = 30;

function finish() {
  process.exit(0);
}

/** {relative path: hash of the content or "-" for deleted} of all files git status names. */
export function readState(root) {
  const raw = execFileSync("git", ["status", "--porcelain=v1", "-z", "--untracked-files=all"], {
    cwd: root, encoding: "utf8", maxBuffer: 64 * 1024 * 1024, stdio: ["ignore", "pipe", "ignore"],
  });
  const parts = raw.split("\0");
  const state = {};
  for (let i = 0; i < parts.length; i++) {
    const entry = parts[i];
    if (entry.length < 4) continue;
    const kind = entry.slice(0, 2);
    const relative = entry.slice(3);
    if (kind[0] === "R" || kind[0] === "C") i += 1; // old name follows as its own entry
    state[relative] = hashOf(path.join(root, relative));
  }
  return state;
}

function hashOf(file) {
  try {
    const info = fs.statSync(file);
    if (!info.isFile()) return "-";
    if (info.size > LARGE) return `size:${info.size}:${info.mtimeMs}`;
    return crypto.createHash("sha1").update(fs.readFileSync(file)).digest("hex");
  } catch {
    return "-";
  }
}

/** Files that are new in the state since the start, look different or are clean again. */
export function changed(before, after) {
  const names = new Set([...Object.keys(before), ...Object.keys(after)]);
  return [...names].filter((n) => before[n] !== after[n]).sort();
}

const storeFile = (input) => path.join(
  STORE, `${String(input.session_id || "none").replace(/[^\w-]/g, "")}-${String(input.agent_id).replace(/[^\w-]/g, "")}.json`,
);

/** Remove states of aborted roles after two days. */
function cleanUp() {
  const limit = Date.now() - 2 * 24 * 3600 * 1000;
  for (const name of fs.readdirSync(STORE)) {
    const file = path.join(STORE, name);
    try {
      if (fs.statSync(file).mtimeMs < limit) fs.rmSync(file, { force: true });
    } catch { /* fine */ }
  }
}

function violations(role, files, root, config) {
  const list = [];
  for (const relative of files) {
    let reason = checkTarget(path.join(root, relative));
    if (!reason) {
      for (const entry of config.locked || []) {
        const pattern = typeof entry === "string" ? entry : entry.path;
        if (pattern && matches(relative, [pattern])) reason = `${relative} is listed in the project as a generated or locked file.`;
      }
    }
    if (!reason) reason = checkArea(role, relative, config);
    if (reason) list.push(relative);
  }
  return list;
}

function main() {
  const input = readInput();
  if (!input || !input.agent_type || !input.agent_id) finish();
  const root = findRoot(input.cwd || process.cwd());
  if (!fs.existsSync(path.join(root, ".git"))) finish();
  const role = findRole(input.agent_type, root);
  if (!role) finish();
  const file = storeFile(input);

  if (input.hook_event_name === "SubagentStart") {
    fs.mkdirSync(STORE, { recursive: true });
    cleanUp();
    fs.writeFileSync(file, JSON.stringify({ root, state: readState(root) }));
    finish();
  }
  if (input.hook_event_name !== "SubagentStop" || !fs.existsSync(file)) finish();

  const saved = JSON.parse(fs.readFileSync(file, "utf8"));
  const config = readConfig(root);
  const outside = violations(role, changed(saved.state, readState(saved.root)), root, config);
  const list = outside.slice(0, AT_MOST).map((d) => `- ${d}`).join("\n")
    + (outside.length > AT_MOST ? `\n- … and ${outside.length - AT_MOST} more` : "");

  if (!outside.length) {
    fs.rmSync(file, { force: true });
    finish();
  }
  if (!input.stop_hook_active) {
    // The state stays: at the next end it is compared against the start again.
    process.stdout.write(JSON.stringify({
      decision: "block",
      reason: "Post-check via git status: since your start, files outside your area "
        + `(write access "${role.writeAccess}") were changed:\n${list}\n`
        + "If you changed one of them, even through the shell, undo exactly that change and report "
        + "it to the team lead as a proposal. Leave files you did not touch unchanged and "
        + "name them in your report. Then end your work.",
    }));
    finish();
  }
  fs.rmSync(file, { force: true });
  process.stdout.write(JSON.stringify({
    systemMessage: `workflow: after ${role.name} ended, files outside its area are changed `
      + `(source unclear, role or main session):\n${list}`,
  }));
  finish();
}

try {
  main();
} catch (error) {
  process.stderr.write(`workflow: post-check skipped (${error.message})\n`);
  process.exit(0);
}
