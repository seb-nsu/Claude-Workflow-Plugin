<!-- Begleitdatei des Skills bauplan. Der Kern steht in ../SKILL.md und gilt immer. -->

# Bauplan: Abschluss und Teilen

**Teilen statt halb fertig.** Ist eine Story nur zum Teil geliefert, kann der Mensch sie
teilen: Die Story behält ihre ID mit gekürzten Kriterien für das, was geliefert und belegt
ist; der Rest wird eine neue Story mit Verweis auf die alte („Rest von R1-04“). Geteilt
wird nur auf Entscheidung des Menschen. Jede Teilung steht als datierte Zeile mit Grund
und Zustimmendem in der Umfangsdatei. Ohne diese Entscheidung geht die unfertige Story
ungeteilt zurück ins Backlog. Eine Story, von der nichts geliefert ist, wird nicht geteilt.

**Abschluss einer Story.** Die Statusnotiz einer Story und ihre Zeile im Abschnitt
„Abschluss“ einer Übergabe beginnen mit genau einem dieser Wörter: `Erledigt`,
`Teilweise erledigt`, `Nicht erledigt`, `Schon erledigt`, `Doppelt`. Danach folgt der
Beleg oder der Grund, bei `Nicht erledigt` auch, wer das entschieden hat. Blockiertes hat
die Form `blockiert: <Grund>, braucht: <was freischaltet>` und wird ohne diese
Freischaltung nicht wieder aufgenommen.
