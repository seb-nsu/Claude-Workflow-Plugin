// PreToolUse hook for Bash and PowerShell (on Windows, Claude Code runs commands with PowerShell).
//
// 1. Roles with restricted write access may not change the state of the repository through
//    git. Review roles, test author and docs updater: no commit, push, reset,
//    restore, checkout of files, clean, stash, merge, rebase. Implementer: no push and
//    no pull request; the team lead does that.
// 2. Before every "git commit", the project's check command runs if .claude/workflow.json
//    names one under "pre_commit". If it fails, the commit does not happen.
//    The logic is in commit-check.mjs, the same as in the daily plugin; if both are active,
//    the check command runs only once.
//
// 3. For every role (every call with agent_type), the guard rules from guard.mjs apply:
//    no code from the network straight into an interpreter, nothing set up permanently, no
//    change to settings, hooks, the project file, git configuration or shell startup
//    files. These rules fail closed.
//
// 4. In projects with .claude/workflow.json, the pull request rules from pull-request.mjs
//    apply to every call: draft only, body from a file, no closing keyword.
//    Turn off with "pr_rules": false.
//
// This hook does not fully detect writes to other files through the shell (redirects, sed -i).
// The check with "git status", post-check.mjs and the script weaknesses.py of acceptance
// cover that.

import fs from "node:fs";
import path from "node:path";
import {
  UNREADABLE, allow, deny, findRole, findRoot, readConfig, readInput,
} from "./common.mjs";
import { GIT, preCommitReason } from "./commit-check.mjs";
import { checkPr } from "./pull-request.mjs";
import { checkCommand } from "./guard.mjs";

const git = (subcommands) => new RegExp(GIT + `(?:${subcommands})\\b`);

const CHANGING = git("commit|push|reset|restore|clean|stash|merge|rebase|cherry-pick|revert|am|apply|rm|mv");
const CHECKOUT_FILE = new RegExp(GIT + String.raw`checkout\b[^|;&]*(?:\s--\s|\s\.(?:\s|$))`);
const PUSH_OR_PR = new RegExp(`${GIT}push\\b|\\bgh\\s+pr\\s+(?:create|merge)\\b`);

// The guard rule comes before everything else and fails closed.
const raw = readInput();
const powerShell = raw?.tool_name === "PowerShell";
if (!raw) deny(UNREADABLE);
if (raw.agent_type && raw.tool_input && typeof raw.tool_input.command === "string") {
  let reason;
  try {
    reason = checkCommand(raw.tool_input.command, powerShell);
  } catch (error) {
    reason = `The guard check failed (${error.message}); the call is denied.`;
  }
  if (reason) deny(reason);
}

try {
  const input = raw;
  const command = input?.tool_input?.command;
  if (typeof command !== "string") allow();

  const cwd = input.cwd || process.cwd();
  const root = findRoot(cwd);
  const role = findRole(input.agent_type, root);

  if (role && ["notes", "tests", "docs"].includes(role.writeAccess)) {
    if (CHANGING.test(command) || CHECKOUT_FILE.test(command)) {
      deny(
        `Role ${role.name} does not change the state of the repository through git. `
        + "Reading commands (status, diff, log, show) are allowed. The team lead makes commits.",
      );
    }
  }
  if (role && role.writeAccess === "code" && PUSH_OR_PR.test(command)) {
    deny(`Role ${role.name} does not push and does not open a pull request. The team lead does that.`);
  }

  if (/\bgh\s/.test(command) && fs.existsSync(path.join(root, ".claude", "workflow.json"))
      && readConfig(root).pr_rules !== false) {
    const reason = checkPr(command, cwd, powerShell);
    if (reason) deny(reason);
  }

  const reason = preCommitReason(input, root, readConfig(root));
  if (reason) deny(reason);
  allow();
} catch (error) {
  process.stderr.write(`workflow: commands hook skipped (${error.message})\n`);
  process.exit(0);
}
