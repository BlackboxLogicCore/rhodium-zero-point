# Rhodium Germany – internes Benchmark-Nachweisregister

**Stand:** 2026-10-11 · **Status:** Arbeitsregister, nicht zur Veröffentlichung freigegeben.

Dieses Register verweist auf vorhandene lokale Prüfberichte. Die hier notierten Zahlen sind **aus zuvor ausgelesenen lokalen Berichten** übernommen; die Originaldateien konnten in diesem Durchgang nicht erneut eingelesen werden, weil die Desktop-Verbindung derzeit offline ist. Eine neue unabhängige Bestätigung wird dadurch nicht ersetzt.

## Nachweisbestand – konkret zugeordnet

| ID | Versuch / Umfang | Bericht auf Rhodium-Tresor (Windows) | Protokolliertes Ergebnis | Freigabestatus |
|---|---|---|---|---|
| RG-001 | enwik9 1.000.000.000 B | `D:\Rhodium-Tests\HUTTER-LIVE-20261009\autotest-status.json` | LZMA6 .xz 230.153.052 B; SHA256 bitidentischer Roundtrip PASS | **INTERN / kein Rekord** |
| RG-002 | enwik9-Ausschnitt 100.000.000 B | `D:\Rhodium-Tests\FINAL-DECISION-20261009\report.json` | LZMA7 25.735.664 B; XML+LZMA7 inkl. 250-B-Header 25.669.054 B; Restore PASS | **INTERN / Teilmenge** |
| RG-003 | enwik9-Ausschnitt 32 MiB | `D:\Rhodium-Tests\ARCHITECT-OWN-32MB-20261009\report.json` | LZMA7 8.750.372 B; XML+LZMA7 inkl. Header 8.730.074 B; Restore PASS | **INTERN** |
| RG-004 | enwik9-Ausschnitt 8 MiB | `D:\Rhodium-Tests\ARCHITECT-OWN-20261009\report.json` | LZMA7 2.304.144 B; XML+LZMA7 inkl. Header 2.300.066 B; Restore PASS | **INTERN** |
| RG-005 | acht unabhängige 1-MiB-Blöcke | `D:\Rhodium-Tests\ADAPTIVE-STREAM-GATE-20261009\report.json` | Gate 2.526.451 B, durch Blocktrennung schlechter als solid 2.300.071 B; Restore PASS | **NEGATIV / nicht übernehmen** |
| RG-006 | 128 KiB Long-Range-Pilot | `D:\Rhodium-Tests\ULTIMATE-LONGRANGE-PILOT-20261009\report.json` | Eigenes Modell 53.791 B; LZMA7 42.100 B; Restore PASS | **NEGATIV / nicht übernehmen** |
| RG-007 | Zwei lokale Prüfpakete, 1.248 / 1.011 B | `D:\Rhodium-Tests\KAGGLE-QC-PROBETEST-20261010\report.json` | 872 / 500 B LZMA-Nutzlast; SHA256/P0 laut Bericht PASS | **LOKAL / kein Kaggle-Ergebnis** |
| RG-008 | 9-Bit-Katalogaktivierung, 1 GB Referenz | `D:\Rhodium-Tests\BOSS-9BIT-CATALOG-FULL-GREEN-20261010\report.json` | SHA256-Restore PASS bei **bereits vorhandenem** Empfängerpaket | **KEINE 9-BIT-ÜBERTRAGUNG UNBEKANNTER DATEN** |
| RG-009 | Zwei unabhängige Prüfpakete | `D:\Rhodium-Tests\FIXED-CHAIN-TWO-INDEPENDENT-20261010\report.json` | Restore PASS; neben 9-Bit-Trigger 872 / 500 B Nutzlast | **INTERN / Nachweisumfang beachten** |

**Prüfhinweise:**
- Zu RG-001 ist die ältere Datei `D:\Rhodium-Tests\HUTTER-LIVE-20261009\report.json` als möglicher **falscher Zwischenstand** bekannt: 70.187.964-B-Datei lieferte beim Entpacken nur 270.532.608 B, also **FAIL** für 1 GB. Nicht als Rekord oder PASS verwenden.
- Zu RG-002: Verbesserung gegenüber der 100-MB-Referenz = **66.610 B**. Die Methode wurde nicht als offizieller 1-GB-Hutter-Wettbewerbslauf bestätigt.
- Zu RG-008: Der Trigger verweist auf ein vorhandenes Paket. Er repräsentiert **nicht** eine verlustfreie freie Kompression von 1 GB auf 9 Bit.
- P=0 bezeichnet hier nur dokumentierte Prüfkriterien pro Test, **keine** absolute Fehlerfreiheit oder Angriffssicherheit.
- Lokale Prüfdaten sind **keine** offiziellen Kaggle-Ranglistenwerte.

## Weitere Quellen für die nächste Bestandserfassung

- `D:\Rhodium-Tests\BEST-BENCHMARKS-20261007.json`
- `D:\Rhodium-Tests\BEST-BENCHMARKS-AFTER-20260915.json`
- `D:\Rhodium-Tests\EPIC19-P0-BENCHMARK-V1.json`
- `D:\Rhodium-Tests\ARCHITECT-XML-MIX-BIANS-20261009\report.json`
- `D:\Rhodium-Tests\AIXCC-ISOLATED-20261009\` und `ARC-100-20261007\`
- `C:\Rhodium-Germany\BOXEN\03_FORSCHUNGSBOX\`

## Freigabe- und Duplikat-Gate

1. Originalquelle, Testparameter, Testprogramm und vollständige Artefakte vorhanden?
2. Eingabe-SHA256 und wiederhergestellte Ausgabe-SHA256 stimmen überein?
3. Nutzlast **einschließlich** Header, Wörterbüchern, Vorinstallation und anderen erforderlichen Ressourcen korrekt bilanziert?
4. Zwei **wirklich unabhängige** PASS-Prüfungen dokumentiert?
5. Testverbesserung gegen **vergleichbare** Referenz bestätigt?
6. Freigabemanifest ohne Quellcode oder Forschungsgeheimnisse vorhanden?
7. Bitidentische Duplikate erst nach Vergleich der Datei-SHA256 und Prüfung ihrer Verweise zur Bereinigung freigeben.

Bei ungeklärten Kriterien bleibt der Eintrag **INTERN / OFFEN**. Keine Veröffentlichung, kein Löschen und kein automatisches Ersetzen funktionierender Baselines.

**Nächste technische Voraussetzung:** Desktop Commander oder eine andere autorisierte Datei-/Shell-Verbindung muss wieder online sein, um weitere Originalberichte tatsächlich zu lesen.
