// PreToolUse hook for Write, Edit and NotebookEdit.
//
// 1. The project's locked paths (generated files) may not be changed by hand by anyone,
//    not even the main session.
// 2. Roles with the field "write_access" may only write inside their area:
//      notes    only the notes folders of the phases
//      tests    only tests and test data
//      docs     only documentation, not CLAUDE.md
//      code     everything except tests and check configuration (or the areas the project names)
//    The main session and roles without the field are not restricted.
// 3. For every role (every call with agent_type), settings, hooks, the project file,
//    git hooks, shell startup files and similar targets are locked (guard.mjs). This rule
//    fails closed.
//
// Areas can be adjusted per project in .claude/workflow.json under "write_paths".

import path from "node:path";
import {
  UNREADABLE, allow, checkArea, deny, findRole, findRoot, isTemporary, matches, posix, readConfig, readInput,
} from "./common.mjs";
import { checkTarget } from "./guard.mjs";

// The guard rule comes before everything else and fails closed.
const raw = readInput();
if (!raw) deny(UNREADABLE);
if (raw.agent_type) {
  const rawTarget = raw.tool_input?.file_path || raw.tool_input?.notebook_path;
  if (rawTarget) {
    let reason;
    try {
      reason = checkTarget(path.resolve(raw.cwd || process.cwd(), rawTarget));
    } catch (error) {
      reason = `The guard check failed (${error.message}); the call is denied.`;
    }
    if (reason) deny(reason);
  }
}

try {
  const input = raw;
  const target = input?.tool_input?.file_path || input?.tool_input?.notebook_path;
  if (!input || !target) allow();

  const cwd = input.cwd || process.cwd();
  const file = path.resolve(cwd, target);
  const root = findRoot(cwd);
  const config = readConfig(root);
  const relative = posix(path.relative(root, file));
  const outside = relative.startsWith("..") || path.isAbsolute(relative);

  // 1. Locked paths apply to everyone.
  if (!outside) {
    for (const entry of config.locked || []) {
      const pattern = typeof entry === "string" ? entry : entry.path;
      if (pattern && matches(relative, [pattern])) {
        const hint = typeof entry === "object" && entry.hint ? ` ${entry.hint}` : "";
        deny(`${relative} is listed in the project as a generated or locked file and is not changed by hand.${hint}`);
      }
    }
  }

  // 2. The role's write area.
  const role = findRole(input.agent_type, root);
  if (!role) allow();
  if (outside) {
    // Temporary files (own check scripts, intermediate results) are allowed.
    if (isTemporary(file, input)) allow();
    deny(`Role ${role.name} only writes inside the project. ${file} is outside.`);
  }

  const reason = checkArea(role, relative, config);
  if (reason) deny(reason);
  allow();
} catch (error) {
  process.stderr.write(`workflow: write-access hook skipped (${error.message})\n`);
  process.exit(0);
}
