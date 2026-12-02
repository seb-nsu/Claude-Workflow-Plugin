// SessionStart hook: does the project have a CLAUDE.md spelled exactly like this?
//
// - Not a git project: nothing.
// - CLAUDE.md present: nothing, unless it is very long (it is loaded in every session).
//   Measured in characters, because the cost depends on the amount of text, not the number of lines.
// - Only claude.md, Claude.md or similar: hint to rename it. On Windows and macOS Claude Code
//   finds the file, on Linux and in cloud sessions it does not.
// - No file: hint to create it first.
//
// The output goes into the session as additional context. If everything is fine, the hook
// prints nothing and costs no tokens. Turn off per project: "claude_md_hint": false
// in .claude/workflow.json.

import fs from "node:fs";
import path from "node:path";
import { findRoot, readConfig, readInput, warn } from "./common.mjs";

export const LIMIT_CHARACTERS = 10000; // about 2,500 to 3,000 tokens

function report(text) {
  process.stdout.write(JSON.stringify({
    hookSpecificOutput: { hookEventName: "SessionStart", additionalContext: text },
  }));
  process.exit(0);
}

try {
  const input = readInput() || {};
  const root = findRoot(input.cwd || process.env.CLAUDE_PROJECT_DIR || process.cwd());
  if (!root) process.exit(0);
  if (readConfig(root).claude_md_hint === false) process.exit(0);

  // Compare exact names: existsSync is case-insensitive on Windows and macOS.
  const names = fs.readdirSync(root);
  if (names.includes("CLAUDE.md")) {
    const characters = fs.readFileSync(path.join(root, "CLAUDE.md"), "utf8").length;
    if (characters > LIMIT_CHARACTERS) {
      report(
        `Note from daily: this project's CLAUDE.md has ${characters} characters (about ${Math.round(characters / 3.5)} tokens) and is loaded in every session. `
        + "Suggest to the human once to move details into docs/ and link them there. Do not change it unasked.",
      );
    }
    process.exit(0);
  }

  const wrong = names.find((n) => n.toLowerCase() === "claude.md");
  if (wrong) {
    report(
      `Note from daily: the project file is called "${wrong}" instead of "CLAUDE.md". `
      + "On Linux and in cloud sessions Claude Code therefore does not load it. "
      + `Suggest to the human to rename it (git mv "${wrong}" tmp.md && git mv tmp.md CLAUDE.md).`,
    );
  }

  const agents = names.includes("AGENTS.md");
  report(
    "Note from daily: this project has no CLAUDE.md. "
    + (agents
      ? "There is an AGENTS.md. Suggest creating a CLAUDE.md with the line \"@AGENTS.md\". "
      : "Suggest to the human to create it first (/init or by hand): purpose, commands to install and check, structure, rules. ")
    + "Do not create it unasked.",
  );
} catch (error) {
  warn(`CLAUDE.md hint skipped (${error.message})`);
  process.exit(0);
}
