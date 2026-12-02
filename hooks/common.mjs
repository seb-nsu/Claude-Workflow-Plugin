// Shared functions of the hooks. Node standard library only.
//
// Principle: on an error of its own, a hook lets the call through (fail open) and writes the
// reason to stderr. A broken hook must not bring a session to a halt.
// Exception: the guard rules for roles in guard.mjs and an unreadable input. Those deny
// (fail closed), because an open gate does not protect.

import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { fromLegacy } from "./legacy.mjs";

export const PHASES = [
  "discovery", "concept", "backlog", "development", "acceptance", "pilot", "review", "retro",
  "design", "balancing", "production",
];

// Paths that count as tests unless the project says otherwise.
export const TEST_PATTERNS = [
  "tests/**", "test/**", "e2e/**", "**/tests/**", "**/test/**", "**/e2e/**", "**/__tests__/**",
  "**/test_*", "**/*_test.*", "**/*.test.*", "**/*.spec.*", "test_*",
];

export function readInput() {
  try {
    return JSON.parse(fs.readFileSync(0, "utf8"));
  } catch {
    return null;
  }
}

export function allow() {
  process.exit(0);
}

/** Same name as in the daily plugin, so shared hooks (rtk.mjs) run in both. */
export const passThrough = allow;

export function warn(text) {
  process.stderr.write(`workflow: ${text}\n`);
}

export const UNREADABLE = "The hook input is not readable. For safety, the call is denied. "
  + "If this keeps happening, check the versions of Claude Code and of the workflow plugin.";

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

export const posix = (p) => p.split(path.sep).join("/");

/** Root of the checkout: nearest folder upwards with .git (folder or file, so worktrees too). */
export function findRoot(start) {
  let folder = path.resolve(start || process.cwd());
  for (;;) {
    if (fs.existsSync(path.join(folder, ".git"))) return folder;
    const parent = path.dirname(folder);
    if (parent === folder) return path.resolve(process.env.CLAUDE_PROJECT_DIR || start || process.cwd());
    folder = parent;
  }
}

/** .claude/workflow.json of the project, with German names from version 1.x mapped to English. */
export function readConfig(root) {
  const file = path.join(root, ".claude", "workflow.json");
  if (!fs.existsSync(file)) return {};
  try {
    const data = JSON.parse(fs.readFileSync(file, "utf8"));
    return data && typeof data === "object" && !Array.isArray(data) ? fromLegacy(data) : {};
  } catch (error) {
    process.stderr.write(`workflow: .claude/workflow.json is not valid JSON (${error.message}); defaults apply.\n`);
    return {};
  }
}

