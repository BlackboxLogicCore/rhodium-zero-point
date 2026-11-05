# R9: Neue Eingaben und Cache-Aufteilungen

Privater Forschungsstand vom 05.11.2026. Anschluss an R8, Parent-Commit 26aef48a3f8800fd7aec14605b92eac83f6b5b5d. Der Versuch ist abgeschlossen; keine produktive Übernahme.

## Entscheidung

Die feste R8-Kalibrierung erfüllt die hier geprüfte Cache-Konsistenzanforderung nicht vollständig. Sie bleibt ein Diagnoseinstrument. Ein allgemeiner Einsatz als Reparatur ist durch diesen Versuch nicht gerechtfertigt.

Hypothese vor dem Lauf: Die unveränderte R8-Kalibrierung erhält bei neuen öffentlichen Eingaben sowohl die Präfixwerte nach einem zusätzlichen Token als auch die Rechenwerte bei Cache-Aufteilung. Als explizites Forschungsziel für Cache-Vergleiche war max_abs <= 0.0001 gesetzt. Das ist ein vorab gewähltes Prüfkriterium, keine universelle Fehlertoleranz.

## Tatsächlich ausgeführt

Drei neue öffentliche Prompts wurden mit dem dynamischen R7-Gewichtsverweis und dem unveränderten R8-Kontrollgraphen gerechnet. In R9 erfolgte keine Neukalibrierung und keine Änderung eines Modellgraphen. Deutsch: Kennwort BIRKE; Englisch: zwei plus drei; Deutsch: vorgegebener Gesprächsverlauf mit Testwort WOLKE. Exakte Texte, Chat-Template, Token-IDs und zusätzliches Token stehen im archivierten Bericht. Die Eingaben haben 30, 22 und 46 Token.

Gemessen wurden jeweils die 49.152 Float32-Logits an der **letzten ursprünglichen Präfixposition**. Anders als im ursprünglichen R8-Versuch werden hier nicht alle vorherigen Positionen verglichen. Vergleiche: volle Eingabe gegen Eingabe plus ein Token; volle Eingabe gegen Cache-Aufteilung nach dem ersten Token, in der Mitte und Token für Token. Cache-Formen, Positionen, Aufteilungssummen und endliche Ergebniswerte werden im Treiber geprüft.

| Neue Eingabe | R8: Zusatz-Token, max_abs | R8: zwei Aufteilungen | R8: Token für Token, max_abs | R8: Token für Token gleicher Top-1 |
| --- | ---: | --- | ---: | --- |
| Deutsch/Kennwort | 0 | beide bytegleich | 4.578824996948242 | ja |
| Englisch/Rechnung | 0 | beide bytegleich | 3.587752342224121 | nein |
| Deutsch/Gesprächsverlauf | 0 | beide bytegleich | 1.1228094100952148 | ja |

Damit sind bei R8 alle drei geprüften letzten Präfixpositionen nach Erweiterung bytegleich. Sechs von neun Cache-Vergleichen sind bytegleich und innerhalb des Zielwerts; drei Token-für-Token-Vergleiche verfehlen ihn. Acht von neun Cache-Vergleichen erhalten Top-1. Identische Top-1 allein bedeutet keine identische Verteilung.

Beim dynamischen Modell sind alle neun Cache-Vergleiche außerhalb des Zielwerts (max_abs 4.5950 bis 8.3462); nach zusätzlichem Token liegen die drei Unterschiede bei 3.2694, 3.8998 und 4.7649. Gegenüber dem dynamischen Ausgangsmodell ändert der feste Graph außerdem bei zwei von drei vollen Eingaben Top-1. Dies ist ein nachgewiesener Unterschied, keine Bewertung der sprachlichen Richtigkeit eines der Modelle.

Der verbleibende Fehler bei Token-für-Token-Verarbeitung ist **nicht** erklärt. Ein weiterer gezielter Vergleich der Inferenzpfade für Sequenzlänge 1 und größere Sequenzen sowie der Laufzeitoptimierung ist erforderlich. Aus dieser Messung allein wird keine Schuldzuweisung an Cache-Code, Modellgewichte oder Laufzeit abgeleitet.

