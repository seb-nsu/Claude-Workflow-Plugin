// PreToolUse hook for Edit, Write, MultiEdit, Bash and PowerShell: Claude does not change existing check
// rules of ESLint, Ruff and mypy. Otherwise a red run turns green because the rule disappears
// instead of the error.
//
// - Own files (eslint.config.*, .eslintrc*, .eslintignore, ruff.toml, mypy.ini ...): every
//   change to an existing file is denied. Creating a new one is allowed.
// - Mixed files (pyproject.toml, setup.cfg, package.json): denied only if the part for ESLint,
//   Ruff or mypy changes. Dependencies and version stay free.
// - Bash: only the usual routes (>, tee, sed -i, perl -i, cp, mv, rm, truncate) to own files.
//   PowerShell: the same with its cmdlets (powershell.mjs). No complete protection, for example not against a script that writes the file.
//
// Turn off per project: "check_rules_guard": false in .claude/workflow.json. The human does
// that; if Claude sets the key with a write tool, the hook denies that too.
//
// Workflow plugin: it locks setup.cfg for its roles itself, so the hook holds back there. It
// does not name ESLint, Ruff and mypy files, so apart from that the hook applies to roles too.
//
// Codex and Cursor: adapter.mjs only hands over the file, not the new content. Own files are
// protected there, mixed files are not.
//
// Idea: affaan-m/ECC, config-protection.js (MIT), see sources/other-sources.md. Own code.

import fs from "node:fs";
import path from "node:path";
import { deny, findRoot, passThrough, readConfig, readInput, warn } from "./common.mjs";
import { fromLegacy } from "./legacy.mjs";
import { powerShellTargets } from "./powershell.mjs";

const OWN = [
  /^\.eslintrc(\.[\w-]+)*$/, /^eslint\.config(\.[\w-]+)*\.[cm]?[jt]s$/, /^\.eslintignore$/,
  /^\.?ruff\.toml$/, /^\.?mypy\.ini$/,
];
const isOwn = (file) => OWN.some((pattern) => pattern.test(path.basename(file).toLowerCase()));

