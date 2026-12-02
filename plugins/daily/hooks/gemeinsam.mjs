// Gemeinsame Funktionen der Hooks. Nur Node-Standardbibliothek.
//
// Grundsatz: Bei einem eigenen Fehler lässt ein Hook den Aufruf durch (fail open) und
// schreibt den Grund nach stderr. Ein kaputter Hook darf keine Sitzung lahmlegen.

import fs from "node:fs";
import path from "node:path";

export function eingabeLesen() {
  try {
    return JSON.parse(fs.readFileSync(0, "utf8"));
  } catch {
    return null;
  }
}

/** Ohne Ausgabe beenden: Claude Code macht unverändert weiter. */
export function durchlassen() {
  process.exit(0);
}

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

export function warnen(text) {
  process.stderr.write(`daily: ${text}\n`);
}

/** Wurzel des Checkouts: nächster Ordner aufwärts mit .git (Ordner oder Datei). Ohne Treffer null. */
export function wurzelFinden(start) {
  let ordner = path.resolve(start || process.cwd());
  for (;;) {
    if (fs.existsSync(path.join(ordner, ".git"))) return ordner;
    const eltern = path.dirname(ordner);
    if (eltern === ordner) return null;
    ordner = eltern;
  }
}

/** .claude/workflow.json des Projekts; dieselbe Datei wie im Workflow-Plugin. */
export function konfigLesen(wurzel) {
  if (!wurzel) return {};
  const datei = path.join(wurzel, ".claude", "workflow.json");
  if (!fs.existsSync(datei)) return {};
  try {
    const daten = JSON.parse(fs.readFileSync(datei, "utf8"));
    return daten && typeof daten === "object" ? daten : {};
  } catch (fehler) {
    warnen(`.claude/workflow.json ist kein gültiges JSON (${fehler.message}); Standardwerte gelten.`);
    return {};
  }
}

