// PreToolUse hook for Bash and PowerShell: before every "git commit" it searches the change for
// new places that get around a check and reports them. It stops nothing: Claude gets file, line
// and kind and has to name a reason for each place; the human sees one line.
//
// What counts, only in lines the commit adds or removes:
// - silenced checkers: noqa, type: ignore, eslint-disable, ts-ignore and their variants,
//   exclusions from coverage (pragma: no cover, istanbul ignore),
// - skipped tests, and .only, which silently skips all the others,
// - deleted tests,
// - a coverage threshold that falls or disappears.
// Moved lines, a changed line that keeps its marker and renamed tests are not new.
// Tests: Python, JavaScript/TypeScript, Go, Rust, Java and Kotlin. Patterns, no parser.
//
// The hook runs before the command. "git add", "git rm" and "git commit -a" in the same command
// are taken into account; files that another part of the same command only changes are not.
// Merges are skipped: their lines are not new.
//
// Turn off per project: "bypass_hint": false in .claude/workflow.json.
//
// Idea: addyosmani/agent-skills, constraint-driven-development (MIT), see
// sources/other-sources.md. Own code.

import { spawnSync } from "node:child_process";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { splitBash } from "./bash.mjs";
import { COMMIT } from "./commit-check.mjs";
import { findRoot, passThrough, readConfig, readInput, warn } from "./common.mjs";
import { splitPowerShell } from "./powershell.mjs";

const LIMIT = 20;
const MAX_FILE = 1024 * 1024;
const FOREIGN = /(^|\/)(node_modules|vendor|third_party|dist)\/|\.min\.\w+$/;
const TEST_FILE = /(^|\/)(tests?|__tests__|specs?|e2e|cypress)\/|(^|\/)(test_|conftest)[^/]*$|[._-](test|spec|cy|e2e)\.\w+$|(Tests?|IT|Spec)\.(java|kt)$/;

// --- What gets around a check ----------------------------------------------------------------