## Prüfungen und Ressourcen

Echter Windows-CPU-Lauf: sechs Modell-/Eingabekombinationen, 30 gespeicherte Ergebnisarrays zu je 196.608 Byte. Treiber 12.6314 s einschließlich Verifikation und Setup; Watchdog 12.9033 s, Exit 0, kein Guard-Abbruch. Geringster gemeldeter freier physischer Speicher 745.201.664 Byte. Der Watchdog überwachte ausschließlich den selbst gestarteten Kindprozess mit 120-s-Grenze und Speicher-/Plattenreserven.

Ein unabhängiger Node-Verifier las alle 30 Arrays erneut, prüfte ihre Hashes und berechnete Bytegleichheit, maximale Abweichung, Top-1 und Kriterienauswertung erneut. Status PASS_RECORDED_BYTES_AND_METRICS_ONLY bedeutet erfolgreiche Belegprüfung, nicht bestandene Modellabnahme. Es wurde keine zweite neuronale Laufzeit ausgeführt.

Python verpackte die Originalquellen und JSON-Belege und las alle ZIP-Mitglieder byteweise/SHA-256 zurück. Ein separater Node-Prüfer bestätigte anschließend 38 referenzierte Objekte, zwei kanonische Untermanifeste, Root und Archivhash. Der Archivtransfer nach GitHub wurde über den nativen Git-Blob-SHA-1 zusätzlich abgeglichen; SHA-256 bleibt der Integritätsnachweis im Manifest. Keine Signatur erfunden: PARTIAL / UNSIGNED.

Nach dem Lauf sind Originalmodell, R8-Kontrollgraph und OwnerAgentV2/server.py unverändert gehasht; keine eigenen Probeprozesse verbleiben. Windows wurde frisch online gelistet; ADB devices -l blieb leer. Keine Portsuchen oder Kopplungsumgehung.

## Belege

[RHODIUM-HELD-OUT-CACHE-R9-20261105.zip](RHODIUM-HELD-OUT-CACHE-R9-20261105.zip) enthält vier Werkzeuge und vier originale JSON-Belege einschließlich aller Eingaben/Parameter. Der zusätzliche unabhängige Manifestprüfer und dessen Ergebnis liegen daneben. Die 30 binären Logitarrays und alle Modellgewichte bleiben ausschließlich unter D:\Rhodium-Tests\OWNER-SMALL-MODEL-20261105-R1\probe-r9 beziehungsweise dem bestehenden model-Ordner. Pfade, Größen und Hashes sind maschinenlesbar verzeichnet. Die kleinen Modellansichten benötigen weiterhin die Originalgewichte.

ZIP: 15.516 Byte; SHA-256 2f9a91862648069e21a5b4beacb5d9640fa1fb4649909473ab68f7f8404a10ef.
Root: 6d4aae163c7d17535852cdabbe34d22a4905d13e04d5b3cb40cb6dda40fe1764.
Parent-R8-Root: c5019cec9218ee452671177056f1bbe4fff1cd98510840243a62099f2b416444.
Die kanonische Serialisierung ist in MANIFEST.json angegeben; Prüfsummen sind keine Zugangsschlüssel.

Keine neuen Antworttexte generiert, kein HTTP-/Browser-Endtest, keine deutsche Dialogabnahme. Der eingespeiste Gesprächsverlauf ist ein öffentlicher Testinput, kein durch dieses Modell geführtes Gespräch. Eigentümerdaten, produktive Dienste, Arbeiterbox und geschützter Kern wurden nicht verändert. Echte Geräte-, Laptop-aus-, Ausfall-, Eigentümerzugangs- und Sicherungs-/Wiederherstellungsabnahmen sowie historische Vollständigkeit bleiben offen. Der fertige Versuch soll nicht unverändert wiederholt werden.
