// Gemeinsame Funktionen der Hooks. Nur Node-Standardbibliothek.
//
// Grundsatz: Bei einem eigenen Fehler lässt ein Hook den Aufruf durch (fail open) und
// schreibt den Grund nach stderr. Ein kaputter Hook darf keine Sitzung lahmlegen.
// Ausnahme: die Schutzregeln für Rollen in schutz.mjs und eine nicht lesbare Eingabe.
// Dort wird abgelehnt (fail closed), weil ein offenes Tor nicht schützt.

import fs from "node:fs";
import os from "node:os";
import path from "node:path";

export const PHASEN = [
  "erkundung", "konzept", "backlog", "entwicklung", "abnahme", "pilot", "review", "nachziehen",
  "design", "balancing", "produktion",
];

// Pfade, die ohne Angabe im Projekt als Tests gelten.
export const TEST_MUSTER = [
  "tests/**", "test/**", "e2e/**", "**/tests/**", "**/test/**", "**/e2e/**", "**/__tests__/**",
  "**/test_*", "**/*_test.*", "**/*.test.*", "**/*.spec.*", "test_*",
];

export function eingabeLesen() {
  try {
    return JSON.parse(fs.readFileSync(0, "utf8"));
  } catch {
    return null;
  }
}

export function erlauben() {
  process.exit(0);
}

/** Gleicher Name wie im Daily-Plugin, damit gemeinsame Hooks (rtk.mjs) in beiden laufen. */
export const durchlassen = erlauben;

export function warnen(text) {
  process.stderr.write(`workflow: ${text}\n`);
}

export const UNLESBAR = "Die Eingabe des Hooks ist nicht lesbar. Aus Sicherheitsgründen wird der Aufruf abgelehnt. "
  + "Tritt das dauerhaft auf, prüfe die Version von Claude Code und des Workflow-Plugins.";

export function ablehnen(grund) {
  process.stdout.write(JSON.stringify({
    hookSpecificOutput: {
      hookEventName: "PreToolUse",
      permissionDecision: "deny",
      permissionDecisionReason: grund,
    },
  }));
  process.exit(0);
}

export const posix = (p) => p.split(path.sep).join("/");

/** Wurzel des Checkouts: nächster Ordner aufwärts mit .git (Ordner oder Datei, also auch Worktrees). */
export function wurzelFinden(start) {
  let ordner = path.resolve(start || process.cwd());
  for (;;) {
    if (fs.existsSync(path.join(ordner, ".git"))) return ordner;
    const eltern = path.dirname(ordner);
    if (eltern === ordner) return path.resolve(process.env.CLAUDE_PROJECT_DIR || start || process.cwd());
    ordner = eltern;
  }
}

export function konfigLesen(wurzel) {
  const datei = path.join(wurzel, ".claude", "workflow.json");
  if (!fs.existsSync(datei)) return {};
  try {
    return JSON.parse(fs.readFileSync(datei, "utf8"));
  } catch (fehler) {
    process.stderr.write(`workflow: .claude/workflow.json ist kein gültiges JSON (${fehler.message}); Standardwerte gelten.\n`);
    return {};
  }
}

