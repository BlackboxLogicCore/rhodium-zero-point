# Rhodium Benchmark V2 — Familienmigration und Forschungs-Gates

Stand: 2026-11-05. Diese Datei beschreibt den **Sollzustand**, nicht einen bereits absolvierten Produkttest.

## Historischer Katalog
Die öffentliche Nachweissammlung unter `BlackboxLogicCore/rhodium-kaggle-public-gate` dokumentiert:
- 62 unterschiedliche Prüfzwecke und eine zusätzliche Profilübersicht
- 22 Messprofile
- 25 Best-of-Datenfälle
- 29 historische Familienregistereinträge

Diese Register **überlappen**. Ihre Zahlen dürfen nicht addiert oder als 138 unabhängige PASS dargestellt werden. Die Originalregister bleiben unverändert. Jeder historische Fall wird anhand eindeutiger ID, Eingabehash, Testzweck, Plattform und Ausführungszeit einer V2-Familie zugeordnet; ein historischer PASS wird nicht automatisch zum V2-PASS.

## Neue V2-Prüfmatrix
| Familie | Kontrolllauf | echter Produktnachweis | Forschungsbox-Aufrüstung bei FAIL |
| --- | --- | --- | --- |
| F01 Streaming/Integrität | synthetische 1/10 MiB, zweimal | echte Datenverarbeitung, unabhängiger Bytevergleich | Puffer- und Hashpfad isoliert prüfen |
| F02 Wiederherstellung | nicht vorhanden | 1/10/100 MiB, 1 GiB gestaffelt, je 2× | Wiederherstellungsadapter isoliert prüfen |
| F03 Cold/Warm | nicht vorhanden | Sender-/Empfängerzustand und Wire-Bytes | Protokollmessung ergänzen |
| F04 Seed/9 Bit | nicht vorhanden | alle vorhandenen Zielvoraussetzungen offenlegen | Wiedererkennung getrennt verifizieren |
| F05 Failover | nicht vorhanden | echte Störung, RTO/RPO, SHA | Wiederanlauf-Container entwickeln |
| F06 Security | nicht vorhanden | Negativfälle, Token- und Mandantentrennung | Gateway/Policy-Container entwickeln |
| F07 Replay | nicht vorhanden | zweimal deterministisch bei gleicher Eingabe | Replay-Adapter isolieren |
| F08 Autonomie | nicht vorhanden | ohne Mama/Forschung, externer Runner | Start-/Betriebsgate entwickeln |
| F09 Erweiterungen | nicht vorhanden | Kern-SHA unverändert vor/nach Erweiterung | getrennten Docking-Container entwickeln |
| F10 Performance | Infrastrukturzeiten nur Kontrollwerte | Median/p95/p99 und Hardwaredaten | Messadapter und Hot-Path separat prüfen |

## Freigabeprotokoll
1. Neue Ergebnisse werden mit run_id, UTC-Zeit, Input-/Output-Hashes, Bytevergleich, Umgebung und Messgrenzen gespeichert.
2. Zwei voneinander getrennte PASS sind erforderlich, bevor ein Ergebnis für eine interne Produktfreigabe vorgeschlagen wird.
3. Forschungsbox erhält nur **private** Lückenberichte. Änderungen erfolgen als getrennte Prototypen, niemals direkt im unveränderlichen Arbeiterbox-Kern.
4. Freigabe nur mit Schlüssel- und Eigentümerfreigabe, dann kontrollierter Übernahme. Kundendaten bleiben von der Forschung getrennt.
5. Öffentliche Veröffentlichung ist ein eigener manueller Freigabeschritt. Keine automatisierte Veröffentlichung privater Reports.

## Ausführungsgrenze
GitHub-hosted Runner haben keinen automatischen Zugriff auf den lokalen Windows-Tresor, die privaten C:/D:-Bestände oder die proprietäre Box. GitHub Actions muss im privaten Repository aktiviert und der Workflow manuell gestartet werden. Der erste Lauf beweist nur die Funktionsfähigkeit des Testgerüsts. Keine automatischen Nachrüstungen ohne Prüfung.
