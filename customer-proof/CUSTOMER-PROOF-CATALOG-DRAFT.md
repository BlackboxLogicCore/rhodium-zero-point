# Rhodium Germany – Kunden-Leistungsnachweise (Freigabeentwurf)

**Status: INTERNER ENTWURF – NICHT ZUR VERÖFFENTLICHUNG ODER WEITERGABE FREIGEGEBEN.**

Dieser Katalog ist eine schlanke, kundengeeignete Nachweisstruktur. Er enthält keine vollständigen Forschungsarchive, keinen Quellcode, keine internen Dateipfade und keine Geheimnisse. Er behauptet keine noch nicht gegen Originalberichte abgeglichenen Bestwerte.

## Freigaberegel

Ein Benchmark darf erst nach Abgleich mit dem Originalbericht als belegter Bestwert erscheinen. Je Testklasse wird der beste **vergleichbare** gültige Lauf gewählt. Abweichende Datenarten, Hardware, Cold/Warm, vorinstallierte Empfängerdaten und Übertragungsumfang sind getrennte Klassen. Der Hash allein belegt Integrität der benannten Bytes, nicht automatisch einen vollständigen Live-End-to-End-Transfer.

## Kundenbeleg – Pflichtfelder

| Feld | Inhalt |
| --- | --- |
| Beleg-ID | Stabiler, öffentlicher Kennzeichner ohne interne Pfade |
| Prüfgegenstand | Wiederherstellung / Transfer / Matrix / Erkennung / Streaming |
| Testdaten | Datenart, tatsächliche Bytezahl und öffentlich freigebbarer Referenzdatensatz |
| Umgebung | Hardware/OS, Version, Cold/Warm und vorbereiteter Empfänger: ja/nein |
| Messgrenze | Start-/Endpunkt, vollständige übertragene Bytes inklusive Metadaten, sofern gemessen |
| Ergebnis | Gemessene Zeit und Durchsatz, Anzahl Läufe, PASS/FAIL |
| Integrität | Bytevergleich und SHA-256 des konkret benannten Testobjekts |
| Reproduzierbarkeit | Zulässige Testbeschreibung und unabhängige Prüfmethode ohne Offenlegung des Kerns |
| Evidenzstatus | Originalbericht geprüft / extern unabhängig geprüft / nur historisch berichtet |
| Gültigkeitsbereich | Keine Übertragung auf andere Daten, Umgebungen oder Ausfallszenarien ohne Test |

## Familien zur Bestwertzuordnung

- Sagittarius: sämtliche vorhandenen Varianten **intern** gegeneinander abgleichen; je vergleichbarer Daten-/Hardwareklasse nur den besten belegten Lauf hier freigeben.
- EPIC 9: STATUS NICHT VOLLSTAENDIG VERIFIZIERT; ein historisch erwaehnter Live-Demo-PASS ist kein Nachweis fuer einen vollstaendigen End-to-End-PASS. Bis zum Abgleich der Originalberichte keine Kunden-PASS-Aussage und keine EPIC-9-Bestwertfreigabe. enwik9 separat pruefen: vollstaendige Wiederherstellung, vorbereitete Empfaengererkennung und tatsaechlichen Wire-Transfer unterscheiden.
- Matrix / Forward-Inverse: Roundtrip und kryptografische Integrität separat ausweisen.
- Recovery / Failover: Restore aus vorhandenen unabhängigen Daten und vollständige Rekonstruktion ohne Nutzlast strikt unterscheiden.
- Weitere Benchmark-Familien: erst nach vollständiger Inventur und Abgleich der als etwa 60 berichteten Benchmarks eintragen; Anzahl nicht als bereits geprüft darstellen.

## Aktueller Evidenzstand

Das vorhandene historische Forschungs-README beschreibt 2.369 Registerpositionen in 216 Gruppen. Diese sind **keine** 2.369 Benchmark-PASS. Die historische Hardware-/Zeit-/Wire-Zuordnung und eine vergleichbare Bestwert-Rangfolge sind dort ausdrücklich als offen ausgewiesen. Dieses Dokument ersetzt diese Prüfung nicht.

## Schutz- und Publikationsgrenze

Originaldaten, Rohberichte, Code, historische Fehlversuche und interne Manifestketten bleiben im privaten Rhodium-Tresor. Externe Kunden erhalten ausschließlich einzeln freigegebene, nachvollziehbare Leistungsbelege. Keine Veröffentlichung oder Kundenansprache ohne Belegabnahme und ausdrückliche Freigabe.
