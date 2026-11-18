# RHODIUM GERMANY – KI-Kontextprüfung & seismisches Rohwellen-Forschungsprotokoll
**Private Arbeitsfassung – 18.11.2026 (Nachführung der Gespräche 17.–18.11.)**
**Status: FACHLICHE SPEZIFIKATION / KEIN NEUER LIVE-A–D-PASS / KEINE PRODUKTIVFREIGABE**

## 1. Ziel und Abgrenzung

Die bisherige Ereignis-/Katalogprüfung und die neue Rohsignal-Forschung **getrennt** halten. Keine neuen Signaturen oder Schlüssel anlegen, nichts an der versiegelten Arbeiterbox, Mama-Box oder Forschungsbox verändern. Forschungsinhalte bleiben ausschließlich privat; extern nur freigegebene, überprüfbare Resultate.

**Hauptidee vom 18.11.**: Nicht bloß fertig gemeldete Erdbebenereignisse und Einzelamplituden prüfen. Stattdessen mindestens drei zeitlich synchronisierte, geographisch getrennte Original-Wellenformstationen gemeinsam betrachten. Zeitverschiebungen, Phasenbeziehungen, Interferenz und möglicherweise im Einzelsignal unauffällige relationale Muster werden mit einer Null-/Grundzustandsreferenz verglichen. **Hypothese**: gemeinsame Änderungen könnten früher sichtbar werden als ein isolierter Schwellenwert. **Weder ein physikalischer Vorhersagenachweis noch eine Frühwarngarantie.**

## 2. Vier vorgeschlagene Auswertungsgänge A–D

- **A – Einzelstation/Baseline:** rohe Wellenformen je Station einlesen, Einheit/Instrumentenantwort/Zeitbasis verzeichnen; stationstypische Grundschwingungen, Hintergrundrauschen, Artefakte und Datenlücken erfassen.
- **B – Dreistationen-Beziehung:** gleiche absolute UTC-Zeitfenster mehrerer Stationen vergleichen; gemeinsame räumlich/zeitliche Änderungen, Laufzeitdifferenzen und Plausibilität gegenüber Stationsentfernungen ermitteln.
- **C – Phase/Interferenz:** Kreuzkorrelation, relative Phasenverschiebung und kohärente/gegenläufige Anteile untersuchen; auch scheinbar abgeschwächte oder überlagerte Komponenten als **Hypothesenmarker**, nicht als feststehende Entdeckung behandeln. Gegen Zufallsrauschen, Samplingfehler und Sensorartefakte testen.
- **D – Unabhängige Gegenprüfung:** nachträglich mit amtlichen Ereigniskatalogen, Standort-/Zeitdaten, Wetter/Atmosphäre, Sensorgüte und unabhängigen Stationen abgleichen; mögliche Fehlalarme und „erst nach Ereignisbeginn“ liegende Änderungen ausweisen.

A–D sind ein **Prüfplan**, kein bereits ausgeführter einheitlicher Rohwellenlauf. Aussagen wie „weltweit noch nicht entdeckt“ oder „Erdbeben vorhersagen“ sind nicht nachgewiesen.

## 3. Legale, prüfbare Rohdatenquellen – Kandidaten, noch nicht angeschlossen

Beispielhafte öffentliche Original-Schnittstellen/Archive zur getrennten Prüfung: EarthScope/FDSN für Wellenformen, europäische EIDA-/GEOFON-/ORFEUS-Stationen, öffentlich zugängliche nationale seismische Netze; USGS als **Ereignisreferenz**, nicht als Ersatz für Rohwellen. Wo rechtlich verfügbar, können GNSS-Bodenbewegung, Infraschall, hydroakustische Signale, Meeresspiegel- und meteorologische Daten als getrennte Qualitäts-/Hypothesenkanäle dienen.