/** Lines of the sections whose name matches, without blank lines and comments. */
function sections(text, matches) {
  const found = [];
  let section = "";
  for (const raw of text.split("\n")) {
    const line = raw.trim();
    if (!line || /^[#;]/.test(line)) continue;
    const head = line.match(/^\[{1,2}([^[\]]+)\]{1,2}\s*(?:#.*)?$/);
    if (head) section = head[1].replace(/["'\s]/g, "");
    const key = head ? "" : (line.match(/^([\w."'-]+)\s*=/)?.[1] || "").replace(/["']/g, "");
    if (matches(section) || (key && matches(section ? `${section}.${key}` : key))) found.push(line);
  }
  return found.join("\n");
}

// Mixed files: function that pulls out the protected part ("" = none present).
const MIXED = {
  "pyproject.toml": (text) => sections(text, (name) => /^tool\.(ruff|mypy)(\.|$)/.test(name)),
  "setup.cfg": (text) => sections(text, (name) => /^mypy(-|$)/.test(name)),
  "package.json": (text) => {
    const { eslintConfig, eslintIgnore } = JSON.parse(text);
    return eslintConfig || eslintIgnore ? JSON.stringify([eslintConfig, eslintIgnore]) : "";
  },
};

const unixLines = (text) => text.replace(/\r\n/g, "\n");

/** Content after the call. null if the call does not fit anyway or names no content. */
function contentAfter(before, call) {
  if (typeof call.content === "string") return unixLines(call.content);
  let text = before;
  for (const step of Array.isArray(call.edits) ? call.edits : [call]) {
    const from = unixLines(String(step?.old_string ?? ""));
    const to = unixLines(String(step?.new_string ?? ""));
    if (!from || !text.includes(from)) return null;
    text = step.replace_all ? text.split(from).join(to) : text.replace(from, () => to);
  }
  return text;
}

const exists = (file) => {
  try {
    fs.lstatSync(file);
    return true;
  } catch (error) {
    return error.code !== "ENOENT" && error.code !== "ENOTDIR";
  }
};

function reason(file) {
  return `Stopped: ${file} contains existing check rules (ESLint, Ruff or mypy). `
    + "Fix the cause in the code instead of changing the rule, and do not look for another way to the file. "
    + "If the rule really has to change, tell the human the rule, the reason and the exact change. "
    + "They make it themselves or turn the guard off for it (\"check_rules_guard\": false in .claude/workflow.json).";
}

function checkWrite(input, cwd, root) {
  const call = input.tool_input || {};
  if (typeof call.file_path !== "string" || !call.file_path) return null;
  const file = path.resolve(cwd, call.file_path);
  const name = path.basename(file).toLowerCase();

  if (root && file === path.join(root, ".claude", "workflow.json")) {
    const text = contentAfter(exists(file) ? unixLines(fs.readFileSync(file, "utf8")) : "", call);
    return text !== null && fromLegacy(JSON.parse(text))?.check_rules_guard === false
      ? "Stopped: only the human turns off the guard of the check rules (\"check_rules_guard\"). Tell them what you need it for."
      : null;
  }
  if (isOwn(file)) return exists(file) ? reason(name) : null;

  const part = Object.hasOwn(MIXED, name) ? MIXED[name] : null;
  if (!part || !exists(file)) return null;
  if (name === "setup.cfg" && /^workflow(-[a-z0-9-]+)?:/.test(String(input.agent_type || ""))) return null;
  const before = unixLines(fs.readFileSync(file, "utf8"));
  const old = part(before);
  if (!old) return null;
  const after = contentAfter(before, call);
  return after !== null && part(after) !== old ? `${reason(name)} The rest of the file is free.` : null;
}

/** Split a command line into simple commands; redirections are in it as a word of their own, ">". */
function split(command) {
  const text = command.replace(/<<-?\s*(["']?)(\w+)\1([^\n]*)\n[\s\S]*?\n[ \t]*\2(?=\n|$)/g, "$3");
  const commands = [[]];
  let word = null;
  let quote = "";
  const endWord = () => {
    if (word !== null) commands.at(-1).push(word);
    word = null;
  };
  for (let i = 0; i < text.length; i++) {
    const c = text[i];
    if (quote) {
      if (c === quote) quote = "";
      else word += c;
    } else if (c === "'" || c === '"') {
      quote = c;
      word ??= "";
    } else if (c === "\\" && i + 1 < text.length) {
      i += 1;
      if (text[i] !== "\n") word = (word ?? "") + text[i];
    } else if (c === ">") {
      endWord();
      if (text[i + 1] === ">" || text[i + 1] === "|") i += 1;
      commands.at(-1).push(">");
    } else if (/[;|&\n()]/.test(c)) {
      endWord();
      commands.push([]);
    } else if (/\s/.test(c)) {
      endWord();
    } else {
      word = (word ?? "") + c;
    }
  }
  endWord();
  return commands.filter((words) => words.length);
}

/** Files that a simple command writes, moves or deletes. */
function targets(words) {
  const found = words.filter((_, i) => words[i - 1] === ">");
  const plain = words.filter((w, i) => w !== ">" && words[i - 1] !== ">");
  while (/^(\w+=.*|sudo|git|command)$/.test(plain[0] || "")) plain.shift();
  const program = path.basename(plain[0] || "");
  const rest = plain.slice(1).filter((w) => !w.startsWith("-"));
  if (["tee", "rm", "mv", "truncate", "unlink"].includes(program)) found.push(...rest);
  if (program === "cp" || program === "install") found.push(...rest.slice(-1));
  if (["sed", "gsed", "perl"].includes(program) && plain.some((w) => /^(-\w*i|--in-place)/.test(w))) found.push(...rest);
  return found;
}

function checkPowerShell(command, cwd) {
  const target = powerShellTargets(command).find(({ file, folders }) => isOwn(file) && exists(path.resolve(cwd, ...folders, file)));
  return target ? reason(path.basename(target.file)) : null;
}

function checkCommand(command, cwd) {
  let folder = cwd;
  for (const words of split(command)) {
    if (words[0] === "cd" && words[1]) folder = path.resolve(folder, words[1]);
    const target = targets(words).find((t) => isOwn(t) && exists(path.resolve(folder, t)));
    if (target) return reason(path.basename(target));
  }
  return null;
}

try {
  const input = readInput();
  if (!input?.tool_input) passThrough();
  const cwd = input.cwd || process.env.CLAUDE_PROJECT_DIR || process.cwd();
  const root = findRoot(cwd);
  if (readConfig(root).check_rules_guard === false) passThrough();
  const command = input.tool_input.command;
  const checkShell = input.tool_name === "PowerShell" ? checkPowerShell : checkCommand;
  const result = typeof command === "string" ? checkShell(command, cwd) : checkWrite(input, cwd, root);
  if (result) deny(result);
  passThrough();
} catch (error) {
  warn(`guard of the check rules skipped (${error.message})`);
  process.exit(0);
}
