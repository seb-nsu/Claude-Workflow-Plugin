// Prüfbefehl vor jedem "git commit": Nennt .claude/workflow.json unter "vor_commit" einen
// Befehl, läuft er vor dem Commit im Wurzelordner. Schlägt er fehl, gibt vorCommitGrund den
// Grund für die Ablehnung zurück, mit den letzten 40 Zeilen der Ausgabe; sonst null.
//
// Diese Datei ist im Daily-Plugin und im Workflow-Plugin gleich (Test:
// tools/test_gleiche_teile.py). Sind beide aktiv, läuft der Prüfbefehl nur einmal (einmal.mjs).
// Nur Node-Standardbibliothek.

import { spawnSync } from "node:child_process";
import { einmal } from "./einmal.mjs";

// "git", optional mit -C <pfad> oder -c <schluessel=wert>, dann der Unterbefehl.
export const GIT = String.raw`\bgit(?:\s+-[Cc]\s+(?:"[^"]*"|'[^']*'|\S+))*\s+`;
export const COMMIT = new RegExp(GIT + String.raw`commit\b`);

export function vorCommitGrund(eingabe, wurzel, konfig) {
  const befehl = eingabe?.tool_input?.command;
  if (typeof befehl !== "string" || !COMMIT.test(befehl)) return null;
  const pruefung = konfig.vor_commit;
  if (!wurzel || typeof pruefung !== "string" || !pruefung.trim()) return null;
  if (!einmal(eingabe, "vor-commit")) return null;

  const sekunden = Number(konfig.vor_commit_sekunden) > 0 ? Number(konfig.vor_commit_sekunden) : 600;
  const lauf = spawnSync(pruefung, {
    cwd: wurzel, shell: true, encoding: "utf8", timeout: sekunden * 1000, maxBuffer: 32 * 1024 * 1024,
  });
  if (!lauf.error && lauf.status === 0) return null;
  const ausgabe = `${lauf.stdout || ""}\n${lauf.stderr || ""}`.trim().split(/\r?\n/).slice(-40).join("\n");
  const grund = lauf.error ? `nicht ausführbar oder Zeitüberschreitung (${lauf.error.message})` : `Fehlercode ${lauf.status}`;
  return `Kein Commit: Der Prüfbefehl des Projekts ist fehlgeschlagen (${grund}).\n`
    + `Befehl: ${pruefung}\nLetzte Zeilen der Ausgabe:\n${ausgabe}\n`
    + "Behebe die Ursache und committe dann erneut. Erwartungswerte von Tests nicht anpassen, um den Lauf grün zu bekommen.";
}
