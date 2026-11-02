# Rhodium Germany – Master-Evidenzindex (intern)

Stand: 2026-11-02. Dieser Index verweist auf vorhandene Prüfberichte; er ist **kein** vollständiger C:/D:-Scan und kein öffentliches Leistungsversprechen. Keine Originaldaten, Algorithmen oder lokalen absoluten Pfade öffentlich teilen.

## Nachweis A: Chain Audit V1.3

Quelle (nur intern): `CHAIN-AUDIT-V1-3-VERIFICATION.json` im bestehenden Master-Manifest-Bestand.

- Audit-Root-SHA-256: `6cbcc467ca97321562eb4eb55e7f4ec083c15b09d5fd7d8043ae914bb27d4c54`
- 716 byte-identische Auditdateien; 708 Parent-Hashes passend, 2 ungültige JSON, 1 veränderte Quelle übersprungen.
- 1.116 konsistente deklarierte Pfad-Zähler, 34 Sibling-Kandidaten-Zähler, 6 indexierte Kandidaten-Zähler, 6 Replay-Prüfungen (kein Live-TCP).
- 1.008 Restore-Metadaten vorhanden, 148 fehlende Restore-Metadaten, 6 ohne Referenz.
- Child-Snapshot: 3.468 Objekte, 3.468 aktuelle Audit-Pins passend, Root-SHA-256 `bb5a6eb148c09804f29805438cfda972e33ac1949e415ef6ac94be24c1270168`, Status `PASS_HASH_CHAIN_ONLY`.
- 42 Fixture-Tests je lokalem Lauf; Windows-Fixtures 42 bestanden.
- Audit-Laufzeiten: 7.153 und 7.486 ms. Das sind Auditzeiten, **keine** Produkt- oder Übertragungsbenchmarks.
- Quelle: Commit `1a4d8346d443c924c2bdbf8911f134d278041209`.
- Gültigkeitsgrenze: Kein neuer End-to-End-Restore, keine vollständige Wire- oder Hardwaremessung, keine Produktfreigabe.

## Nachweis B: Historisches Register

Der historische Index beschreibt 2.369 Registerpositionen in 216 Gruppen. Diese Positionen sind nicht mit einzelnen Benchmarks oder PASS gleichzusetzen. Originale, Kopien und Varianten müssen nach bestehendem Hash und Test-ID abgeglichen werden.

## Inventar-Quellen, deren Existenz am 2026-11-02 im verbundenen Tresor bestätigt wurde

- `HISTORICAL-89-ROOTS-20261022.csv`
- `INDEXED-CHILD-CANDIDATES-VERIFIED-20261102.json`
- `REPORT711-WINDOWS-VERIFICATION-20261102.json`
- `CHAIN-AUDIT-V1-3-VERIFICATION.json`
- Verzeichnis `BEST-EVIDENCE-REGISTER`, daneben `Logs`, `Proof-Control`, `Seals`.

## Noch nicht abgenommen

Vollständige Inventur aller drei Original-/Familien-/Kundenablagen auf C: und D:, 400+ historische Benchmarkbehauptungen, Sagittarius-Bestwertvergleich, EPIC-9-End-to-End-PASS, unabhängige Kundenreproduzierbarkeit und Freigabe eines extern teilbaren Root-Manifests.

**Publikationsregel:** Ein Git-Commit-Hash beweist den Stand dieser Datei im Repository. Er ist nicht gleichbedeutend mit einem geprüften Leistungsbenchmark. Externe Nachweise müssen ihre konkrete Test-ID, Datenmenge, Prüfobjekt-Hash, Bedingungen und Ergebnis enthalten. Die privaten Quellen bleiben intern.