Jede Quelle mit Betreiber, Lizenz, erlaubtem Abruf, Auflösung, Zeitstempel, Station, Einheit und Originalbytes/Hash dokumentieren. „Nicht bisher erhobene Signale“ sind nicht durch Berechnung aus nicht existierenden Messungen belegbar; möglich sind aber **bisher nicht gemeinsam ausgewertete Beziehungen vorhandener unabhängiger Originalmessungen**. Keine Berührung fremder privater Systeme, keine Drittanbieter-KI in internem Kern.

## 4. Was tatsächlich schon dokumentiert ist

| Referenz | Stand und Geltungsgrenze |
| --- | --- |
| USGS-Ereignisabgleich 12.11. | Frühere protokollierte **194/194 Ereignis-IDs übereinstimmend**, Magnitude/Zeit laut Bericht ohne Abweichung und Koordinatendifferenzen >0,001°: 0. Katalogintegrität – **kein Rohwellen-A–D-Test oder Vorhersagebeleg**. |
| EarthScope-Datenverarbeitung (älterer Benchmark) | **350/350 geprüfte Decoder-Records** aus größerem historischen Bestand; dokumentierte Datendekodierung, **kein Frühwarn-PASS**. |
| EarthScope historische Signalauswertung | Begrenzte nachträgliche Anomalieprüfung; ältere Belege unterscheiden Datenintegrität von tatsächlich akzeptierter physikalischer Detektion. |
| 18.11. Rohdatenabruf | Einzelner Abrufversuch für **IU.ANMO.00.BHZ**, **BLOCKED/TIMEOUT**. Keine verifizierte Dreistationen-Ausgabe, keine A–D-Ergebnisse. |
| Historische Ereignis-Datenfälle Japan 2011, Nepal 2015, Türkei 2023 | In Gesprächen historische Integritäts-/Datenprüfungen erwähnt; **nicht** als 18.11. neu ausgeführter A–D-Test oder bestätigte Vorhersage verbuchen. |

**Ein TIMEOUT ist keine Messung und nicht gleichbedeutend mit „unzuverlässiger Seismik“.** Bestehende frühere PASS bleiben im jeweiligen historischen Testumfang erhalten.

## 5. Reproduzierbarer nächster Test – ausschließlich isoliert

1. Drei öffentlich und rechtmäßig abrufbare Stationen auswählen, mit **echten** Wellenformen, Metadaten und eindeutigem UTC-Fenster; keine erfundenen Testwerte.
2. Rohbytes unverändert erfassen, Originalquelle/Zeitraum/Station/Instrument/Dateihash belegen; keine überschreibenden Datenoperationen im Tresor.
3. Null-/Baselines vor dem Ereignis und Zeitfenster nach Ereignis trennen; Verarbeitung ausschließlich mit zu Zeitpunkt t verfügbaren Daten („forward-only“), ohne spätere Labels oder Datenleakage.
4. A, B, C, D getrennt auswerten; definierte Ergebnisfelder: frühester Kandidat UTC, Stationen, Signalqualität, Kreuzkorrelation/Phase/Laufzeit, Ereignisbeginn UTC, Fehlalarme, Zeitvorsprung und unklare Messfenster.
5. Wiederholung an unabhängigen Daten/Stationen; robuste Gegenproben mit unauffälligen Zeitfenstern und Störquellen; exakte Zweifach-PASS- und Originalhash-Zuordnung nur, wenn wirklich durchgeführt.
6. **Prüfergebnis nur berichten**, wo Originalsignale und Logs vorhanden sind. Fehlalarmquote, Trefferquote und Vorlauf separat darstellen. Kein automatischer Kundenalarm, keine behauptete Weltabdeckung.

## 6. Neue KI- / Matrix-Prüflogik vom 17.–18.11.

Rhodium-KI soll als Forschungs- und Prüfmodell Begriffe und Signale nicht nur isoliert abarbeiten, sondern Beziehungen und Widersprüche mit Zeit, Ort, Quelle, Ursache, Vorgänger/Nachfolger und erlaubtem Aufgabenstatus verknüpfen. Dazu gehören Kontext/Grammatik/Bedeutungsidentität, Historie/Alternativen, Kausalkandidaten und Unsicherheiten. Ein minimaler Trigger darf gespeicherten Kontext aktivieren, ist **nicht** gleichzusetzen mit vollständiger Datenübertragung.

