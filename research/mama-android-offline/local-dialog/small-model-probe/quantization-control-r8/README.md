# R8: Kontrollierter Gegenversuch zur dynamischen Aktivierungsquantisierung

Privater Forschungsstand vom 05.11.2026. Ergebnis: PASS_SINGLE_PREFIX_INTERVENTION_STRUCTURE_AND_BYTES_ONLY. Kein produktiver Einsatz, keine allgemeine Modell- oder Geräteabnahme.

## Gemessene Änderung

Auf dem frisch erreichbaren Windows-Rechner Rhodium-Germany-Tresor wurde derselbe öffentliche englische 30-Token-Präfix wie in R4/R7 einmal allein und einmal mit zusätzlichem Token 504 geprüft. Das Originalmodell und ONNX Runtime 1.31.1 blieben unverändert. Ein abgeleiteter Forschungsgraph hält an allen 120 DynamicQuantizeLinear-Stellen gemeinsam Skalen und Nullpunkte auf den am Ausgangspräfix gemessenen Werten fest. Jede Stelle wird durch zwei skalare Constants und ein QuantizeLinear ersetzt.

| Prüfung | Ursprünglicher dynamischer Graph | Kontrollgraph |
| --- | --- | --- |
| Maximaler absoluter Unterschied der ersten 30 Logitpositionen | 19.609238862991333 | 0 |
| Positionen mit geändertem Top-1-Token | 9 von 30 | 0 von 30 |
| Ausgangslogits gegenüber R7 | identischer Referenzstand | direkt bytegleich |
| Präfixbytes vor/nach zusätzlichem Token | unterschiedlich | direkt bytegleich |

Der gemeinsame SHA-256 der Kontrollausgaben und der ursprünglichen Ausgangsausgabe lautet aad3b38f5aa86f03bff29aaff8840b51a1fac260eb365ab7225af34d92fb33bd. Jede geprüfte Logitdatei enthält 5.898.240 Byte (1 × 30 × 49.152 Float32). Die instrumentierte Originalausgabe entspricht exakt beiden R7-Referenzhashes. Die Messung meldete 118 geänderte Skalen und 101 geänderte Nullpunkte; diese Zählung wurde nicht unabhängig aus gespeicherten erweiterten Parameterarrays rekonstruiert.

Damit trägt die eingabeabhängige Aktivierungsquantisierung in diesem kontrollierten Fall kausal zur zuvor beobachteten Präfixabweichung bei. Welcher Anteil allein auf Skalen oder Nullpunkte entfällt, wurde nicht getrennt geprüft. Eine feste Kalibrierung auf einem Präfix ist keine freigegebene Reparatur für andere Eingaben.

## Durchgeführte Prüfungen

Sechs synthetische Graph-Umschreibtests auf Windows: PASS, 0.017 s. Echter CPU-Gegenversuch: Exit 0, 4.3333 s einschließlich Verifikation und Modellarbeit. Watchdog: 4.6498 s, kein Guard-Abbruch, geringster gemeldeter freier physischer Speicher 540.995.584 Byte. Nur der eigene Kindprozess wurde überwacht; nach Abschluss keine eigenen Probeprozesse.

Ein separater Node-Verifier prüft die exakten 120 Ersetzungen, 240 Konstanten, Kalibrierbytes, Ein-/Ausgangsnamen, unveränderte übrige Graphfelder und Initialisierer sowie direkte Bytegleichheit und Float32-Auswertung der Ergebnisdateien. Er führt keine zweite unabhängige neuronale Inferenz aus. Eine weitere V8-Prüfung bestätigt den übertragenen ZIP-Inhalt per SHA-256, beide kanonischen Untermanifestprüfsummen, die Root-Prüfsumme und sechs Werkzeugquellen. Zwei bekannte SHA-256-Testvektoren wurden dabei geprüft.

Originalmodell, R7-Quellansicht und OwnerAgentV2/server.py wurden nach dem Lauf erneut gehasht und sind unverändert. ADB devices -l zeigte kein Zielgerät. Keine Installation, keine laufende Dienstaktivierung, kein Zugriff auf Eigentümerdaten oder den geschützten Kern.

## Belege und Reproduktion

[RHODIUM-QUANT-CONTROL-R8-20261105.zip](RHODIUM-QUANT-CONTROL-R8-20261105.zip) enthält die sechs Werkzeuge und sechs originalen JSON-Belege mit vollständigen Kalibrierwerten des öffentlichen Fixtures. Windows-Ablage: D:\Rhodium-Tests\OWNER-SMALL-MODEL-20261105-R1. Das Archiv wurde dort vollständig byteweise und mit SHA-256 zurückgelesen. Modellgewichte, abgeleitete Modellansichten und Logitarrays verbleiben ausschließlich dort; deren Pfade, Größen und Hashes stehen unter external_objects im Manifest. Die kleinen Ansichten benötigen weiterhin die unveränderte Original-Gewichtsdatei und Laufzeit und sind keine Kompression oder eigenständige App.

ZIP: 18.020 Byte, SHA-256 01c05a9d01960e64120df9d45bc5a207ca22e46ac30c831f91e4eb3d3220834b.
Root: c5019cec9218ee452671177056f1bbe4fff1cd98510840243a62099f2b416444.
Scope PARTIAL, Signatur UNSIGNED. Prüfsummen sind keine Zugangsschlüssel.

Die Evidence-Chain bindet R7-Root 31790fc947b1b768b41ee257eecfb3ceace4d8f3d43197a013ed4316e4114e86 und dessen Archivhash. MANIFEST.json beschreibt die kanonische Serialisierung. Der Werkzeugtreiber überprüft seine Vorläufer und Laufzeitpins vor dem Start. Die ausschließlich neuen Forschungsdateien sind nicht als Service aufzurufen. Der abgeschlossene Lauf wird nicht unverändert erneut gestartet.

Nächster Entwicklungsschritt: Kalibrierungsunabhängige Behandlung der Quantisierung bzw. eine geeignete Modellvariante mit mehreren unterschiedlichen Präfixen und Cache-Aufteilungen prüfen, anschließend echte mehrzügige deutsche Dialoge. Die vorliegende Ein-Präfix-Kalibrierung bleibt Forschung.

## Offene Abnahmegrenzen

Keine Aussage über allgemeine Antwortqualität, andere Präfixe, Cachepartitionen, deutsches Mehrzügigkeitsverhalten oder universelle Fehlerfreiheit. Vollständige Agentenanbindung, Eigentümerauthentisierung/geschützte Wiederherstellung, echte A14-/Tablet-Installation, Laptop-aus-Betrieb, Geräteausfall und zweimalige Sicherung/Wiederherstellung echter Nutzdaten bleiben offen. Historisches Master-Manifest weiterhin teilweise/unsigniert; dieser Gegenversuch schließt keine historischen Payloadlücken. Arbeiterbox und produktive Kerne bleiben unverändert.

Offizielle Operatorspezifikation: [QuantizeLinear](https://onnx.ai/onnx/operators/onnx__QuantizeLinear.html), [Constant](https://onnx.ai/onnx/operators/onnx__Constant.html).
