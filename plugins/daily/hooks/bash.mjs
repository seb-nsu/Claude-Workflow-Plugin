// Reads a Bash command line, for check-rules.mjs and bypassed-checks.mjs. No complete parser.
// PowerShell: powershell.mjs.

/** Split a command line into simple commands; redirections are in it as a word of their own, ">". */
export function splitBash(command) {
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
