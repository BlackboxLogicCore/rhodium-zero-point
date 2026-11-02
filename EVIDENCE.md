# Rhodium Germany — Technische Nachweise

Dieses Register enthält ausschließlich positiv dokumentierte Prüfungen mit klar begrenztem Aussageumfang. Es ist keine unabhängige Zertifizierung und keine allgemeine Leistungszusage.

## Lokal dokumentierter Doppel-Replay (12.10.2026)

- Prüfdaten: `enwik9-first-128MiB.bin`, 134.217.728 Byte (128 MiB).
- Zwei XZ-Pakete: 34.429.224 Byte und 35.314.196 Byte.
- Beide Pakete wurden laut lokalem Abschlussbericht jeweils mit zwei getrennten lokalen Validierungsprogrammen (A und B) rekonstruiert.
- Dokumentiertes Ergebnis: SHA-256 von Original und Rekonstruktion jeweils identisch; rekonstruierte Länge jeweils 134.217.728 Byte.
- Geltungsbereich: lokaler Replay unter den dokumentierten Bedingungen. Der Vergleich der Nutzlastgrößen ist kein Nachweis der gesamten Übertragungskosten.
- Interne Belegreferenzen: `13_LOKALER_DOPPEL_REPLAY` und `14_LOKALER_DOPPEL_REPLAY_BASELINE`, jeweils mit SHA-256-Manifest, laut `15_ABSCHLUSS_STATUS_20261012.txt`.

## Dokumentations- und Prüfstatus

Der lokale Registerstand vom 12.10.2026 enthält 10.083 Berichtseinträge, 8.308 eindeutige Berichtsdatei-SHA-256 und 1.737 Testgruppen. Diese Zahlen sind **keine** Zahl unabhängig bestätigter Benchmarks. Insbesondere werden 1.438 nur als PASS gemeldete Gruppen nicht pauschal als verifiziert veröffentlicht.

Weitere positive Prüfungen werden erst mit zugeordnetem Originalbeleg, Prüfumfang, Ergebnis und Integritätswert aufgenommen. Fehlversuche und unbestätigte Aussagen gehören nicht in die Erfolgsübersicht. Interne Rohdaten und geschützte Box-Implementierungen werden nicht veröffentlicht.

Quelle für den hier beschriebenen lokalen Prüfstand: `D:\Rhodium-Germany\BEWEISE-ZENTRAL-20261011\00_BENCHMARKS_ZUSAMMENGEFUEHRT\15_ABSCHLUSS_STATUS_20261012.txt` und `08_ZUSAMMENFUEHRUNG_STATUS.json` (lokale Prüfprotokolle, nicht extern zertifiziert).