/** Glob mit **, * und ? in einen regulären Ausdruck übersetzen. */
export function globZuRegex(muster) {
  let quelle = "";
  const m = posix(muster).replace(/^\.\//, "");
  for (let i = 0; i < m.length; i++) {
    const z = m[i];
    if (z === "*") {
      if (m[i + 1] === "*") {
        if (m[i + 2] === "/") { quelle += "(?:.*/)?"; i += 2; } else { quelle += ".*"; i += 1; }
      } else {
        quelle += "[^/]*";
      }
    } else if (z === "?") {
      quelle += "[^/]";
    } else {
      quelle += z.replace(/[.+^${}()|[\]\\]/g, "\\$&");
    }
  }
  return new RegExp(`^${quelle}$`, process.platform === "win32" ? "i" : "");
}

export const passt = (relativ, muster) => muster.some((g) => globZuRegex(g).test(relativ));

/** Kopfzeilen einer Rollendatei lesen (einfache schluessel: wert-Zeilen). */
function kopfLesen(datei) {
  const text = fs.readFileSync(datei, "utf8");
  if (!text.startsWith("---")) return {};
  const ende = text.indexOf("\n---", 3);
  if (ende === -1) return {};
  const kopf = {};
  for (const zeile of text.slice(3, ende).split(/\r?\n/)) {
    const stelle = zeile.indexOf(":");
    if (stelle > 0) kopf[zeile.slice(0, stelle).trim()] = zeile.slice(stelle + 1).trim().replace(/^"|"$/g, "");
  }
  return kopf;
}

/**
 * Rolle zu einem agent_type finden. Rollen des Plugins heißen "workflow:<name>",
 * Rollen des Projekts liegen unter .claude/agents/. Ohne Feld "schreibrecht" gibt es
 * keine Einschränkung.
 */
export function rolleFinden(agentType, wurzel) {
  if (!agentType) return null;
  const name = String(agentType).split(":").pop();
  if (!/^[A-Za-z0-9_-]+$/.test(name)) return null;
  const orte = [];
  if (process.env.CLAUDE_PLUGIN_ROOT) {
    orte.push(path.join(process.env.CLAUDE_PLUGIN_ROOT, "agents", `${name}.md`));
    // Teil-Plugins liegen im Ordner des Workflow-Plugins unter plugins/<name>/agents/.
    const teil = String(agentType).includes(":") ? String(agentType).split(":")[0] : "";
    if (/^workflow-[a-z0-9-]+$/.test(teil)) {
      orte.push(path.join(process.env.CLAUDE_PLUGIN_ROOT, "plugins", teil, "agents", `${name}.md`));
    }
  }
  orte.push(path.join(wurzel, ".claude", "agents", `${name}.md`));
  if (process.env.CLAUDE_PROJECT_DIR) orte.push(path.join(process.env.CLAUDE_PROJECT_DIR, ".claude", "agents", `${name}.md`));
  for (const datei of orte) {
    if (fs.existsSync(datei)) {
      const kopf = kopfLesen(datei);
      if (kopf.schreibrecht) return { name, schreibrecht: kopf.schreibrecht };
    }
  }
  // Rollen aus Teil-Plugins (workflow-spiel, workflow-ki …) liegen nicht unter diesem
  // Plugin. Alle dort sind Prüfrollen; ohne gefundene Datei gilt deshalb "notizen"
  // (geschlossen statt offen).
  if (/^workflow-[a-z0-9-]+:/.test(String(agentType))) return { name, schreibrecht: "notizen" };
  return null;
}

export function notizMuster(konfig) {
  const ordner = konfig.notizordner || "docs";
  return PHASEN.map((phase) => `${ordner}/${phase}/**`);
}

export function istTemporaer(datei, eingabe) {
  const orte = [os.tmpdir(), eingabe.scratchpad_dir, "/tmp"].filter(Boolean).map((o) => path.resolve(o));
  return orte.some((ort) => datei === ort || datei.startsWith(ort + path.sep));
}

export const OFFENE_FRAGEN = /offene[-_ ]?(fragen|punkte)/i;

// Konfiguration von Tests und CI. Die Rolle mit Schreibrecht "code" ändert sie nur, wenn ihre
// Schreibpfade sie ausdrücklich nennen; sonst könnte sie ihre eigene Prüfung abschwächen.
export const PRUEFKONFIGURATION = [
  "pytest.ini", "**/pytest.ini", "tox.ini", "**/tox.ini", "setup.cfg", "**/setup.cfg", "conftest.py",
  "**/vitest.config.*", "vitest.config.*", "**/vitest.workspace.*", "vitest.workspace.*",
  "**/jest.config.*", "jest.config.*", "**/playwright.config.*", "playwright.config.*",
  "**/.mocharc*", ".mocharc*", ".github/workflows/**",
];

// Kein Platzhalter: Das Projekt hat genau diese Datei genannt.
const ausdruecklich = (relativ, muster) => (muster || []).some((m) => !/[*?]/.test(m) && passt(relativ, [m]));

/**
 * Darf die Rolle die Datei (relativ zur Wurzel, innerhalb des Projekts) ändern?
 * Gibt null zurück, wenn ja, sonst den Grund. Genutzt beim Schreiben (schreibrecht.mjs)
 * und beim Nachprüfen nach dem Ende einer Rolle (nachpruefung.mjs).
 */
export function bereichPruefen(rolle, relativ, konfig) {
  const eigene = konfig.schreibpfade || {};
  const notizen = notizMuster(konfig);
  const tests = eigene.tests || TEST_MUSTER;
  const proRolle = eigene[rolle.name];
  const istClaudeMd = /(^|\/)claude\.md$/i.test(relativ);

  let erlaubt;
  let bereich;
  switch (rolle.schreibrecht) {
    case "notizen":
      erlaubt = passt(relativ, [...notizen, ...(proRolle || eigene.notizen || [])]);
      bereich = "ihre Notizdatei und Belege unter " + notizen[0].replace(/[^/]+\/\*\*$/, "<phase>/**");
      break;
    case "tests":
      erlaubt = passt(relativ, [...tests, ...notizen, ...(proRolle || [])]) || OFFENE_FRAGEN.test(relativ);
      bereich = "Tests, Testdaten, die Notizdatei und die Liste der offenen Fragen";
      break;
    case "doku":
      erlaubt = !istClaudeMd && passt(relativ, proRolle || eigene.doku || ["docs/**", "**/*.md", "*.md", "CHANGELOG*"]);
      bereich = "Dokumentation (nicht die CLAUDE.md)";
      break;
    case "code":
      if (passt(relativ, PRUEFKONFIGURATION) && !ausdruecklich(relativ, proRolle)) {
        return (
          `Rolle ${rolle.name} ändert die Prüfkonfiguration ${relativ} nicht. Sonst könnte sie die eigene Prüfung abschwächen. `
          + "Braucht die Aufgabe diese Änderung, melde sie der Teamleitung. Ein Projekt kann die Datei unter "
          + `schreibpfade.${rolle.name} ausdrücklich freigeben.`
        );
      }
      erlaubt = !passt(relativ, tests) && !istClaudeMd
        && (proRolle ? passt(relativ, [...proRolle, ...notizen]) || OFFENE_FRAGEN.test(relativ) : true);
      bereich = proRolle
        ? `die Bereiche ${proRolle.join(", ")} (keine Tests, keine Prüfkonfiguration, nicht die CLAUDE.md)`
        : "Code und Dokumentation, aber keine Tests, keine Prüfkonfiguration und nicht die CLAUDE.md";
      break;
    default:
      return null;
  }

  if (erlaubt) return null;
  return (
    `Rolle ${rolle.name} darf ${relativ} nicht ändern. Erlaubt sind ${bereich}. `
    + "Braucht die Aufgabe diese Änderung, melde sie der Teamleitung, statt sie selbst zu machen."
  );
}
