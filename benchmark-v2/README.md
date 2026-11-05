# Rhodium Master Benchmark V2 — private Forschungs-Pipeline

Status: **Testinfrastruktur angelegt; Rhodium-End-to-End-PASS noch nicht nachgewiesen**.

Diese Pipeline läuft auf GitHub-hosted Runnern und benötigt keinen freien Speicher auf C: oder D:. GitHub Actions erzeugt temporäre Daten; Artefakte werden mit begrenzter Aufbewahrungszeit gespeichert. Kosten, Runner-Quotas und verfügbare Speicherkapazität hängen vom GitHub-Tarif ab. Workflow ist nur manuell startbar (`workflow_dispatch`).

## Messfamilien und Gate
| ID | Familie | Gate |
| --- | --- | --- |
| F01 | Datenintegrität/Streaming | 2 unabhängige PASS, Eingabe-/Ausgabe-SHA256, Bytevergleich |
| F02 | 1/10/100 MiB/1 GiB | Nur nach gemessener Rekonstruktion durch echte Box; Größen gestaffelt |
| F03 | Cold/Warm-Übertragung | Bytes inklusive Metadaten, Zustand Empfänger dokumentieren |
| F04 | Seed/9-Bit/Wiedererkennung | Externe Voraussetzungen und Zielkatalog ausdrücklich dokumentieren |
| F05 | Recovery/Failover | Echte Unterbrechung, RTO/RPO, Datengleichheit |
| F06 | Authentifizierung/Isolation | Negative Tests, Zugriffsschutz, Kundentrennung |
| F07 | Determinismus/Replay | Wiederholte Ausführung mit identischer Umgebung |
| F08 | Autonomie | Arbeiterbox ohne Mama-/Forschungsbox |
| F09 | Erweiterungen | Kern-SHA vor/nach identisch; separate signierte Freigabe |
| F10 | Performance | Median, p95, p99, Hardware/Runner, Warm-up, Wiederholungen |

**Kein Ersatz durch Simulation:** Der mitgelieferte Python-Runner testet ausschließlich die GitHub-Testinfrastruktur und synthetische Streaming-Integrität. Er testet NICHT die proprietäre Rhodium-Box. Für F02–F10 muss ein gesonderter autorisierter, nicht öffentlicher Rhodium-Testadapter eingebunden und doppelt geprüft werden.

## Forschungsbox-Nachrüstung
Erkannte Lücken werden nur als private Änderungsanforderungen aufgenommen: Nachweis → isolierter Prototyp → 2× PASS → Eigentümerfreigabe → kontrollierte Übernahme in Mama → getrennte Freigabe für Arbeiterbox. Kein selbstständiges Verändern der Kundenbox, keine Secrets in Logs, keine automatische öffentliche Veröffentlichung.

Historische Beweise bleiben archiviert und werden nicht durch neue Messwerte überschrieben. Nur separat freigegebene externe Kennzahlen dürfen in das öffentliche Nachweisregister übertragen werden.