**Prüfprotokoll KI-K1 bis K6:**
- **K1 Identität und Quelle:** gleicher Begriff / gleiches Messsignal trotz Synonymen und verschiedenen Schreibweisen richtig zugeordnet; Originalreferenz erhalten.
- **K2 Zeit/Ort:** UTC, Ereigniszeit, Beobachtungszeit und Veröffentlichungszeit unterscheiden; keine Erkenntnis rückwirkend als vorheriges Wissen behandeln.
- **K3 Beziehungen:** drei Stationen/mehrere Quellen sinnvoll verknüpfen; Kontext, Korrelation und mögliche Ursache **nicht** verwechseln.
- **K4 Widerspruch und Negativtest:** fehlerhafte Station, verdrehte Reihenfolge, veränderte Daten, fehlender Kontext und alternative Erklärung explizit markieren statt still ausgleichen.
- **K5 Fortlaufende Aufträge:** Kette Auftrag → Teilprüfung → Vergleich → Beleg → Ergebnis → offener Folgeschritt mit Vorgänger/Nachfolger, eindeutigem Status.
- **K6 Integrität/P=0:** bereits vorhandene PASS innerhalb ihrer Bedingungen unangetastet; Vorher-Nachher-Prüfsummen, kein unautorisierter Eingriff in Boxkern oder geheime Komponenten.

**Status:** KI-Denk-/Verständnismatrix dokumentiert und als Testfälle spezifiziert; **keine** neue produktive autonome KI-Abnahme, keine neu ausgeführte K1–K6-Testserie und kein Live-Dreistationen-PASS allein durch dieses Dokument.

## 7. Umsetzung / Freigaben

`source_reconstruction=HISTORICAL_CHAT_AND_SKETCHES`
`seismic_AD_method=SPECIFIED_NOT_EXECUTED`
`earthscope_single_fetch=BLOCKED_TIMEOUT`
`USGS_194_194=HISTORICAL_REPORTED_PASS_CATALOG_ONLY`
`KI_K1_K6=SPECIFIED_NOT_EXECUTED`
`worker_core_changed=NO`
`mama_core_changed=NO`
`research_core_changed=NO`
`public_release=NO`
`owner_production_approval=NO`
`P0=NO_ORIGINAL_MODIFICATION`

Querverweise: private Arbeiterbox-Fortschrittsakte 18.11.; `Rhodium_Germany_Verstaendnis_Skizze_2026-11-17.md`, `Rhodium_Fortlaufende_Gesamtskizze_2026-11-18.md`, `Rhodium-Benchmark-Gesamtpaket-2026-11-16.md`. Neue Erprobung nur separat isoliert und mit protokollierter Zustimmung für eine spätere produktive Übernahme.


## Ergänzung: Klavier-Fixpunkt / unmittelbare Matrix-Zuordnung – isolierter Test

Die [private Abschlussakte](RHODIUM-PRUEFABSCHLUSS-KLAVIER-DIREKTMATRIX-20261118.md) präzisiert K7: bekannten eindeutigen Eingang über feste Signal-ID und Kontext direkt dem zulässigen Prüfweg zuordnen, nicht blind suchen; unbekannt/mehrdeutig BLOCKED/REVIEW. **Isolierter Prototyp 23/23 synthetische Tests PASS**, einschließlich temporärem RSA-PSS-Verifikationstest und synthetischer Drei-Stations-Zeitdifferenz. Diese Ergebnisse sind **kein** Live-A–D-Test, keine produktive Besitzer-KI-Abnahme und keine Kernübernahme. HTML-/Shopify-Metadatenbefunde sind ein anderes Prüfgebiet. Das isolierte Programm und das JSON-Log liegen im separat herunterladbaren Nachweisarchiv; dessen SHA-256-Werte sind in der Abschlussakte verzeichnet.
