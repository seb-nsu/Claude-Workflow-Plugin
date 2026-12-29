// PostToolUseFailure hook for Bash and PowerShell: when the same error comes for the third time, it suggests
// daily:debugging once. No model call, otherwise no output, holds nothing up.
//
// "The same error": same error lines without folders, times and standalone numbers, because
// line numbers move while editing. The command itself does not count. If one of the error
// lines changes, that is progress and counts anew. Failures without a recognisable error line
// (grep without a match) and interruptions by the human do not count.
//
// Remembered per session and role in the temp folder, only as a checksum and a counter. After
// an hour without this error the count starts again.
// Turn off per project: "repeated_error_hint": false in .claude/workflow.json.
//
// Idea: microsoft/TokenEconomizer, loopguard (MIT), see sources/other-sources.md. Own code.

import { createHash } from "node:crypto";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { findRoot, passThrough, readConfig, readInput, warn } from "./common.mjs";

const LIMIT = 3;
const HOUR = 60 * 60 * 1000;
const FOLDER = path.join(os.tmpdir(), "daily-errors");
const ERROR = /\b\w*(?:Error|Exception)\b|\b(?:error|fatal|failed|failure|panic|fehler)\b|not found|not recognized|no such file|cannot |permission denied|^not ok\b|^(?:--- )?FAIL\b|^\s*[✕✗×]/i;
// Headings and counts do not say what went wrong.
const EMPTY = /^Traceback |^Exit code \d+$|^=+.*=+$|\b\d+ (?:failed|errors?|failures?)\b|^npm (?:ERR!|error) (?:code|errno|A complete log)/i;

const checksum = (text) => createHash("sha256").update(text).digest("hex").slice(0, 24);

/** Checksum of the error, or null if no error line is recognisable. */
function fingerprint(output) {
  const lines = output.replace(/\x1b\[[0-9;]*[A-Za-z]/g, "").split(/\r?\n/).map((line) => line.trim())
    .filter((line) => ERROR.test(line) && !EMPTY.test(line))
    .map((line) => line.slice(0, 500)
      .replace(/(?:[A-Za-z]:)?(?:[\w.~@-]*[\\/])+/g, "")
      .replace(/\b0x[0-9a-f]+\b/gi, "#")
      .replace(/\b\d+(?:[.:,]\d+)*(?:ms|s)?\b/g, "#"));
  const unique = [...new Set(lines)].slice(0, 20);
  return unique.length ? checksum(unique.join("\n")) : null;
}

function cleanUp(now) {
  for (const name of fs.readdirSync(FOLDER)) {
    const file = path.join(FOLDER, name);
    if (now - fs.statSync(file).mtimeMs > 24 * HOUR) fs.rmSync(file, { force: true });
  }
}

try {
  const input = readInput();
  if (!input || input.is_interrupt === true || typeof input.error !== "string" || !input.session_id) passThrough();
  const root = findRoot(input.cwd || process.env.CLAUDE_PROJECT_DIR || process.cwd());
  if (readConfig(root).repeated_error_hint === false) passThrough();
  const error = fingerprint(input.error);
  if (!error) passThrough();

  const now = Date.now();
  fs.mkdirSync(FOLDER, { recursive: true, mode: 0o700 });
  const file = path.join(FOLDER, `${checksum(`${input.session_id}|${input.agent_id || ""}`)}.json`);
  let state = {};
  try {
    state = JSON.parse(fs.readFileSync(file, "utf8")) || {};
  } catch {
    cleanUp(now); // first report of this session
  }
  const before = state[error];
  const count = before && now - before.last < HOUR ? before.count + 1 : 1;
  state[error] = { count, last: now };
  fs.writeFileSync(file, JSON.stringify(state));

  if (count === LIMIT) {
    process.stdout.write(JSON.stringify({
      hookSpecificOutput: {
        hookEventName: "PostToolUseFailure",
        additionalContext: "Hint from daily: the same error came for the third time in this session. "
          + "Do not change anything else on suspicion, use the skill daily:debugging (first prove the cause, then fix). "
          + "If it is already running, check the next hypothesis or talk to the human.",
      },
    }));
  }
  process.exit(0);
} catch (error) {
  warn(`hint about repeated errors skipped (${error.message})`);
  process.exit(0);
}
