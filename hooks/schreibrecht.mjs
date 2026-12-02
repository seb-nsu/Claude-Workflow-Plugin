// PreToolUse-Hook für Write, Edit und NotebookEdit.
//
// 1. Gesperrte Pfade des Projekts (erzeugte Dateien) darf niemand von Hand ändern,
//    auch die Hauptsitzung nicht.
// 2. Rollen mit dem Feld "schreibrecht" dürfen nur in ihren Bereich schreiben:
//      notizen  nur Notizordner der Phasen
//      tests    nur Tests und Testdaten
//      doku     nur Dokumentation, nicht die CLAUDE.md
//      code     alles außer Tests und Prüfkonfiguration (oder die Bereiche, die das Projekt nennt)
//    Die Hauptsitzung und Rollen ohne das Feld sind nicht eingeschränkt.
// 3. Für jede Rolle (jeden Aufruf mit agent_type) sind Einstellungen, Hooks, die Projektdatei,
//    Git-Hooks, Startdateien der Shell und ähnliche Ziele gesperrt (schutz.mjs). Diese Regel
//    versagt geschlossen.
//
// Bereiche lassen sich je Projekt in .claude/workflow.json unter "schreibpfade" anpassen.

import path from "node:path";
import {
  UNLESBAR, ablehnen, bereichPruefen, eingabeLesen, erlauben, istTemporaer, konfigLesen, passt, posix,
  rolleFinden, wurzelFinden,
} from "./gemeinsam.mjs";
import { zielPruefen } from "./schutz.mjs";

// Die Schutzregel steht vor allem anderen und versagt geschlossen.
const rohe = eingabeLesen();
if (!rohe) ablehnen(UNLESBAR);
if (rohe.agent_type) {
  const rohziel = rohe.tool_input?.file_path || rohe.tool_input?.notebook_path;
  if (rohziel) {
    let grund;
    try {
      grund = zielPruefen(path.resolve(rohe.cwd || process.cwd(), rohziel));
    } catch (fehler) {
      grund = `Die Schutzprüfung ist fehlgeschlagen (${fehler.message}); der Aufruf wird abgelehnt.`;
    }
    if (grund) ablehnen(grund);
  }
}

try {
  const eingabe = rohe;
  const ziel = eingabe?.tool_input?.file_path || eingabe?.tool_input?.notebook_path;
  if (!eingabe || !ziel) erlauben();

  const cwd = eingabe.cwd || process.cwd();
  const datei = path.resolve(cwd, ziel);
  const wurzel = wurzelFinden(cwd);
  const konfig = konfigLesen(wurzel);
  const relativ = posix(path.relative(wurzel, datei));
  const ausserhalb = relativ.startsWith("..") || path.isAbsolute(relativ);

  // 1. Gesperrte Pfade gelten für alle.
  if (!ausserhalb) {
    for (const eintrag of konfig.gesperrt || []) {
      const muster = typeof eintrag === "string" ? eintrag : eintrag.pfad;
      if (muster && passt(relativ, [muster])) {
        const hinweis = typeof eintrag === "object" && eintrag.hinweis ? ` ${eintrag.hinweis}` : "";
        ablehnen(`${relativ} ist im Projekt als erzeugte oder gesperrte Datei eingetragen und wird nicht von Hand geändert.${hinweis}`);
      }
    }
  }

  // 2. Schreibbereich der Rolle.
  const rolle = rolleFinden(eingabe.agent_type, wurzel);
  if (!rolle) erlauben();
  if (ausserhalb) {
    // Temporäre Dateien (eigene Prüfskripte, Zwischenergebnisse) sind erlaubt.
    if (istTemporaer(datei, eingabe)) erlauben();
    ablehnen(`Rolle ${rolle.name} schreibt nur innerhalb des Projekts. ${datei} liegt außerhalb.`);
  }

  const grund = bereichPruefen(rolle, relativ, konfig);
  if (grund) ablehnen(grund);
  erlauben();
} catch (fehler) {
  process.stderr.write(`workflow: schreibrecht-Hook übersprungen (${fehler.message})\n`);
  process.exit(0);
}
