// PreToolUse hook for Bash and PowerShell: before every "git commit", the project's check command runs if
// .claude/workflow.json names one under "pre_commit". If it fails, the commit does not
// happen, and Claude gets the last 40 lines of output.
//
// The logic is in commit-check.mjs, the same as in the workflow plugin. If both plugins are
// active, the check command still runs only once (once.mjs).

import { preCommitReason } from "./commit-check.mjs";
import { deny, findRoot, passThrough, readConfig, readInput, warn } from "./common.mjs";

try {
  const input = readInput();
  if (typeof input?.tool_input?.command !== "string") passThrough();
  const root = findRoot(input.cwd || process.env.CLAUDE_PROJECT_DIR || process.cwd());
  const reason = preCommitReason(input, root, readConfig(root));
  if (reason) deny(reason);
  passThrough();
} catch (error) {
  warn(`pre-commit hook skipped (${error.message})`);
  process.exit(0);
}
