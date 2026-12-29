// PreToolUse hook for Bash: rewrites commands through rtk, so that their output is shortened
// before a model reads it (https://github.com/rtk-ai/rtk).
//
// Replaces the hook that "rtk init -g" creates; both together rewrite twice. Advantages
// over that one: needs neither Bash nor jq, and the project's check command stays
// unshortened, so that its output works as evidence (in the workflow plugin: blueprint, rule 4).
//
// This file is the same in the daily plugin and the workflow plugin (test:
// tools/test_shared_parts.py). If both are active, only one rewrites (once.mjs).
//
// Only for Bash, not for the tool PowerShell: rtk rewrites Bash syntax and judges by the allow rules
// for Bash, while Claude Code has rules of its own for PowerShell.
//
// Flow:
// - rtk not installed or "rtk": false in .claude/workflow.json: nothing.
// - Command contains "check_command" or "pre_commit" from .claude/workflow.json: nothing.
// - Otherwise "rtk rewrite <command>". Answer according to rtk's protocol:
//     0 + output   rewrite and allow (an allow rule of the human matches)
//     3 + output   rewrite, Claude Code asks as usual
//     1, 2, other  leave unchanged (2: a deny rule applies, which Claude Code applies itself)
// So only what the human's own allow rules already allow is allowed. The guard rules for
// roles in the workflow plugin (commands.mjs) check the original command; a denial
// there takes precedence over any permission from here.

import { spawnSync } from "node:child_process";
import { once } from "./once.mjs";
import { findRoot, passThrough, readConfig, readInput, warn } from "./common.mjs";

export function exempt(command, config) {
  return ["check_command", "pre_commit"].some((key) => {
    const value = config[key];
    return typeof value === "string" && value.trim() && command.includes(value.trim());
  });
}

try {
  const input = readInput();
  const command = input?.tool_input?.command;
  if (typeof command !== "string" || !command.trim() || /^\s*rtk\s/.test(command)) passThrough();

  const root = findRoot(input.cwd || process.env.CLAUDE_PROJECT_DIR || process.cwd());
  const config = readConfig(root);
  if (config.rtk === false || exempt(command, config)) passThrough();
  if (!once(input, "rtk")) passThrough();

  const env = { ...process.env };
  // This channel loosens rtk's permission check; an inherited value must not get through.
  delete env.RTK_REWRITE_HOST;
  const run = spawnSync("rtk", ["rewrite", command], {
    encoding: "utf8", timeout: 5000, env, cwd: root || undefined, windowsHide: true,
  });
  if (run.error) passThrough(); // rtk not installed or cannot start

  const rewritten = (run.stdout || "").trim();
  if (![0, 3].includes(run.status) || !rewritten || rewritten === command.trim()) passThrough();

  const output = {
    hookEventName: "PreToolUse",
    updatedInput: { ...input.tool_input, command: rewritten },
  };
  if (run.status === 0) {
    output.permissionDecision = "allow";
    output.permissionDecisionReason = "rtk: shortened output (allow rule matches)";
  }
  process.stdout.write(JSON.stringify({ hookSpecificOutput: output }));
  process.exit(0);
} catch (error) {
  warn(`rtk hook skipped (${error.message})`);
  process.exit(0);
}
