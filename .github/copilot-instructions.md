# Projekt-Leitplanken für Rhodium Germany Global IT

1. **Schutz des inneren Kerns:** Veröffentliche niemals interne Kern-Algorithmen, Byte-Strukturen, geheime Schlüssel oder private lokale Dateipfade. Exponiere nach außen ausschließlich SHA-256-Prüfsummen, ExitCode-0-Nachweise und freigegebene Manifeste.
2. **Kein eigenmächtiges Release:** Führe niemals `gh release create` oder externe Veröffentlichungen ohne ausdrückliche Freigabe aus.
3. **Qualitätsmaßstab P = 0:** Alle Prüfungen müssen deterministisch und fehlerfrei (ExitCode 0) abgeschlossen werden.
4. **Ehrliche Abgrenzung:** Kennzeichne Forschungsprüfstand-Nachweise und produktive Kunden-Piloten immer sachlich korrekt.
