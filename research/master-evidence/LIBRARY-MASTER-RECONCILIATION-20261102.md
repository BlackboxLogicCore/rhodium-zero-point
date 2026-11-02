# Rhodium Germany – Historischer Masterbestand (intern, Quellenabgleich)

**Stand der Originalinventur: 22.10.2026; GitHub-Abgleich: 02.11.2026.** Dieser Index übernimmt bereits existierende Register aus der ChatGPT-Bibliothek und ist keine neue C:/D:-Vollinventur. Keine Rohdaten oder Quellcodes veröffentlicht.

## Verbindliche Quellregister

1. `Rhodium-Gesamtinventur-2026-10-22.md` (Library-ID `libfile_260ac0e2366c8191b5f6b7cfea6bf2e6`): 760 Bibliotheksdateien, 34 Ordner, 179.912 Laptopdateien, 70.494 Verzeichnisse in 89 Scanwurzeln, 29 Archive mit 1.927 Mitgliedseinträgen.
2. `Rhodium-Inhaltsmatrix-2026-10-22.xlsx` (Library-ID `libfile_b2fc4dbdced88191ba4a4f29a7b56903`): 16 Blätter, 6.740 Registerzeilen; Benchmark- und Evidenzregister getrennt.
3. Originalregister `Rhodium-germany.de/00_MASTER_INDEX/BENCHMARK_TABELLEN/RHODIUM-BENCHMARKS.csv`: 3.159 Zeilen, 3.157 verschiedene Evidence-SHA-256, 1.727 Zeilen mit numerischen InputBytes/WireBytes, 930 verschiedene Benchmark-Textwerte einschließlich leerer Namen. Dies sind keine 3.159 unabhängigen Tests.
4. Historisches Masterregister: 2.369 Dateien in 216 Gruppen; Berichtsauswertung: 711 unterschiedliche Bericht-SHA-256, 714 Pfadzuordnungen; Cold/Warm-Teilmenge: 581 Berichte (578 historisch als PASS_REAL_ROUNDTRIP gekennzeichnet, 3 Replay).
5. `Rhodium-Gesamturteil-Dossiers-2026-10-25.md` (Library-ID `libfile_71335a8f89408191a676fedaf21e425a`): drei Ablagen unter `RHODIUM-DREI-PAKETE`: privat 9 Dateien/51.181.045 Bytes; Tochter 8/13.119.024 Bytes; Kunde 4/1.926 Bytes. Diese sind Register, kein bestätigtes vollständiges Rohdatenbackup. Größere Originalablage `RHODIUM-GESAMTARCHIV-20261011/01_ORIGINALE`: 37.377 Pfade/11.508.644.686 Bytes (historischer Scanstand).
6. Chain Audit V1.3, Originalbericht `CHAIN-AUDIT-V1-3-VERIFICATION.json`: Audit-Root-SHA-256 `6cbcc467ca97321562eb4eb55e7f4ec083c15b09d5fd7d8043ae914bb27d4c54`; 3.468 Snapshot-Pins passend; `PASS_HASH_CHAIN_ONLY`.

## Weitere historische Registerwerte

- Benchmark-Katalog: 29 Positionen mit 18 family-Werten.
- 32er-Validierungsfamilie: 32 Prüfpositionen, ausdrücklich nicht extern validiert.
- Boss-Massentest: 107.643 historisch protokollierte PASS unter 107.672 Kandidaten, 29 ohne PASS/FAIL-Zählung.
- FastP0: 103.193 PASS bei 103.226 Kandidaten je Lauf, 33 ohne PASS/FAIL-Zählung; zweiter Lauf separat.
- EPIC9: 25 Ergebnispositionen im historischen Ergebnisverzeichnis, kein pauschaler End-to-End-PASS.
- 400+ behauptete Benchmarks: erst durch Zuordnung von Original-Test-IDs, Eingaben und Hashes bestätigbar; nicht als Zahl unabhängiger Prüfungen ausgeben.

## Abgleich und Kundenfreigabe

Die Bestände sind **überlappend**. Nicht addieren. Für jede freigegebene Leistungszahl Original-EvidenceSHA256, Test-ID, Messgrenze, Eingabegröße, WireBytes, Ergebnis und vorbereitete Empfängerdaten separat zuordnen. Ein Commit-SHA weist nur den Dokumentstand nach, kein Benchmark-PASS.

**Status:** Bibliotheksinventur wiedergefunden und hier konsolidiert. Live-C:/D:-Abgleich, Vollbackup-Wiederherstellungsprüfung, Sagittarius-Bestwerte und externe Kundenfreigabe stehen gesondert aus. Keine Originaldaten kopiert.
