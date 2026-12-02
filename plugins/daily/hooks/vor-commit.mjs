// PreToolUse-Hook für Bash: Vor jedem "git commit" läuft der Prüfbefehl des Projekts, wenn
// .claude/workflow.json einen unter "vor_commit" nennt. Schlägt er fehl, findet der Commit
// nicht statt, und Claude bekommt die letzten 40 Zeilen der Ausgabe.
//
// Die Logik steht in commitpruefung.mjs, gleich wie im Workflow-Plugin. Sind beide Plugins
// aktiv, läuft der Prüfbefehl trotzdem nur einmal (einmal.mjs).

import { vorCommitGrund } from "./commitpruefung.mjs";
import { ablehnen, durchlassen, eingabeLesen, konfigLesen, warnen, wurzelFinden } from "./gemeinsam.mjs";

try {
  const eingabe = eingabeLesen();
  if (typeof eingabe?.tool_input?.command !== "string") durchlassen();
  const wurzel = wurzelFinden(eingabe.cwd || process.env.CLAUDE_PROJECT_DIR || process.cwd());
  const grund = vorCommitGrund(eingabe, wurzel, konfigLesen(wurzel));
  if (grund) ablehnen(grund);
  durchlassen();
} catch (fehler) {
  warnen(`vor-commit-Hook übersprungen (${fehler.message})`);
  process.exit(0);
}
