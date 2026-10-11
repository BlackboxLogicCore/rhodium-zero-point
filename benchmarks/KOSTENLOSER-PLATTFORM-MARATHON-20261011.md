# Rhodium Germany — kostenloser Benchmark-Marathon / Plattformkonzept
**Status: PRIVATER PLAN, NICHT VERÖFFENTLICHT.** 2026-10-11. Kein Preisgeld zugesagt, keine Anmeldungen vorgenommen, keine externen Wettbewerbe gestartet.

## Kostenregel
Nur Plattformangebote mit kostenloser Teilnahme/Hosting und ohne verpflichtenden Tarif. Keine kostenpflichtigen Hosted-Runners, GPU-Upgrades, API-Tarife, Preisgeldzusagen oder Zahlungsdaten aktivieren. Die kostenlosen Kontingente bei privaten GitHub Actions können erschöpft sein und darüber hinaus Kosten auslösen; Kostenlimit kontrollieren, bevor Runs gestartet werden.

## Plattformen und Aufgaben
1. **Kaggle Community Competitions**, kostenloses selbst gehostetes Vorhersageproblem mit Eingabedaten, Referenzlabels, Metrik und Submission-CSV; **keine** pauschale Veröffentlichung von Kompressionsbenchmarkzahlen als Kaggle-Scores. https://www.kaggle.com/about/community
2. **Codabench**, kostenloser öffentlicher Dienst, eigene mehrteilige Benchmarks und automatische Leaderboards. Bestes Ziel für zehn technische Teilprüfungen. https://www.codabench.org/
3. **OpenML**, standardisierte ML-Benchmark-Suites und gemeinsame Auswertung vieler Datensätze; geeignete Aufgaben vorausgesetzt. https://www.openml.org/
4. **GitHub**, privater Prüfnachweis-Speicher, später Freigabe eines separaten öffentlichen Evidence-Repos ohne Kernel. Kostenpflichtige Actions-Runs vermeiden. https://github.com/
5. **Hugging Face**, öffentliche statische Benchmark- und Ergebnispräsentation kostenfrei möglich; interaktive Rechenumgebung je nach Plan nicht kostenlos. https://huggingface.co/spaces
6. **DrivenData**, kostenlos an passenden Datentechnik-Wettbewerben teilnehmen; eigene Organisation separat abstimmen. https://www.drivendata.org/competitors/
7. **Zindi**, frei registrierbare Wettbewerbe mit speziellen Regeln und ggf. Preisen; pro Wettbewerb prüfen. https://zindi.world/

## Vorgeschlagener Zehn-Stationen-Marathon auf Codabench und GitHub
Nur wenn unabhängig testbare Blackbox-Teilnehmerkomponente vorhanden ist und die Quellen öffentlich geteilt werden dürfen:
01. 1-MiB Cold-Lossless-Transfer; 02. 64-MiB Cold-Lossless; 03. Wiederholtes Warm-Transfer/Cache sauber bilanziert; 04. Gemischte/hochentropische Daten (Negativkontrolle); 05. Kleines Paket inkl. Metadaten; 06. seismische öffentliche Daten; 07. öffentlich lizensierte Telemetriedaten; 08. Originalpaket aus bekanntem Corpus mit SHA Restore; 09. Datenintegrität bei fehlerhaften Eingaben (nur lokaler, autorisierter Test); 10. Wiederherstellung/Abbruch und Restart.

Pro Station messen: Eingabe-/Ausgabe-SHA-256, bitidentischen Roundtrip, Wire-Bytes inkl. Zusatzinfos, Größe einer ggf. vorinstallierten Empfangsbasis, Runtime, RAM, Vergleich mit sauberem Baseline-Codec, P=0-Bedingung und unabhängigen Zweit-PASS. Ergebnisse nur freigeben, wenn prüfbar.

## Veröffentlichung und Geheimhaltung
Nur eigene oder freigegebene öffentliche Daten, isolierte Komponente ohne Zugang zur Mutterbox, keine Kernmethodik, keine privaten Auth-Token. Keine unkontrollierten Angriffsdienste; Security-Prüfungen nur in strikt abgegrenztem, autorisiertem Rahmen. Offizielle Plattformkonten können Zustimmung und Benutzerauthentifizierung benötigen.

## Jetztiger Zustand
Plattformkosten und Machbarkeit recherchiert; noch keine neue Community Competition oder Codabench-Challenge online, keine neuen öffentlichen Scores. Veröffentlichung erst nach Prüfung der technischen Einreichungsformate und ausdrücklicher Freigabe.
