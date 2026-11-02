# Ergänzende Nachweisprüfung

Weitere historische Prüfergebnisse werden nur mit dokumentiertem Geltungsbereich veröffentlicht. Private Rohdaten und Implementierungen bleiben geschützt.

## Zusätzliche historische Roundtrip-Nachweise

| ID | Prüfgegenstand | Dokumentiertes positives Ergebnis | Grenze |
|---|---|---|---|
| K26 | Mama Golden Roundtrip | 128 MiB, Cold 67.737.497 Byte, Warm 11.270 Byte; bitidentischer Restore berichtet | Lokaler Golden-Test; Warm mit Wiederverwendung |
| K27 | Kaggle-Datensatz | 698.914 Byte, Restore-SHA-256 identisch, Empfänger-ACK; PASS_LOCAL_ROUNDTRIP | Keine unabhängige Kaggle-Zertifizierung |
| Z01 | Automotive FAST75 | 75/75 Roundtrips, 0 gemeldete Fehler | Öffentliche Beispieldaten, keine Sicherheitszulassung |
| Z21 | Externe GitHub-Runner | 1 GiB und 256 MiB, PASS_REAL_ROUNDTRIP laut Originalberichten | Externe Runner sind kein unabhängiges Prüflabor |

Quelle: Rhodium-Gesamtinventur-2026-10-22.md. Historische positive Berichte, nicht in diesem Commit neu ausgeführte Tests.
