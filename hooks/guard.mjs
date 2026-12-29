// Guard rules that apply to every role (every call with agent_type). The main session is
// exempt, so that the human and setup-project can still change settings.
//
// Unlike the rest of the hooks, these rules fail closed: if the input is not readable, too
// large, or the check throws an error, the role's call is denied.
// A gate that opens on an error of its own does not protect.
//
// The patterns are fixed and learn nothing. They catch the common ways, not every one.

import os from "node:os";
import path from "node:path";
import { posix } from "./common.mjs";

/** Anything longer is not checked but denied. */
export const MAX_LENGTH = 100_000;

// Files through which an agent could settle in permanently or change its own rules.
const PROTECTED = [
  { pattern: /(^|\/)\.claude\/settings[^/]*\.json$/i, what: "Claude Code settings" },
  { pattern: /(^|\/)\.claude\/(hooks|agents|commands)\//i, what: "Claude Code hooks, roles or commands" },
  { pattern: /(^|\/)\.claude\/workflow\.json$/i, what: "the workflow project file (check commands, write paths)" },
  { pattern: /(^|\/)\.mcp\.json$/i, what: "the project's MCP servers" },
  { pattern: /(^|\/)\.git\/(hooks\/|config$)/i, what: "git hooks or the git configuration" },
  { pattern: /(^|\/)\.(bashrc|bash_profile|bash_login|profile|zshrc|zprofile|zshenv|zlogin)$/i, what: "a shell startup file" },
  { pattern: /(^|\/)(windows)?powershell\/[^/]*profile\.ps1$/i, what: "a PowerShell profile" },
  { pattern: /(^|\/)\.ssh\/authorized_keys$/i, what: "the SSH keys" },
  { pattern: /(^|\/)\.config\/systemd\/user\//i, what: "a systemd service" },
  { pattern: /(^|\/)library\/launchagents\//i, what: "a macOS launch service" },
];

/** Returns the description if the path is protected, otherwise null. */
export function isProtected(file) {
  const p = posix(String(file)).replace(/^~(?=\/|$)/, posix(os.homedir()));
  const match = PROTECTED.find((entry) => entry.pattern.test(p));
  return match ? match.what : null;
}

// Code loaded from the network that goes straight into an interpreter.
const INTERPRETER = String.raw`(?:sudo\s+(?:-\S+\s+)*)?(?:sh|bash|zsh|dash|ksh|fish|python[0-9.]*|node|deno|perl|ruby|php|pwsh|powershell|iex|invoke-expression)\b`;
const NETWORK = String.raw`(?:curl|wget|iwr|irm|invoke-webrequest|invoke-restmethod|fetch)\b`;
const NETWORK_TO_INTERPRETER = [
  new RegExp(String.raw`\b${NETWORK}[^|;&\n]*\|\s*${INTERPRETER}`, "i"),
  new RegExp(String.raw`\bbase64\s+(?:-d|-D|--decode)\b[^|;&\n]*\|\s*${INTERPRETER}`, "i"),
  new RegExp(String.raw`\b(?:sh|bash|zsh|source|\.)\s+<\(\s*${NETWORK}`, "i"),
  new RegExp(String.raw`\b(?:eval|bash\s+-c|sh\s+-c)\s+["']?\$\(\s*${NETWORK}`, "i"),
  new RegExp(String.raw`\b(?:python[0-9.]*|node|perl|ruby)\s+-[a-z]*[ce][a-z]*\s+.*(?:urlopen|urllib|requests\.(?:get|post)|https?\.get|fetch\(|LWP::|open-uri)`, "i"),
  /\biex\b[^|;\n]*\b(?:iwr|irm|invoke-webrequest|invoke-restmethod|net\.webclient|downloadstring)\b/i,
  /\b(?:downloadstring|downloadfile)\b[^|;\n]*\|\s*iex\b/i,
];

// Commands that set something up permanently.
const PERMANENT = [
  { pattern: /\bcrontab\b(?![^|;&\n]*\s-l\b)/i, what: "a schedule (crontab)" },
  { pattern: /\bschtasks(?:\.exe)?\s+\/create\b/i, what: "a Windows scheduled task" },
  { pattern: /\bregister-scheduledtask\b/i, what: "a Windows scheduled task" },
  { pattern: /\bsystemctl\s+--user\s+(?:enable|link)\b/i, what: "a systemd service" },
  { pattern: /\blaunchctl\s+(?:load|bootstrap)\b/i, what: "a macOS launch service" },
  { pattern: /\breg(?:\.exe)?\s+add\b[^|;&\n]*[\\/]run\b/i, what: "a Windows autostart entry" },
];

// Signs that a command writes to a file.
const WRITES = [
  />{1,2}\s*["']?[^\s&|;]/, // redirect into a file (2>&1 and >&2 do not count)
  /\btee\b/,
  /\bsed\s+(?:-[a-z]*i|--in-place)/i,
  /\b(?:cp|mv|ln|install|truncate|touch|chmod|chown|rm|dd|rsync)\b/,
  /\b(?:set-content|add-content|out-file|new-item|copy-item|move-item|remove-item)\b/i,
  /\bperl\s+-[a-z]*i/i,
];

// In PowerShell also its aliases and .NET. Not for Bash, where "copy" or "move" is just a word.
const WRITES_POWERSHELL = [
  /\b(?:clear-content|rename-item|tee-object)\b/i,
  /(?:^|[\s;|&({])(?:sc|ac|clc|ni|ri|rni|ren|cpi|copy|mi|move|del|erase|rd|rmdir)\s/i,
  /::(?:WriteAll|AppendAll|Delete|Move|Copy|Create)/i,
];

// "git config" with a write option or key and value.
const GIT_CONFIG = /\bgit(?:\.exe)?(?:\s+-[Cc]\s+(?:"[^"]*"|'[^']*'|\S+))*\s+config\b([^|;&\n]*)/i;
const GIT_CONFIG_READ = /\s(?:--get|--get-all|--get-regexp|--list|-l|--show-origin|--name-only)\b/;
const GIT_CONFIG_WRITE = /\s(?:--add|--unset|--unset-all|--replace-all|--rename-section|--remove-section|--edit|-e)\b/;

function gitConfigWrites(command) {
  const match = command.match(GIT_CONFIG);
  if (!match) return false;
  const rest = ` ${match[1]}`;
  if (GIT_CONFIG_WRITE.test(rest)) return true;
  if (GIT_CONFIG_READ.test(rest)) return false;
  const args = rest.trim().split(/\s+/).filter((part) => part && !part.startsWith("-"));
  return args.length >= 2;
}

/**
 * Checks a role's shell command. Returns the reason for denial or null.
 * Throws no error to the outside; the caller treats exceptions as denial.
 */
export function checkCommand(command, powerShell = false) {
  if (command.length > MAX_LENGTH) {
    return `At ${command.length} characters the command is too long to check. Roles do not run it.`;
  }
  // Resolve line continuations, so that a pattern cannot escape across a line break.
  // In PowerShell the line continues after "`", and "\\" separates folders.
  const b = powerShell ? command.replace(/`\r?\n/g, " ").replaceAll("\\", "/") : command.replace(/\\\r?\n/g, " ");
  if (NETWORK_TO_INTERPRETER.some((pattern) => pattern.test(b))) {
    return "Code loaded from the network is not run directly. Download the file, read it and name it to the team lead.";
  }
  const permanent = PERMANENT.find((entry) => entry.pattern.test(b));
  if (permanent) {
    return `Roles do not set anything up permanently (here ${permanent.what}). The human decides that.`;
  }
  if (gitConfigWrites(b)) {
    return "Roles do not change the git configuration (for example core.hooksPath). Reading with --get or --list is allowed.";
  }
  if (WRITES.some((pattern) => pattern.test(b)) || (powerShell && WRITES_POWERSHELL.some((pattern) => pattern.test(b)))) {
    for (const word of b.split(/[\s"'`;|&()<>=]+/)) {
      const what = word && isProtected(word);
      if (what) return `Roles do not change ${what}, not through the shell either. If a change is needed, report it to the team lead.`;
    }
  }
  return null;
}

/** Checks a role's write target (absolute or relative path). */
export function checkTarget(file) {
  const what = isProtected(path.resolve(file));
  return what ? `Roles do not change ${what}. If a change is needed, report it to the team lead.` : null;
}
