// Once per tool call: the daily plugin and the workflow plugin bring the same Bash hooks
// (rtk, check command before the commit). If both are active, both hooks start for the same
// call at the same time. Whoever creates the marker for this call first does the work; the
// other lets the call through. A denial from either one is enough to stop the call.
//
// This file is the same in both plugins (test: tools/test_shared_parts.py). Node standard
// library only. Without tool_use_id in the input (older Claude Code versions) and on any
// error of its own, "do the work" applies: better to check twice than not at all.

import fs from "node:fs";
import os from "node:os";
import path from "node:path";

const FOLDER = path.join(os.tmpdir(), "claude-hooks-once");
const ONE_DAY = 24 * 60 * 60 * 1000;

function cleanUp() {
  const limit = Date.now() - ONE_DAY;
  for (const name of fs.readdirSync(FOLDER)) {
    const file = path.join(FOLDER, name);
    try {
      if (fs.statSync(file).mtimeMs < limit) fs.unlinkSync(file);
    } catch {
      // removed at the same time: fine
    }
  }
}

/** true if this hook takes on the task "kind" for this tool call. */
export function once(input, kind) {
  const id = input && typeof input.tool_use_id === "string" ? input.tool_use_id : "";
  if (!id) return true;
  try {
    fs.mkdirSync(FOLDER, { recursive: true });
    const name = `${kind}-${id}`.replace(/[^A-Za-z0-9_.-]/g, "_");
    fs.closeSync(fs.openSync(path.join(FOLDER, name), "wx"));
    if (Math.random() < 0.02) cleanUp();
    return true;
  } catch (error) {
    return error.code !== "EEXIST";
  }
}
