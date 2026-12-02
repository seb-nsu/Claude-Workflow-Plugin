// PreToolUse-Hook für Bash: schreibt Befehle über rtk um, damit ihre Ausgabe gekürzt wird,
// bevor ein Modell sie liest (https://github.com/rtk-ai/rtk).
//
// Ersetzt den Hook, den "rtk init -g" anlegt; beide zusammen schreiben doppelt um. Vorteile
// gegenüber jenem: braucht weder Bash noch jq, und der Prüfbefehl des Projekts bleibt
// ungekürzt, damit seine Ausgabe als Beleg taugt (im Workflow-Plugin: Bauplan, Regel 4).
//
// Diese Datei ist im Daily-Plugin und im Workflow-Plugin gleich (Test:
// tools/test_gleiche_teile.py). Sind beide aktiv, schreibt nur einer um (einmal.mjs).
//
// Ablauf:
// - rtk nicht installiert oder "rtk": false in .claude/workflow.json: nichts.
// - Befehl enthält "pruefbefehl" oder "vor_commit" aus .claude/workflow.json: nichts.
// - Sonst "rtk rewrite <befehl>". Antwort nach dem Protokoll von rtk:
//     0 + Ausgabe  umschreiben und erlauben (eine Allow-Regel des Menschen passt)
//     3 + Ausgabe  umschreiben, Claude Code fragt wie sonst nach
//     1, 2, sonst  unverändert lassen (2: eine Deny-Regel greift, die Claude Code selbst anwendet)
// Erlaubt wird also nur, was die eigenen Allow-Regeln ohnehin erlauben. Die Schutzregeln für
// Rollen im Workflow-Plugin (befehle.mjs) prüfen den ursprünglichen Befehl; eine Ablehnung
// dort geht jeder Erlaubnis von hier vor.

import { spawnSync } from "node:child_process";
import { einmal } from "./einmal.mjs";
import { durchlassen, eingabeLesen, konfigLesen, warnen, wurzelFinden } from "./gemeinsam.mjs";

export function ausgenommen(befehl, konfig) {
  return ["pruefbefehl", "vor_commit"].some((schluessel) => {
    const wert = konfig[schluessel];
    return typeof wert === "string" && wert.trim() && befehl.includes(wert.trim());
  });
}

try {
  const eingabe = eingabeLesen();
  const befehl = eingabe?.tool_input?.command;
  if (typeof befehl !== "string" || !befehl.trim() || /^\s*rtk\s/.test(befehl)) durchlassen();

  const wurzel = wurzelFinden(eingabe.cwd || process.env.CLAUDE_PROJECT_DIR || process.cwd());
  const konfig = konfigLesen(wurzel);
  if (konfig.rtk === false || ausgenommen(befehl, konfig)) durchlassen();
  if (!einmal(eingabe, "rtk")) durchlassen();

  const umgebung = { ...process.env };
  // Dieser Kanal lockert die Freigabeprüfung von rtk; ein geerbter Wert darf nicht durchkommen.
  delete umgebung.RTK_REWRITE_HOST;
  const lauf = spawnSync("rtk", ["rewrite", befehl], {
    encoding: "utf8", timeout: 5000, env: umgebung, cwd: wurzel || undefined, windowsHide: true,
  });
  if (lauf.error) durchlassen(); // rtk nicht installiert oder nicht startbar

  const neu = (lauf.stdout || "").trim();
  if (![0, 3].includes(lauf.status) || !neu || neu === befehl.trim()) durchlassen();

  const ausgabe = {
    hookEventName: "PreToolUse",
    updatedInput: { ...eingabe.tool_input, command: neu },
  };
  if (lauf.status === 0) {
    ausgabe.permissionDecision = "allow";
    ausgabe.permissionDecisionReason = "rtk: gekürzte Ausgabe (Allow-Regel passt)";
  }
  process.stdout.write(JSON.stringify({ hookSpecificOutput: ausgabe }));
  process.exit(0);
} catch (fehler) {
  warnen(`rtk-Hook übersprungen (${fehler.message})`);
  process.exit(0);
}