const JS_TEST = String.raw`(?:it|test|describe|context|suite)`;
const LANGUAGES = [
  {
    files: /\.pyi?$/,
    comment: /"(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*'|(#.*)$/g,
    silenced: [
      /#\s*(?:(?:ruff|flake8)\s*:\s*)?noqa\b(?:\s*:\s*[A-Z]+\d+(?:[,\s]+[A-Z]+\d+)*)?/i,
      /#\s*(?:type|mypy|pyright|ty)\s*:\s*ignore(?:-errors)?\b(?:\[[\w\s,-]*\])?/,
      /#\s*pragma:\s*no cover\b/i,
    ],
    skipped: /\bpytest\.mark\.(?:skip|skipif|xfail)\b|\bpytest\.(?:skip|xfail)\s*\(|@(?:unittest\.)?skip(?:If|Unless)?\b|@(?:unittest\.)?expectedFailure\b|\.skipTest\s*\(|\bSkipTest\b/,
    test: /^\s*(?:async\s+)?def\s+(test\w*)\s*\(/,
  },
  {
    files: /\.(?:[cm]?[jt]sx?|vue|svelte)$/,
    comment: /"(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*'|`(?:\\.|[^`\\])*`|((?:\/\/|\/\*|<!--).*)$/g,
    // The tools only read a marker at the start of a comment.
    silenced: [
      /^(?:\/{2,}|\/\*+|<!--)\s*eslint-disable(?:-next-line|-line)?\b(?:\s+[\w@][\w@/-]*(?:\s*,\s*[\w@][\w@/-]*)*)?/,
      /^(?:\/{2,}|\/\*+)\s*@ts-(?:ignore|expect-error|nocheck)\b/,
      /^(?:\/{2,}|\/\*+)\s*(?:(?:istanbul|c8|v8)\s+ignore\b(?:\s+(?:next|if|else|file|start))?|node:coverage\s+(?:ignore next|disable)\b)/,
    ],
    skipped: new RegExp(String.raw`(?<![.\w])(?:${JS_TEST}(?:\.\w+)*\.(?:skip|skipIf|todo|fixme|only)\b|x${JS_TEST}\s*\(|f(?:it|describe)\s*\()|\bskip\s*:\s*(?:true\b|"")`),
    test: /(?<![.\w])(?:[xf]?it|x?test)(?:\.\w+)*\s*\(\s*(["'`])(.+?)\1/,
  },
  { files: /_test\.go$/, skipped: /\b[tb]\.Skip(?:f|Now)?\s*\(/, test: /^func\s+(Test\w+)\s*\(/ },
  { files: /\.rs$/, everywhere: true, skipped: /#\[ignore\b/, test: /^\s*(#\[(?:\w+::)?test\b)/ },
  { files: /\.(?:java|kt)$/, skipped: /@(?:Disabled|Ignore)\b/, test: /^\s*(@(?:Parameterized)?Test)\b/ },
];
const OTHER_COMMENT = /"(?:\\.|[^"\\])*"|(\/\/.*)$/g;

/** Line without the content of strings, split into code and comment. */
function parts(text, pattern) {
  let comment = "";
  const code = text.replace(pattern, (whole, tail) => {
    if (typeof tail !== "string") return '""';
    comment = tail;
    return "";
  });
  return { code, comment };
}

const tidy = (text) => text.replace(/^(?:#(?=\s*\w)|\/{2,}|\/\*+|<!--)\s*/, "").replace(/\s+/g, " ").trim().slice(0, 60);

/** [{kind, marker}] of one line. */
function bypasses(file, text) {
  const language = LANGUAGES.find((l) => l.files.test(file));
  if (!language) return [];
  const { code, comment } = parts(text, language.comment || OTHER_COMMENT);
  const found = [];
  for (const pattern of language.silenced || []) {
    const match = comment.match(pattern);
    if (match) found.push({ kind: "check silenced", marker: tidy(match[0]) });
  }
  if (language.everywhere || TEST_FILE.test(file)) {
    const match = code.match(language.skipped);
    if (match) found.push({ kind: /\.only$|^f/.test(match[0]) ? "all other tests skipped" : "test skipped", marker: tidy(match[0]) });
  }
  return found;
}

function testName(file, text) {
  const language = LANGUAGES.find((l) => l.files.test(file));
  if (!language || !(language.everywhere || TEST_FILE.test(file))) return null;
  const match = text.match(language.test);
  return match ? tidy(match.at(-1).replace(/[\x00-\x1f]/g, " ")) : null;
}

const NUMBER = String.raw`(-?\d+(?:\.\d+)?)`;
const THRESHOLDS = [
  { files: /^(?!.*\.(?:md|rst|txt)$)/, pattern: new RegExp(String.raw`\b(fail[_-]under)["']?\s*[:=\s]\s*["']?${NUMBER}`, "g") },
  {
    files: /(^|\/)(package\.json|\.?(nyc|c8)(rc|\.config)[\w.]*|(jest|vitest|vite|karma)[\w.-]*\.([cm]?[jt]s|json))$/,
    pattern: new RegExp(String.raw`\b(lines|branches|functions|statements)["']?\s*[:=\s]\s*${NUMBER}`, "g"),
  },
  { files: /(^|\/)\.?codecov\.ya?ml$/, pattern: new RegExp(String.raw`\b(target)\s*:\s*${NUMBER}`, "g") },
];

/** [{key, value}] of the coverage thresholds in one line. */
function thresholds(file, text) {
  if (TEST_FILE.test(file) || /^\s*(#|\/\/|;)/.test(text)) return [];
  return THRESHOLDS.filter((t) => t.files.test(file))
    .flatMap((t) => [...text.matchAll(t.pattern)].map((m) => ({ key: m[1].replace("-", "_"), value: Number(m[2]) })));
}

// --- What the commit contains -------------------------------------------------------------------

function git(folder, ...args) {
  const run = spawnSync("git", ["--no-optional-locks", "-c", "core.quotepath=off", ...args], {
    cwd: folder, encoding: "utf8", timeout: 8000, maxBuffer: 64 * 1024 * 1024, windowsHide: true,
  });
  if (run.error) throw run.error;
  return run.status === 0 ? run.stdout : null;
}

const list = (text) => (text || "").split("\0").filter(Boolean);

/** Unified diff without context -> Map file -> {file, deleted, hunks: [{removed, added}]}. */
function readDiff(text) {
  const files = new Map();
  let entry = null;
  let hunk = null;
  let oldLine = 0;
  let newLine = 0;
  const name = (line) => line.slice(4).replace(/\t$/, "").replace(/^"(.*)"$/, "$1").replace(/^[ab]\//, "");
  for (const line of text.split("\n")) {
    if (line.startsWith("diff ")) {
      entry = { file: "", deleted: false, hunks: [] };
      hunk = null;
    } else if (line.startsWith("@@")) {
      const match = line.match(/^@@ -(\d+)(?:,\d+)? \+(\d+)/);
      [oldLine, newLine] = [Number(match[1]), Number(match[2])];
      hunk = { removed: [], added: [] };
      entry.hunks.push(hunk);
    } else if (!hunk) {
      if (line.startsWith("--- ")) entry.file = name(line);
      if (line.startsWith("+++ ")) {
        if (line === "+++ /dev/null") entry.deleted = true;
        else entry.file = name(line);
        files.set(entry.file, entry);
      }
    } else if (line.startsWith("+")) hunk.added.push({ line: newLine++, text: line.slice(1) });
    else if (line.startsWith("-")) hunk.removed.push({ line: oldLine++, text: line.slice(1) });
  }
  return files;
}

/** A file that git does not know yet, or that "git rm" in the same command deletes. */
function wholeFile(root, file, deleted) {
  const full = path.join(root, file);
  const stat = fs.lstatSync(full, { throwIfNoEntry: false });
  if (!stat?.isFile() || stat.size > MAX_FILE) return null;
  const lines = fs.readFileSync(full, "utf8").split("\n").map((text, i) => ({ line: i + 1, text }));
  return { file, deleted, hunks: [deleted ? { removed: lines, added: [] } : { removed: [], added: lines }] };
}

function goTo(folder, target) {
  let to = target.replace(/^~(?=$|\/)/, () => os.homedir());
  if (process.platform === "win32") to = to.replace(/^\/([a-z])(?=\/|$)/i, "$1:"); // Git Bash: /c/folder
  return path.resolve(folder, to);
}

// Options of "git commit" whose value is the next word.
const COMMIT_VALUE = /^(?:-[^-mFCct]*[mFCct]|--(?:message|file|author|date|template|reuse-message|reedit-message|fixup|squash|trailer|cleanup|pathspec-from-file))$/;

/** Folder of the commit and what the same command stages before it: [{folder, how, paths}]. */
function readCommand(command, powerShell, cwd) {
  const steps = [];
  let folder = cwd;
  let commitFolder = null;
  const commands = powerShell
    ? splitPowerShell(command).map((words) => words.map((w) => w.replaceAll("\\", "/")))
    : splitBash(command);
  for (const all of commands) {
    const words = all.filter((w, i) => w !== ">" && all[i - 1] !== ">" && !(all[i + 1] === ">" && /^[\d*]$/.test(w)));
    while (/^(\w+=.*|sudo|command|env|rtk)$/.test(words[0] || "")) words.shift();
    if (/^(cd|sl|chdir|pushd|set-location|push-location)$/i.test(words[0] || "")) {
      const target = words.slice(1).find((w) => !w.startsWith("-"));
      if (target) folder = goTo(folder, target);
      continue;
    }
    if (!/^(.*\/)?git(\.exe)?$/i.test(words[0] || "")) continue;
    let here = folder;
    let i = 1;
    for (; words[i] === "-C" || words[i] === "-c"; i += 2) if (words[i] === "-C") here = goTo(here, words[i + 1] || ".");
    const paths = [];
    const options = [];
    for (let j = i + 1; j < words.length; j++) {
      if (words[j] === "--") {
        paths.push(...words.slice(j + 1));
        break;
      }
      if (!words[j].startsWith("-")) paths.push(words[j]);
      else {
        options.push(words[j]);
        if (words[i] === "commit" && COMMIT_VALUE.test(words[j])) j += 1;
      }
    }
    const has = (pattern) => options.some((o) => pattern.test(o));
    if (words[i] === "commit") {
      commitFolder ??= here;
      if (has(/^(-[^-mFCct]*a|--all$)/)) steps.push({ folder: here, how: "tracked", paths: [":/"] });
      else if (paths.length) steps.push({ folder: here, how: "tracked", paths });
    } else if (words[i] === "add" || words[i] === "stage") {
      const how = has(/^(-u|--update)$/) ? "tracked" : "all";
      if (paths.length) steps.push({ folder: here, how, paths });
      else if (has(/^(-[uA]+|--all|--update)$/)) steps.push({ folder: here, how, paths: [":/"] });
    } else if (words[i] === "rm" && paths.length) steps.push({ folder: here, how: "remove", paths });
  }
  return { folder: commitFolder ?? folder, steps };
}

function changes(root, steps) {
  const DIFF = ["diff", "--no-ext-diff", "--no-textconv", "--no-color", "-U0", "--inter-hunk-context=0", "-M",
    "--src-prefix=a/", "--dst-prefix=b/"];
  const staged = git(root, ...DIFF, "--cached");
  if (staged === null) throw new Error("git diff failed");
  const files = readDiff(staged);
  const hasHead = git(root, "rev-parse", "--verify", "-q", "HEAD") !== null;
  for (const { folder, how, paths } of steps) {
    if (findRoot(folder) !== root) continue;
    if (how === "remove") {
      for (const file of list(git(folder, "ls-files", "-z", "--full-name", "--", ...paths))) {
        const entry = wholeFile(root, file, true);
        if (entry) files.set(file, entry);
      }
      continue;
    }
    // The state of the working tree replaces the staged state of the same file.
    if (hasHead) for (const [file, entry] of readDiff(git(folder, ...DIFF, "HEAD", "--", ...paths) || "")) files.set(file, entry);
    if (how !== "all") continue;
    for (const file of list(git(folder, "ls-files", "-z", "--others", "--exclude-standard", "--full-name", "--", ...paths))) {
      if (!LANGUAGES.some((l) => l.files.test(file)) || FOREIGN.test(file)) continue;
      const entry = wholeFile(root, file, false);
      if (entry) files.set(file, entry);
    }
  }
  return [...files.values()].filter(({ file }) => !FOREIGN.test(file));
}

// --- Compare --------------------------------------------------------------------------------------

/**
 * Items of "from" without a counterpart in "to": first in the same hunk (changed line, renamed
 * test), then in the whole change (moved line). Counterparts have the same key, every one counts
 * once. "anywhere" null: only the same hunk. Looked up by key, so that large changes stay fast.
 */
function unmatched(from, to, sameHunk, anywhere, fits = () => true) {
  let left = to;
  let open = from;
  const round = (group, key) => {
    const groups = new Map();
    const of = (item) => {
      const first = groups.get(group(item)) || new Map();
      groups.set(group(item), first);
      if (!first.has(key(item))) first.set(key(item), []);
      return first.get(key(item));
    };
    for (const item of left) of(item).push(item);
    const used = new Set();
    open = open.filter((item) => {
      const candidates = of(item);
      const at = candidates.findIndex((other) => fits(item, other));
      if (at >= 0) used.add(candidates.splice(at, 1)[0]);
      return at < 0;
    });
    left = left.filter((item) => !used.has(item));
  };
  round((item) => item.hunk, sameHunk);
  if (anywhere) round(() => "", anywhere);
  return open;
}

function findings(files) {
  const collect = (side, read) => files.flatMap((entry) => entry.hunks.flatMap((hunk) => hunk[side].flatMap(
    ({ line, text }) => read(entry.file, text).map((item) => ({ ...item, entry, file: entry.file, hunk, line, text: text.trim() })))));
  const both = (read) => [collect("removed", read), collect("added", read)];
  const found = [];

  const [bypassBefore, bypassAfter] = both(bypasses);
  for (const { file, line, kind, marker } of unmatched(bypassAfter, bypassBefore,
    (item) => item.marker, (item) => item.text)) {
    found.push({ file, line, text: `${kind} (${marker})` });
  }

  const [testsBefore, testsAfter] = both((file, text) => {
    const name = testName(file, text);
    return name === null ? [] : [{ name }];
  });
  // Same names first, so that a renamed neighbour does not use up the counterpart of a kept test.
  const same = (item) => item.name;
  const gone = unmatched(testsBefore, testsAfter, same, same);
  const fresh = unmatched(testsAfter, testsBefore, same, same);
  const deletedFiles = new Map();
  for (const { entry, file, line, name } of unmatched(gone, fresh, () => "", null)) {
    if (entry.deleted) deletedFiles.set(file, (deletedFiles.get(file) || 0) + 1);
    else found.push({ file, line, text: `test deleted (${name}; line before the change)` });
  }
  for (const [file, count] of deletedFiles) found.push({ file, line: 0, text: `test file deleted (${count} ${count === 1 ? "test" : "tests"})` });

  const [limitsBefore, limitsAfter] = both(thresholds);
  const lowered = new Set();
  for (const before of unmatched(limitsBefore, limitsAfter,
    (item) => item.key, (item) => item.key, (a, b) => b.value >= a.value)) {
    const after = limitsAfter.find((b) => b.file === before.file && b.key === before.key && b.value < before.value && !lowered.has(b));
    if (after) lowered.add(after);
    found.push(after
      ? { file: after.file, line: after.line, text: `coverage threshold lowered (${before.key} ${before.value} -> ${after.value})` }
      : { file: before.file, line: before.line, text: `coverage threshold removed (${before.key} ${before.value}; line before the change)` });
  }
  return found.sort((a, b) => (a.file < b.file ? -1 : a.file > b.file ? 1 : a.line - b.line));
}

function report(found) {
  const place = ({ file, line, text }) => `${file}${line ? `:${line}` : ""} ${text}`;
  const lines = found.slice(0, LIMIT).map((f) => `- ${place(f)}`);
  if (found.length > LIMIT) lines.push(`- and ${found.length - LIMIT} more; look at the diff for them`);
  const count = `${found.length} new ${found.length === 1 ? "place gets" : "places get"} around checks`;
  process.stdout.write(JSON.stringify({
    systemMessage: `daily: ${count} in this commit: ${place(found[0])}${found.length > 1 ? ` and ${found.length - 1} more` : ""}`,
    hookSpecificOutput: {
      hookEventName: "PreToolUse",
      additionalContext: `Report from daily: ${count} in this commit. The commit is not stopped.\n${lines.join("\n")}\n`
        + "In your next answer to the human, name for each place the file, the line and the reason why it is needed. "
        + "If there is no good reason, remove it, fix the cause and commit that. If a place is a false hit, say so.",
    },
  }));
}

try {
  const input = readInput();
  const command = input?.tool_input?.command;
  if (typeof command !== "string" || !COMMIT.test(command)) passThrough();
  const cwd = input.cwd || process.env.CLAUDE_PROJECT_DIR || process.cwd();
  const { folder, steps } = readCommand(command, input.tool_name === "PowerShell", cwd);
  const root = fs.existsSync(folder) ? findRoot(folder) : null;
  if (!root || readConfig(root).bypass_hint === false) passThrough();
  if (git(root, "rev-parse", "--verify", "-q", "MERGE_HEAD") !== null) passThrough();
  const found = findings(changes(root, steps));
  if (found.length) report(found);
  process.exit(0);
} catch (error) {
  warn(`report of bypassed checks skipped (${error.message})`);
  process.exit(0);
}
