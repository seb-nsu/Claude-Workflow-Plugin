// Shared functions of the hooks. Node standard library only.
//
// Principle: on an error of its own, a hook lets the call through (fail open) and writes the
// reason to stderr. A broken hook must not bring a session to a halt.

import fs from "node:fs";
import path from "node:path";
import { fromLegacy } from "./legacy.mjs";

export function readInput() {
  try {
    return JSON.parse(fs.readFileSync(0, "utf8"));
  } catch {
    return null;
  }
}

/** End without output: Claude Code carries on unchanged. */
export function passThrough() {
  process.exit(0);
}

export function deny(reason) {
  process.stdout.write(JSON.stringify({
    hookSpecificOutput: {
      hookEventName: "PreToolUse",
      permissionDecision: "deny",
      permissionDecisionReason: reason,
    },
  }));
  process.exit(0);
}

export function warn(text) {
  process.stderr.write(`daily: ${text}\n`);
}

/** Root of the checkout: nearest folder upwards with .git (folder or file). Null if none. */
export function findRoot(start) {
  let folder = path.resolve(start || process.cwd());
  for (;;) {
    if (fs.existsSync(path.join(folder, ".git"))) return folder;
    const parent = path.dirname(folder);
    if (parent === folder) return null;
    folder = parent;
  }
}

/**
 * .claude/workflow.json of the project; the same file as in the workflow plugin. German names
 * from version 1.x are mapped to English.
 */
export function readConfig(root) {
  if (!root) return {};
  const file = path.join(root, ".claude", "workflow.json");
  if (!fs.existsSync(file)) return {};
  try {
    const data = JSON.parse(fs.readFileSync(file, "utf8"));
    return data && typeof data === "object" && !Array.isArray(data) ? fromLegacy(data) : {};
  } catch (error) {
    warn(`.claude/workflow.json is not valid JSON (${error.message}); defaults apply.`);
    return {};
  }
}
