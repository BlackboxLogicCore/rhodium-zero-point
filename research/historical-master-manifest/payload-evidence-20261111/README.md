# Historische Wiederherstellungsbytes, 11. November 2026

Der Windows-Lauf prüfte die Dateireferenzen des gepinnten Kettenaudits V1.3. Von 1.156 referenzierten Phasen stimmten 918 am wiedergefundenen Restore-Pfad bytegenau mit der jeweiligen erhaltenen Originaldatei überein. Der SHA-256 entsprach zugleich dem gepinnten historischen Bericht. 148 Wiederherstellungsdateien fehlten weiter. 90 vorhandene Restore-Referenzen überschritten das gesetzte Dateilimit von 16 MiB. Die 90 Referenzen summieren sich auf 6.890.272.792 Bytes. Sechs Phasen ohne Restore-Referenz sind außerhalb der 1.156.

Bei sechs fehlenden Restore-Phasen konnten drei verschiedene erhaltene Originaldateien aus dem jeweiligen Lauf gefunden werden. Alle drei stimmten mit den historischen SHA-256 überein. Die Wiederherstellungsdateien dieser Phasen fehlen weiter.

Der erste Prüfer stoppte an einer Kettenzeile ohne Parent. Die Korrektur überspringt Einträge ohne Restore-Pfad vor der Parent-Auswertung und wurde mit einer lokalen Testdatei geprüft. Der erste Zusatzcheck leitete den Originalpfad aus einem alten Restore-Pfad ab und scheiterte. Die korrigierte Variante bindet den Pfad an den gepinnten Parent des Laufs.

Der Hauptlauf las 119.477.424 Nutzbytes in 17.420 ms. Der Zusatzcheck las 201.326.592 Originalbytes in 253 ms. Beide Messungen betreffen bestehende Dateien. Es wurde kein Restore ausgeführt. Die Berichte sind unsigniert und enthalten keine Aussage zum vollständigen Netzwerkverkehr.

Private Windows-Nachweise liegen unter `D:\Rhodium-Tests\MASTER-MANIFEST-20261102\PAYLOAD-EVIDENCE-20261111-RUN2`.
