# Rhodium Germany – Bereinigtes Nachweisregister (Arbeitsfassung)

**Regel:** Nur eindeutig zugeordnete, belegte Prüfergebnisse in der Nachweisrubrik. Keine Addition überlappender Register, keine Mehrfachnennung gleicher Evidence-SHA-256. Ungeprüfte Katalogpositionen werden nicht als PASS veröffentlicht. Keine Änderung oder Löschung privater Originale.

## Belegte historische Prüfberichte (Prüfgegenstand beachten)

| Prüfklasse | Überlieferter Befund | Abgrenzung |
|---|---|---|
| Cold/Warm Roundtrip | 578 unterschiedliche Berichtsinhalte mit gespeichertem Status `PASS_REAL_ROUNDTRIP` | Teilmenge von 711 unterschiedlichen Bericht-SHA-256; noch keine 578 unabhängig zertifizierten Benchmarks |
| Cross-Runner-Replay | 3 Berichte mit gespeichertem Replay-PASS | Teilmenge der 581 Cold/Warm-Berichte; Replay nicht mit End-to-End-Live gleichsetzen |
| Chain Audit V1.3 | 716 byte-identische Auditdateien, 3.468 passende Child-Snapshot-Pins | `PASS_HASH_CHAIN_ONLY`, kein Restore-PASS; Audit-Root SHA-256: `6cbcc467ca97321562eb4eb55e7f4ec083c15b09d5fd7d8043ae914bb27d4c54` |
| Boss-Massentest | 107.643 protokollierte PASS unter 107.672 Kandidaten | 29 ohne PASS/FAIL-Zählung; keine 107.643 Benchmarkfamilien |
| FastP0 | Je Lauf 103.193 protokollierte PASS unter 103.226 Kandidaten | 33 ohne PASS/FAIL-Zählung; Wiederholung separat, keine additive Zählung |

## Ausgeschlossen aus dem bestätigten PASS-Katalog

- 32er-Familie: 32 Positionen, alle `DOKUMENTIERT_NICHT_EXTERN_VALIDIERT`, Rohbeweise noch nicht zugeordnet.
- 29er Benchmarkkatalog: 29 Positionen, 18 family-Bezeichnungen; Katalogeintrag ist kein verifizierter PASS.
- 3.159 Zeilen im Originalregister `RHODIUM-BENCHMARKS.csv`: 3.157 unterschiedliche Evidence-SHA-256; darunter Verwaltungs-/Parserzeilen. Die Rohregister werden nicht als 3.159 bestandene Benchmarks ausgegeben.
- EPIC9: 25 Ergebnispositionen, kein belegter pauschaler End-to-End-PASS.
- 216 Testgruppen und 2.369 Dateipositionen: Bestandszahlen, keine unabhängigen Benchmarkzahlen.

## Deduplikationsstatus

**Eindeutige Berichtshashes im 711er Auszug:** 711; 714 dokumentierte Kopierpfade, also 3 zusätzliche Pfadzuordnungen, die nicht als eigene Berichte gezählt werden.

**Originales 3.159-Zeilen-Register:** 3.157 verschiedene Evidence-SHA-256, somit 2 Zeilen über der Anzahl eindeutiger Hashes. Ein Hash tritt dreifach auf. Vollständige fachliche Deduplikation nach Test-ID, Input-SHA, Empfängerzustand und Laufzeit ist nicht nachgewiesen. Deshalb werden hier keine erfundenen 60+ einzigartigen Benchmark-PASS ausgewiesen.

**Quellen:** Bibliotheksinventur `Rhodium-Gesamtinventur-2026-10-22.md`, `Rhodium-Inhaltsmatrix-2026-10-22.xlsx`, Originalregister `RHODIUM-BENCHMARKS.csv`, Chain-Audit-Originalbericht V1.3.

**Freigabestatus:** Interner Entwurf auf Research-Branch. Kein ungeprüfter Leistungsanspruch für Kunden.
