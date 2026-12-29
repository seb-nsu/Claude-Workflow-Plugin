// Which files does a PowerShell command write, move or delete? For check-rules.mjs.
//
// On Windows, Claude Code runs commands with the tool "PowerShell" instead of "Bash"; the command
// is in tool_input.command there too. Different from Bash: "\" belongs to the path, the escape
// character is "`", names of commands and parameters ignore case, a comma separates values.
// Recognised are the usual cmdlets with their aliases, the programs that also exist in Bash
// (sed -i, git rm) and [IO.File]::WriteAllText. No complete parser.

// First path = the file that is written.
const WRITES = new Set(["set-content", "sc", "add-content", "ac", "clear-content", "clc", "out-file", "tee-object", "tee",
  "new-item", "ni"]);
// Every path is changed or gone afterwards.
const REMOVES = new Set(["remove-item", "ri", "rm", "del", "erase", "rd", "rmdir", "move-item", "mi", "mv", "move",
  "rename-item", "rni", "ren", "truncate", "unlink"]);
// Last path = the target.
const COPIES = new Set(["copy-item", "cpi", "cp", "copy"]);
const CHANGE_FOLDER = new Set(["cd", "chdir", "sl", "set-location", "pushd", "push-location"]);
const PATH_PARAMETER = /^-(?:path|literalpath|lp|pspath|filepath)$/i;
// Parameters whose value is not a path to the target.
const OTHER_VALUE = /^-(?:value|encoding|inputobject|itemtype|type|name|newname|filter|include|exclude|delimiter|stream|width|credential|variable|erroraction|ea)$/i;

/** Simple commands as lists of words; a redirection is a word of its own, ">". */
export function splitPowerShell(command) {
  const text = command.replace(/@(["'])[ \t]*\r?\n[\s\S]*?\r?\n\1@/g, "''"); // here-strings are content
  const commands = [[]];
  let word = null;
  let quote = "";
  const endWord = () => {
    if (word !== null) commands.at(-1).push(word);
    word = null;
  };
  for (let i = 0; i < text.length; i++) {
    const c = text[i];
    if (c === "`" && quote !== "'" && i + 1 < text.length) {
      i += text[i + 1] === "\r" ? 2 : 1;
      if (text[i] !== "\n") word = (word ?? "") + text[i];
    } else if (quote) {
      if (c === quote) quote = "";
      else word += c;
    } else if (c === "'" || c === '"') {
      quote = c;
      word ??= "";
    } else if (c === ">") {
      endWord();
      if (text[i + 1] === ">") i += 1;
      commands.at(-1).push(">");
    } else if (/[;|&\n(){}]/.test(c)) {
      endWord();
      commands.push([]);
    } else if (/[\s,]/.test(c)) {
      endWord();
    } else {
      word = (word ?? "") + c;
    }
  }
  endWord();
  return commands.filter((words) => words.length);
}

function targets(words) {
  const found = words.filter((_, i) => words[i - 1] === ">");
  const plain = words.filter((w, i) => w !== ">" && words[i - 1] !== ">");
  if (/^\$[\w:]+$/.test(plain[0] || "") && /^[-+]?=$/.test(plain[1] || "")) plain.splice(0, 2);
  if (/^git(\.exe)?$/i.test(plain[0] || "")) plain.shift();
  const program = (plain[0] || "").split(/[\\/]/).pop().toLowerCase().replace(/\.exe$/, "");

  const named = [];
  const free = [];
  const destination = [];
  for (let i = 1; i < plain.length; i++) {
    const [, parameter, attached] = plain[i].match(/^(-[a-z]+):(.+)$/i) || [null, plain[i], null];
    if (/^-dest/i.test(parameter)) destination.push(attached ?? plain[++i] ?? "");
    else if (PATH_PARAMETER.test(parameter)) named.push(attached ?? plain[++i] ?? "");
    else if (OTHER_VALUE.test(parameter)) i += attached === null ? 1 : 0;
    else if (!parameter.startsWith("-")) free.push(plain[i]);
  }
  if (WRITES.has(program)) found.push(...(named.length ? named : free.slice(0, 1)));
  if (REMOVES.has(program)) found.push(...named, ...free, ...destination);
  if (COPIES.has(program)) found.push(destination[0] ?? free.at(-1));
  if (["sed", "gsed", "perl"].includes(program) && plain.some((w) => /^(-\w*i|--in-place)/.test(w))) found.push(...free);
  return { found: found.filter(Boolean), folder: CHANGE_FOLDER.has(program) ? named[0] ?? free[0] : null };
}

/** [{file, folders}]: files written, moved or deleted, each with the folders changed into before. */
export function powerShellTargets(command) {
  const result = [];
  const folders = [];
  for (const words of splitPowerShell(command)) {
    const { found, folder } = targets(words.map((w) => w.replaceAll("\\", "/")));
    result.push(...found.map((file) => ({ file, folders: [...folders] })));
    if (folder) folders.push(folder);
  }
  for (const match of command.matchAll(/::(?:WriteAll|AppendAll|Delete)\w*\(\s*(["'])(.+?)\1/gi)) {
    result.push({ file: match[2].replaceAll("\\", "/"), folders: [...folders] });
  }
  return result;
}
