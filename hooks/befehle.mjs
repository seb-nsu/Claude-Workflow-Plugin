// PreToolUse-Hook für Bash.
//
// 1. Rollen mit eingeschränktem Schreibrecht dürfen den Stand des Repositorys nicht über
//    git verändern. Prüfrollen, Testautor und Doku-Nachzieher: kein commit, push, reset,
//    restore, checkout von Dateien, clean, stash, merge, rebase. Umsetzer: kein push und
//    kein Pull Request; das macht die Teamleitung.
// 2. Vor jedem "git commit" läuft der Prüfbefehl des Projekts, wenn .claude/workflow.json
//    einen unter "vor_commit" nennt. Schlägt er fehl, findet der Commit nicht statt.
//    Die Logik steht in commitpruefung.mjs, gleich wie im Daily-Plugin; sind beide aktiv,
//    läuft der Prüfbefehl nur einmal.
//
// 3. Für jede Rolle (jeden Aufruf mit agent_type) gelten die Schutzregeln aus schutz.mjs:
//    kein Code aus dem Netz direkt in einen Interpreter, nichts dauerhaft einrichten, keine
//    Änderung an Einstellungen, Hooks, Projektdatei, Git-Konfiguration oder Startdateien der
//    Shell. Diese Regeln versagen geschlossen.
//
// 4. In Projekten mit .claude/workflow.json gelten für jeden Aufruf die Regeln für Pull
//    Requests aus pullrequest.mjs: nur als Entwurf, Text aus einer Datei, kein schließendes
//    Schlüsselwort. Abschalten mit "pr_regeln": false.
//
// Schreibzugriffe über die Shell auf andere Dateien (Umleitungen, sed -i) erkennt dieser Hook
// nicht vollständig. Dafür bleibt die Kontrolle mit "git status" und das Skript
// schwaechen.py der Abnahme.

import fs from "node:fs";
import path from "node:path";
import {
  UNLESBAR, ablehnen, eingabeLesen, erlauben, konfigLesen, rolleFinden, wurzelFinden,
} from "./gemeinsam.mjs";
import { GIT, vorCommitGrund } from "./commitpruefung.mjs";
import { prPruefen } from "./pullrequest.mjs";
import { befehlPruefen } from "./schutz.mjs";

const git = (unterbefehle) => new RegExp(GIT + `(?:${unterbefehle})\\b`);

const VERAENDERND = git("commit|push|reset|restore|clean|stash|merge|rebase|cherry-pick|revert|am|apply|rm|mv");
const CHECKOUT_DATEI = new RegExp(GIT + String.raw`checkout\b[^|;&]*(?:\s--\s|\s\.(?:\s|$))`);
const PUSH_ODER_PR = new RegExp(`${GIT}push\\b|\\bgh\\s+pr\\s+(?:create|merge)\\b`);

// Die Schutzregel steht vor allem anderen und versagt geschlossen.
const rohe = eingabeLesen();
if (!rohe) ablehnen(UNLESBAR);
if (rohe.agent_type && rohe.tool_input && typeof rohe.tool_input.command === "string") {
  let grund;
  try {
    grund = befehlPruefen(rohe.tool_input.command);
  } catch (fehler) {
    grund = `Die Schutzprüfung ist fehlgeschlagen (${fehler.message}); der Aufruf wird abgelehnt.`;
  }
  if (grund) ablehnen(grund);
}

try {
  const eingabe = rohe;
  const befehl = eingabe?.tool_input?.command;
  if (typeof befehl !== "string") erlauben();

  const cwd = eingabe.cwd || process.cwd();
  const wurzel = wurzelFinden(cwd);
  const rolle = rolleFinden(eingabe.agent_type, wurzel);

  if (rolle && ["notizen", "tests", "doku"].includes(rolle.schreibrecht)) {
    if (VERAENDERND.test(befehl) || CHECKOUT_DATEI.test(befehl)) {
      ablehnen(
        `Rolle ${rolle.name} verändert den Stand des Repositorys nicht über git. `
        + "Lesende Befehle (status, diff, log, show) sind erlaubt. Commits macht die Teamleitung.",
      );
    }
  }
  if (rolle && rolle.schreibrecht === "code" && PUSH_ODER_PR.test(befehl)) {
    ablehnen(`Rolle ${rolle.name} pusht nicht und öffnet keinen Pull Request. Das macht die Teamleitung.`);
  }

  if (/\bgh\s/.test(befehl) && fs.existsSync(path.join(wurzel, ".claude", "workflow.json"))
      && konfigLesen(wurzel).pr_regeln !== false) {
    const grund = prPruefen(befehl, cwd);
    if (grund) ablehnen(grund);
  }

  const grund = vorCommitGrund(eingabe, wurzel, konfigLesen(wurzel));
  if (grund) ablehnen(grund);
  erlauben();
} catch (fehler) {
  process.stderr.write(`workflow: befehle-Hook übersprungen (${fehler.message})\n`);
  process.exit(0);
}
