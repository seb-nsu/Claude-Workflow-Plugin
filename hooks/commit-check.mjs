// Check command before every "git commit": if .claude/workflow.json names a command under
// "pre_commit", it runs in the root folder before the commit. If it fails, preCommitReason
// returns the reason for the denial with the last 40 lines of output; otherwise null.
//
// This file is the same in the daily plugin and the workflow plugin (test:
// tools/test_shared_parts.py). If both are active, the check command runs only once (once.mjs).
// Node standard library only.

import { spawnSync } from "node:child_process";
import { once } from "./once.mjs";

// "git", optionally with -C <path> or -c <key=value>, then the subcommand.
export const GIT = String.raw`\bgit(?:\.exe)?(?:\s+-[Cc]\s+(?:"[^"]*"|'[^']*'|\S+))*\s+`;
export const COMMIT = new RegExp(GIT + String.raw`commit\b`);

export function preCommitReason(input, root, config) {
  const command = input?.tool_input?.command;
  if (typeof command !== "string" || !COMMIT.test(command)) return null;
  const check = config.pre_commit;
  if (!root || typeof check !== "string" || !check.trim()) return null;
  if (!once(input, "pre-commit")) return null;

  const seconds = Number(config.pre_commit_seconds) > 0 ? Number(config.pre_commit_seconds) : 600;
  const run = spawnSync(check, {
    cwd: root, shell: true, encoding: "utf8", timeout: seconds * 1000, maxBuffer: 32 * 1024 * 1024,
  });
  if (!run.error && run.status === 0) return null;
  const output = `${run.stdout || ""}\n${run.stderr || ""}`.trim().split(/\r?\n/).slice(-40).join("\n");
  const reason = run.error ? `not executable or timed out (${run.error.message})` : `exit code ${run.status}`;
  return `No commit: the project's check command failed (${reason}).\n`
    + `Command: ${check}\nLast lines of output:\n${output}\n`
    + "Fix the cause and then commit again. Do not adjust expected values in tests to make the run green.";
}
