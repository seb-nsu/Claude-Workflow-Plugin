// Schutzregeln, die für jede Rolle gelten (jeden Aufruf mit agent_type). Die Hauptsitzung ist
// ausgenommen, damit der Mensch und projekt-einrichten Einstellungen weiter ändern können.
//
// Anders als der Rest der Hooks versagen diese Regeln geschlossen: Ist die Eingabe nicht
// lesbar, zu groß oder wirft die Prüfung einen Fehler, wird der Aufruf einer Rolle abgelehnt.
// Ein Tor, das bei einem eigenen Fehler öffnet, schützt nicht.
//
// Die Muster sind fest und lernen nichts. Sie fangen die häufigen Wege ab, nicht jeden.

import os from "node:os";
import path from "node:path";
import { posix } from "./gemeinsam.mjs";

/** Größer als das wird nicht geprüft, sondern abgelehnt. */
export const HOECHSTLAENGE = 100_000;

// Dateien, über die sich ein Agent dauerhaft festsetzen oder die eigenen Regeln ändern kann.
const GESCHUETZT = [
  { muster: /(^|\/)\.claude\/settings[^/]*\.json$/i, was: "Einstellungen von Claude Code" },
  { muster: /(^|\/)\.claude\/(hooks|agents|commands)\//i, was: "Hooks, Rollen oder Befehle von Claude Code" },
  { muster: /(^|\/)\.claude\/workflow\.json$/i, was: "die Projektdatei des Workflows (Prüfbefehle, Schreibpfade)" },
  { muster: /(^|\/)\.mcp\.json$/i, was: "die MCP-Server des Projekts" },
  { muster: /(^|\/)\.git\/(hooks\/|config$)/i, was: "Git-Hooks oder die Git-Konfiguration" },
  { muster: /(^|\/)\.(bashrc|bash_profile|bash_login|profile|zshrc|zprofile|zshenv|zlogin)$/i, was: "eine Startdatei der Shell" },
  { muster: /(^|\/)(windows)?powershell\/[^/]*profile\.ps1$/i, was: "ein PowerShell-Profil" },
  { muster: /(^|\/)\.ssh\/authorized_keys$/i, was: "die SSH-Schlüssel" },
  { muster: /(^|\/)\.config\/systemd\/user\//i, was: "einen systemd-Dienst" },
  { muster: /(^|\/)library\/launchagents\//i, was: "einen Startdienst von macOS" },
];

/** Gibt die Beschreibung zurück, wenn der Pfad geschützt ist, sonst null. */
export function geschuetzt(pfad) {
  const p = posix(String(pfad)).replace(/^~(?=\/|$)/, posix(os.homedir()));
  const treffer = GESCHUETZT.find((eintrag) => eintrag.muster.test(p));
  return treffer ? treffer.was : null;
}

// Aus dem Netz geladener Code, der direkt in einen Interpreter geht.
const INTERPRETER = String.raw`(?:sudo\s+(?:-\S+\s+)*)?(?:sh|bash|zsh|dash|ksh|fish|python[0-9.]*|node|deno|perl|ruby|php|pwsh|powershell|iex|invoke-expression)\b`;
const NETZ = String.raw`(?:curl|wget|iwr|irm|invoke-webrequest|invoke-restmethod|fetch)\b`;
const NETZ_IN_INTERPRETER = [
  new RegExp(String.raw`\b${NETZ}[^|;&\n]*\|\s*${INTERPRETER}`, "i"),
  new RegExp(String.raw`\bbase64\s+(?:-d|-D|--decode)\b[^|;&\n]*\|\s*${INTERPRETER}`, "i"),
  new RegExp(String.raw`\b(?:sh|bash|zsh|source|\.)\s+<\(\s*${NETZ}`, "i"),
  new RegExp(String.raw`\b(?:eval|bash\s+-c|sh\s+-c)\s+["']?\$\(\s*${NETZ}`, "i"),
  new RegExp(String.raw`\b(?:python[0-9.]*|node|perl|ruby)\s+-[a-z]*[ce][a-z]*\s+.*(?:urlopen|urllib|requests\.(?:get|post)|https?\.get|fetch\(|LWP::|open-uri)`, "i"),
  /\biex\b[^|;\n]*\b(?:iwr|irm|invoke-webrequest|invoke-restmethod|net\.webclient|downloadstring)\b/i,
  /\b(?:downloadstring|downloadfile)\b[^|;\n]*\|\s*iex\b/i,
];

// Befehle, die etwas dauerhaft einrichten.
const DAUERHAFT = [
  { muster: /\bcrontab\b(?![^|;&\n]*\s-l\b)/i, was: "einen Zeitplan (crontab)" },
  { muster: /\bschtasks(?:\.exe)?\s+\/create\b/i, was: "eine geplante Aufgabe von Windows" },
  { muster: /\bregister-scheduledtask\b/i, was: "eine geplante Aufgabe von Windows" },
  { muster: /\bsystemctl\s+--user\s+(?:enable|link)\b/i, was: "einen systemd-Dienst" },
  { muster: /\blaunchctl\s+(?:load|bootstrap)\b/i, was: "einen Startdienst von macOS" },
  { muster: /\breg(?:\.exe)?\s+add\b[^|;&\n]*\\run\b/i, was: "einen Autostart-Eintrag von Windows" },
];

// Anzeichen, dass ein Befehl in eine Datei schreibt.
const SCHREIBT = [
  />{1,2}\s*["']?[^\s&|;]/, // Umleitung in eine Datei (2>&1 und >&2 zählen nicht)
  /\btee\b/,
  /\bsed\s+(?:-[a-z]*i|--in-place)/i,
  /\b(?:cp|mv|ln|install|truncate|touch|chmod|chown|rm|dd|rsync)\b/,
  /\b(?:set-content|add-content|out-file|new-item|copy-item|move-item|remove-item)\b/i,
  /\bperl\s+-[a-z]*i/i,
];

// "git config" mit Schreiboption oder Schlüssel und Wert.
const GIT_CONFIG = /\bgit(?:\s+-[Cc]\s+(?:"[^"]*"|'[^']*'|\S+))*\s+config\b([^|;&\n]*)/i;
const GIT_CONFIG_LESEN = /\s(?:--get|--get-all|--get-regexp|--list|-l|--show-origin|--name-only)\b/;
const GIT_CONFIG_SCHREIBEN = /\s(?:--add|--unset|--unset-all|--replace-all|--rename-section|--remove-section|--edit|-e)\b/;

function gitConfigSchreibt(befehl) {
  const treffer = befehl.match(GIT_CONFIG);
  if (!treffer) return false;
  const rest = ` ${treffer[1]}`;
  if (GIT_CONFIG_SCHREIBEN.test(rest)) return true;
  if (GIT_CONFIG_LESEN.test(rest)) return false;
  const argumente = rest.trim().split(/\s+/).filter((teil) => teil && !teil.startsWith("-"));
  return argumente.length >= 2;
}

/**
 * Prüft einen Shell-Befehl einer Rolle. Gibt den Ablehnungsgrund zurück oder null.
 * Wirft keinen Fehler nach außen; der Aufrufer behandelt Ausnahmen als Ablehnung.
 */
export function befehlPruefen(befehl) {
  if (befehl.length > HOECHSTLAENGE) {
    return `Der Befehl ist mit ${befehl.length} Zeichen zu lang, um ihn zu prüfen. Rollen führen ihn nicht aus.`;
  }
  // Zeilenfortsetzungen auflösen, damit ein Muster nicht über einen Umbruch entkommt.
  const b = befehl.replace(/\\\r?\n/g, " ");
  if (NETZ_IN_INTERPRETER.some((muster) => muster.test(b))) {
    return "Aus dem Netz geladener Code wird nicht direkt ausgeführt. Lade die Datei, lies sie und nenne sie der Teamleitung.";
  }
  const dauerhaft = DAUERHAFT.find((eintrag) => eintrag.muster.test(b));
  if (dauerhaft) {
    return `Rollen richten nichts dauerhaft ein (hier ${dauerhaft.was}). Das entscheidet der Mensch.`;
  }
  if (gitConfigSchreibt(b)) {
    return "Rollen ändern die Git-Konfiguration nicht (zum Beispiel core.hooksPath). Lesen mit --get oder --list ist erlaubt.";
  }
  if (SCHREIBT.some((muster) => muster.test(b))) {
    for (const wort of b.split(/[\s"'`;|&()<>=]+/)) {
      const was = wort && geschuetzt(wort);
      if (was) return `Rollen ändern ${was} nicht, auch nicht über die Shell. Braucht es eine Änderung, melde sie der Teamleitung.`;
    }
  }
  return null;
}

/** Prüft ein Schreibziel einer Rolle (absoluter oder relativer Pfad). */
export function zielPruefen(datei) {
  const was = geschuetzt(path.resolve(datei));
  return was ? `Rollen ändern ${was} nicht. Braucht es eine Änderung, melde sie der Teamleitung.` : null;
}
