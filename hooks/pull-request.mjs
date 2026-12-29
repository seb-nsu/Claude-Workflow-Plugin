// Rules for pull requests, enforced technically instead of only as text in the skill (WP-01, step 3).
//
// Applies to every call (the main session too), but only in projects with
// .claude/workflow.json and not if it says "pr_rules": false.
//
//   gh pr create     only with --draft, body only from a file (--body-file / -F),
//                    no closing keyword in title or body
//   gh pr edit       body only from a file, no closing keyword
//   gh api …/pulls   (new pull request) only with draft=true and body=@<file>,
//                    no closing keyword
//
// On an error of its own the hook lets the call through (like the other rules except
// guard.mjs). A named but unreadable body file leads to a denial, because the body
// cannot be checked then.

import fs from "node:fs";
import path from "node:path";

export const CLOSING = /\b(close[sd]?|fix(?:e[sd])?|resolve[sd]?)\s*:?\s+((?:[\w.-]+\/[\w.-]+)?#\d+|https:\/\/github\.com\/\S+\/issues\/\d+)/i;

// Splits a command line into words, with single and double quotes. In PowerShell the escape
// character is "`", and "\\" belongs to the path.
export function words(command, escape = "\\") {
  const result = [];
  let current = "";
  let quote = null;
  let started = false;
  for (let i = 0; i < command.length; i += 1) {
    const z = command[i];
    if (quote) {
      if (z === quote) quote = null;
      else if (z === escape && quote === '"' && i + 1 < command.length) current += command[++i];
      else current += z;
    } else if (z === "'" || z === '"') {
      quote = z;
      started = true;
    } else if (/\s/.test(z)) {
      if (started || current) result.push(current);
      current = "";
      started = false;
    } else if (z === escape && i + 1 < command.length) {
      current += command[++i];
      started = true;
    } else {
      current += z;
      started = true;
    }
  }
  if (started || current) result.push(current);
  return result;
}

// Splits at ;, &&, || and | into single commands (ignoring quotes in the
// text; the text belongs in a file anyway).
function commands(line) {
  return line.split(/\s*(?:;|&&|\|\||\|)\s*/).filter(Boolean);
}

function valueOf(list, names) {
  for (let i = 0; i < list.length; i += 1) {
    for (const name of names) {
      if (list[i] === name && i + 1 < list.length) return list[i + 1];
      if (name.startsWith("--") && list[i].startsWith(`${name}=`)) return list[i].slice(name.length + 1);
    }
  }
  return null;
}

function fileText(file, cwd) {
  if (file === "-") return { error: "The body comes from standard input and cannot be checked. Name a file." };
  try {
    return { text: fs.readFileSync(path.resolve(cwd, file), "utf8") };
  } catch {
    return { error: `The body file ${file} is not readable; the body cannot be checked.` };
  }
}

function keyword(text, where) {
  const match = CLOSING.exec(text || "");
  return match
    ? `${where} contains the closing keyword "${match[0]}". Pull requests close nothing automatically; `
      + "write \"Belongs to #12\" instead. Issues are closed only after acceptance and the human's decision."
    : null;
}

function ghPr(w, cwd) {
  const sub = w[2];
  if (sub !== "create" && sub !== "edit") return null;
  if (sub === "create" && !w.includes("--draft") && !w.includes("-d")) {
    return "Pull requests are opened as drafts until acceptance: `gh pr create --draft …`.";
  }
  if (w.some((x) => x === "--body" || x === "-b" || x.startsWith("--body="))) {
    return "The body of a pull request is passed as a file (`--body-file <file>`), never on the command line.";
  }
  if (sub === "create" && w.some((x) => x === "--fill" || x === "-f" || x === "--fill-first" || x === "--fill-verbose")) {
    return "`--fill` takes text from the commits unchecked. Pass the body as a file (`--body-file <file>`).";
  }
  const title = valueOf(w, ["--title", "-t"]);
  const titleReason = keyword(title, "The title");
  if (titleReason) return titleReason;
  const file = valueOf(w, ["--body-file", "-F"]);
  if (sub === "create" && !file) {
    return "The body of a pull request is passed as a file: `gh pr create --draft --body-file <file>`.";
  }
  if (file) {
    const read = fileText(file, cwd);
    if (read.error) return read.error;
    return keyword(read.text, `The body file ${file}`);
  }
  return null;
}

function ghApi(w, cwd) {
  const apiPath = w.slice(2).find((x) => !x.startsWith("-") && /(^|\/)repos\/[^/]+\/[^/]+\/pulls\/?$/.test(x));
  if (!apiPath) return null;
  const fields = {};
  for (let i = 2; i < w.length; i += 1) {
    if (["-f", "-F", "--field", "--raw-field"].includes(w[i]) && i + 1 < w.length) {
      const [name, ...rest] = w[i + 1].split("=");
      fields[name] = rest.join("=");
      i += 1;
    }
  }
  const method = (valueOf(w, ["-X", "--method"]) || (Object.keys(fields).length ? "POST" : "GET")).toUpperCase();
  if (method !== "POST") return null;
  if (fields.draft !== "true") {
    return "Pull requests are opened as drafts until acceptance: pass `-F draft=true`.";
  }
  const titleReason = keyword(fields.title, "The title");
  if (titleReason) return titleReason;
  if (fields.body === undefined) return null;
  if (!fields.body.startsWith("@")) {
    return "The body of a pull request is passed as a file (`-F body=@<file>`), never on the command line.";
  }
  const read = fileText(fields.body.slice(1), cwd);
  if (read.error) return read.error;
  return keyword(read.text, `The body file ${fields.body.slice(1)}`);
}

export function checkPr(command, cwd, powerShell = false) {
  for (const part of commands(command)) {
    const w = words(part.trim(), powerShell ? "`" : "\\");
    const start = w.indexOf("gh");
    if (start < 0) continue;
    const rest = w.slice(start);
    const reason = rest[1] === "pr" ? ghPr(rest, cwd) : rest[1] === "api" ? ghApi(rest, cwd) : null;
    if (reason) return reason;
  }
  return null;
}