/** Translate a glob with **, * and ? into a regular expression. */
export function globToRegex(pattern) {
  let source = "";
  const m = posix(pattern).replace(/^\.\//, "");
  for (let i = 0; i < m.length; i++) {
    const c = m[i];
    if (c === "*") {
      if (m[i + 1] === "*") {
        if (m[i + 2] === "/") { source += "(?:.*/)?"; i += 2; } else { source += ".*"; i += 1; }
      } else {
        source += "[^/]*";
      }
    } else if (c === "?") {
      source += "[^/]";
    } else {
      source += c.replace(/[.+^${}()|[\]\\]/g, "\\$&");
    }
  }
  return new RegExp(`^${source}$`, process.platform === "win32" ? "i" : "");
}

export const matches = (relative, patterns) => patterns.some((g) => globToRegex(g).test(relative));

/** Read the header of a role file (simple key: value lines). */
function readHeader(file) {
  const text = fs.readFileSync(file, "utf8");
  if (!text.startsWith("---")) return {};
  const end = text.indexOf("\n---", 3);
  if (end === -1) return {};
  const header = {};
  for (const line of text.slice(3, end).split(/\r?\n/)) {
    const at = line.indexOf(":");
    if (at > 0) header[line.slice(0, at).trim()] = line.slice(at + 1).trim().replace(/^"|"$/g, "");
  }
  return header;
}

// Write access as named in version 1.x ("schreibrecht: notizen") still counts.
const WRITE_ACCESS = { notizen: "notes", doku: "docs" };
const writeAccessOf = (header) => {
  const value = header.write_access || header.schreibrecht;
  return value ? WRITE_ACCESS[value] || value : null;
};

/**
 * Find the role for an agent_type. The plugin's roles are called "workflow:<name>",
 * the project's roles live under .claude/agents/. Without a "write_access" field there is
 * no restriction.
 */
export function findRole(agentType, root) {
  if (!agentType) return null;
  const name = String(agentType).split(":").pop();
  if (!/^[A-Za-z0-9_-]+$/.test(name)) return null;
  const places = [];
  if (process.env.CLAUDE_PLUGIN_ROOT) {
    places.push(path.join(process.env.CLAUDE_PLUGIN_ROOT, "agents", `${name}.md`));
    // Sub-plugins live in the workflow plugin's folder under plugins/<name>/agents/.
    const sub = String(agentType).includes(":") ? String(agentType).split(":")[0] : "";
    if (/^workflow-[a-z0-9-]+$/.test(sub)) {
      places.push(path.join(process.env.CLAUDE_PLUGIN_ROOT, "plugins", sub, "agents", `${name}.md`));
    }
  }
  places.push(path.join(root, ".claude", "agents", `${name}.md`));
  if (process.env.CLAUDE_PROJECT_DIR) places.push(path.join(process.env.CLAUDE_PROJECT_DIR, ".claude", "agents", `${name}.md`));
  for (const file of places) {
    if (fs.existsSync(file)) {
      const access = writeAccessOf(readHeader(file));
      if (access) return { name, writeAccess: access };
    }
  }
  // Roles from sub-plugins (workflow-game, workflow-ai …) do not live under this plugin.
  // All of them are review roles; if no file is found, "notes" applies
  // (closed rather than open).
  if (/^workflow-[a-z0-9-]+:/.test(String(agentType))) return { name, writeAccess: "notes" };
  return null;
}

// Phase folders of version 1.x: runs started before 2.0 can still write their notes there.
const LEGACY_PHASE_FOLDERS = ["erkundung", "konzept", "entwicklung", "abnahme", "nachziehen", "produktion"];

export function notesPatterns(config) {
  const folder = config.notes_dir || "docs";
  return [...PHASES, ...LEGACY_PHASE_FOLDERS].map((phase) => `${folder}/${phase}/**`);
}

export function isTemporary(file, input) {
  const places = [os.tmpdir(), input.scratchpad_dir, "/tmp"].filter(Boolean).map((o) => path.resolve(o));
  return places.some((place) => file === place || file.startsWith(place + path.sep));
}

export const OPEN_QUESTIONS = /(open[-_ ]?(questions|items)|offene[-_ ]?(fragen|punkte))/i;

// Test and CI configuration. The role with write access "code" changes it only if its write
// paths name it explicitly; otherwise it could weaken its own check.
export const CHECK_CONFIG = [
  "pytest.ini", "**/pytest.ini", "tox.ini", "**/tox.ini", "setup.cfg", "**/setup.cfg", "conftest.py",
  "**/vitest.config.*", "vitest.config.*", "**/vitest.workspace.*", "vitest.workspace.*",
  "**/jest.config.*", "jest.config.*", "**/playwright.config.*", "playwright.config.*",
  "**/.mocharc*", ".mocharc*", ".github/workflows/**",
];

// No wildcard: the project named exactly this file.
const explicit = (relative, patterns) => (patterns || []).some((m) => !/[*?]/.test(m) && matches(relative, [m]));

/**
 * May the role change the file (relative to the root, inside the project)?
 * Returns null if yes, otherwise the reason. Used when writing (write-access.mjs)
 * and when checking after a role ends (post-check.mjs).
 */
export function checkArea(role, relative, config) {
  const own = config.write_paths || {};
  const notes = notesPatterns(config);
  const tests = own.tests || TEST_PATTERNS;
  const perRole = own[role.name];
  const isClaudeMd = /(^|\/)claude\.md$/i.test(relative);

  let allowed;
  let area;
  switch (role.writeAccess) {
    case "notes":
      allowed = matches(relative, [...notes, ...(perRole || own.notes || [])]);
      area = "its notes file and evidence under " + notes[0].replace(/[^/]+\/\*\*$/, "<phase>/**");
      break;
    case "tests":
      allowed = matches(relative, [...tests, ...notes, ...(perRole || [])]) || OPEN_QUESTIONS.test(relative);
      area = "tests, test data, the notes file and the list of open questions";
      break;
    case "docs":
      allowed = !isClaudeMd && matches(relative, perRole || own.docs || ["docs/**", "**/*.md", "*.md", "CHANGELOG*"]);
      area = "documentation (not CLAUDE.md)";
      break;
    case "code":
      if (matches(relative, CHECK_CONFIG) && !explicit(relative, perRole)) {
        return (
          `Role ${role.name} does not change the check configuration ${relative}. Otherwise it could weaken its own check. `
          + "If the task needs this change, report it to the team lead. A project can allow the file explicitly under "
          + `write_paths.${role.name}.`
        );
      }
      allowed = !matches(relative, tests) && !isClaudeMd
        && (perRole ? matches(relative, [...perRole, ...notes]) || OPEN_QUESTIONS.test(relative) : true);
      area = perRole
        ? `the areas ${perRole.join(", ")} (no tests, no check configuration, not CLAUDE.md)`
        : "code and documentation, but no tests, no check configuration and not CLAUDE.md";
      break;
    default:
      return null;
  }

  if (allowed) return null;
  return (
    `Role ${role.name} may not change ${relative}. Allowed: ${area}. `
    + "If the task needs this change, report it to the team lead instead of making it yourself."
  );
}
