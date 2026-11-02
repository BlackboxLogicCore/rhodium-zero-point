# Rhodium Germany – PASS-Nachweise (Ergebnisübersicht)

Stand: 02.11.2026. Private, extern vorzeigbare **Ergebnisübersicht ohne Offenlegung des internen Kerns**. Nur dokumentierte erfolgreiche Prüfungen; kein Quellcode, keine Geheimnisse, keine Kundendaten. Die Belege sind über die angegebenen Verweise für berechtigte Repository-Nutzer zugänglich. Diese private GitHub-Datei ist **keine öffentliche Freigabe**.

## A. Direkt über GitHub Actions bestätigter Testlauf

| Kennung | Prüfung | Dokumentiertes PASS-Ergebnis | Direktbeleg | Geltungsbereich |
|---|---|---|---|---|
| RG-GHA-001 | Eingefrorene 9-Bit-Referenz mit vorbereitetem Empfängerwissen | GitHub Actions: `completed / success`; im eingefrorenen Baseline-Manifest: 1.048.576 Bytes original/wiederhergestellt, SHA-256 und Bytegleichheit PASS | [Actions-Lauf 38023233531](https://github.com/BlackboxLogicCore/rhodium-zero-point/actions/runs/38023233531), [eingefrorenes Manifest](FROZEN-9BIT-BASELINE-V1.json) | 9 logische Triggerbits (physisch 2 Bytes gepolstert); Empfängerwissen und Generator bereits vorhanden. Der Test belegt den definierten Referenzablauf, nicht die Übertragung unbekannter Daten allein in 9 Bit. |

## B. Positive lokale Prüfberichte – Fundstellen dokumentiert

Diese Einträge stammen aus dem [internen Nachweisregister](BEST-EVIDENCE-REGISTER-20261011.md). Sie sind **historisch als PASS protokolliert**, ihre lokalen Original-Reports wurden für diese GitHub-Aktualisierung **nicht erneut eingelesen**. Die Fundstellen sind für die spätere unabhängige Nachprüfung angegeben; sie sind keine öffentlich erreichbaren Downloadlinks.

| Kennung | Test und Datenmenge | Dokumentiertes erfolgreiches Ergebnis | Originalbeleg auf Eigentümer-System |
|---|---|---|---|
| RG-001 | enwik9, 1.000.000.000 Bytes | LZMA6-Roundtrip SHA-256 bitidentisch PASS; Archiv 230.153.052 Bytes | `D:\Rhodium-Tests\HUTTER-LIVE-20261009\autotest-status.json` |
| RG-002 | enwik9-Teilmenge, 100.000.000 Bytes | Restore PASS; XML+LZMA7 25.669.054 Bytes inklusive dokumentiertem Header | `D:\Rhodium-Tests\FINAL-DECISION-20261009\report.json` |
| RG-003 | enwik9-Teilmenge, 32 MiB | Restore PASS; XML+LZMA7 8.730.074 Bytes inklusive Header | `D:\Rhodium-Tests\ARCHITECT-OWN-32MB-20261009\report.json` |
| RG-004 | enwik9-Teilmenge, 8 MiB | Restore PASS; XML+LZMA7 2.300.066 Bytes inklusive Header | `D:\Rhodium-Tests\ARCHITECT-OWN-20261009\report.json` |
| RG-007 | Zwei lokale Prüfpakete, 1.248 und 1.011 Bytes | SHA-256/Integritätsprüfung und Restore laut lokalem Bericht PASS | `D:\Rhodium-Tests\KAGGLE-QC-PROBETEST-20261010\report.json` |
| RG-008 | 9-Bit-Katalogaktivierung, 1-GB-Referenz | SHA-256-Restore PASS bei bereits vorhandenem Empfängerpaket | `D:\Rhodium-Tests\BOSS-9BIT-CATALOG-FULL-GREEN-20261010\report.json` |
| RG-009 | Zwei lokale Prüfpakete | Restore PASS; zusätzlich zum Trigger wurden 872 bzw. 500 Bytes Nutzlast übertragen | `D:\Rhodium-Tests\FIXED-CHAIN-TWO-INDEPENDENT-20261010\report.json` |

## Prüfbarkeit und Schutz

- Die **GitHub-Actions-Referenz** belegt einen erfolgreichen Workflow-Lauf; der genaue technische Geltungsbereich ist im Manifest beschrieben.
- Die **lokalen PASS-Berichte** sind Fundstellen aus früheren Prüfungen. Für eine unabhängige Abnahme werden die jeweiligen Originaldateien, Eingabe-/Ausgabe-Hashes, Testparameter und gegebenenfalls ein zweiter unabhängiger PASS benötigt.
- Die Ergebnisübersicht offenbart weder proprietäre Algorithmen noch interne Matrixstruktur, Schlüssel oder Empfängerpakete.
- Für externe Empfänger wird später ein **separates freigegebenes Nachweispaket** mit nichtgeheimen Prüfdaten erstellt. Keine automatische Veröffentlichung und keine Behauptung allgemeiner Fehlerfreiheit oder Zertifizierung.

Weitere positive Testfamilien werden erst nach Zuordnung zu einem tatsächlich lesbaren Originalbeleg ergänzt.
