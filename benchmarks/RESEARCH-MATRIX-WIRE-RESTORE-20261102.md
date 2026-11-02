# Rhodium Germany – Forschungs-Matrix für Übertragung und Wiederherstellung

Stand 2026-11-02. **Read-only-Quellcodeprüfung**, kein neu ausgeführter Test. Kein Kern, keine bestehenden Tests und keine Baselines verändert.

## Matrix der tatsächlich vorhandenen Pfade

| Pfad | Eingabe/Empfänger | Erfolgsbeleg | Bekannte Grenze | Forschungshebel |
|---|---|---|---|---|
| Z9 eingefrorener Prototyp | 1 MiB, vorinstallierter Generator + 87 Byte Wissen | [Actions 38023233531](https://github.com/BlackboxLogicCore/rhodium-zero-point/actions/runs/38023233531), SHA256/Byteidentität PASS | 9 logische Bits, 2 physische Paketbytes; keine Netzwerkoverheadmessung; kein originaler BOSS | Empfängerwissen und Trigger getrennt bilanzieren |
| Z9 drei Datenklassen | Ein festgelegter `one_case`-Pfad für drei generierte Eingabeklassen | Testprogramm vorhanden: `benchmarks/run_frozen_9bit_variants.py` | `actual_wire_payload_bits_measured: false`; Generatoren/Seeds vorinstalliert | pro Fall physische Gesamtbytes, Zustand und Zeit erfassen |
| Z9 Fixed-Path-Suite | Baseline + drei unterschiedliche generierte Eingaben | `tests/fixed_path_evidence_suite.py` vorhanden | kein Original-BOSS, kein echter enwik9-Lauf | identische Referenz und Vergleichsdaten, echte Laufbelege abgleichen |
| Real-BOSS-Gate | Originaldaten und echte externe BOSS-Implementierung | `tests/boss_9bit_real.py` vorhanden | benötigt `BOSS_REAL_CMD`, Originaldatei und gemessene Runtime-Evidence | nur mit authentisch vorhandener Implementierung prüfen |
| Z8/Z1/Z0 | Varianten für identische, vorab vereinbarte Empfängerzustände | **noch kein geprüfter Messlauf in dieser Matrix** | bei Z0 muss die Wahl des Zustands anderweitig eindeutig sein; keine beliebigen unbekannten Daten ohne Informationsquelle | unter identischen Bedingungen getrennte Forschungsfälle erstellen |

## Messvektor je Fall

`M=(original_sha256,restored_sha256,byte_equal,original_bytes,wire_payload_bits,wire_control_bits,wire_metadata_bits,physical_wire_bytes,receiver_preinstalled_bytes,receiver_preinstalled_sha256,restore_ms,peak_ram_bytes,cleanup_pass,source_commit,test_run_url)`.

**Akzeptanz:** (1) identische Bytes und SHA-256, (2) tatsächliche Gesamtübertragung inklusive Header/Steuerung gemessen, (3) vorbereiteter Empfängerzustand ausdrücklich ausgewiesen, (4) gleiche Hardware/Daten für Vergleich, (5) zwei unabhängige PASS vor Übernahme. Fehlende Messwerte sind UNKNOWN, nicht Null.

## Entscheidungsmatrix

- **Cold / unbekannt:** alle zur Rekonstruktion erforderlichen Informationen zählen; minimaler Trigger allein ist keine Kompression.
- **Warm / bereits vorhanden:** Übertragung von Referenz/Trigger kann sehr klein sein; Kosten und Herkunft des vorbereiteten Zustands separat ausweisen.
- **Z0:** nur sinnvoll, wenn beide Seiten denselben nächsten Zustand deterministisch aus bereits gemeinsam bekanntem Zustand ableiten. Für frei wählbare neue Nachrichten sind 0 Bits ohne zusätzliche Informationsquelle nicht ausreichend.
- **P=0:** eingefrorene Referenz niemals überschreiben; Verbesserung nur nach gemessener Regression-/Integritätsprüfung übernehmen.

**Konkreter nächster Forschungsauftrag:** Den unabhängigen Messadapter um die vorhandenen Pfade legen, der die tatsächlichen Wire-Bytes und den Zustand protokolliert. Keine Änderungen an den eingefrorenen Programmen. Die GitHub-Workflows können danach für den Adapter erweitert werden; die vorhandenen Workflows sind keine Messbelege für Z8/Z1/Z0.
