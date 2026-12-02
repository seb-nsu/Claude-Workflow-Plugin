# Drei Regeln gegen bekannte Fehler

<!-- Begleitdatei des Bauplans. Der Kern nennt die drei Regeln in Kurzform; hier steht der volle Wortlaut. -->

1. **Pilot vor dem zweiten Release.** Nach dem ersten Release wird nicht weitergebaut,
   bevor Menschen es benutzt haben und der Pilot ausgewertet ist. Der Pilot ist eine Phase
   im Plan, kein Punkt auf der Liste offener Aufgaben. `team-backlog` und
   `team-entwicklung` fragen danach und halten an, wenn er fehlt.
2. **Umfang nach Abnahme, nicht nach Baubarkeit.** Ein Release ist höchstens so groß, wie
   der Mensch es in einer Woche selbst durchprüfen kann. Dass sich mehr bauen ließe, ist
   kein Grund. Damit Wachstum sichtbar wird, hält `team-backlog` den Umfang jedes Release
   beim Schneiden als Ausgangswert in `<notizordner>/umfang.md` fest. Jede spätere
   Ergänzung, Teilung oder Streichung kommt dort als datierte Zeile mit Grund dazu.
   `nachziehen` stellt Ausgangswert und Stand nebeneinander.
   Zum Umfang gehört ein Release-Ziel in ein bis zwei Sätzen, das der Mensch mit freigibt;
   Stories, die ihm dienen, kommen zuerst.
3. **Vom ersten Tag an veröffentlichbar.** Keine persönlichen Angaben, keine echten
   Domains, keine Demodaten mit Bezug zu echten Organisationen, keine Geheimnisse im
   Repository. `nachziehen` prüft das vor jeder Veröffentlichung.
