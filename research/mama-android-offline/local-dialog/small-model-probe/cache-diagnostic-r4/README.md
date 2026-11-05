# R4: Eingrenzung der numerischen Modellabweichung – 5. November 2026

**Ausgeführt, keine Reparatur- oder Dialogabnahme.** Die Abweichung ist bereits
bei vollständiger Neuberechnung ohne eingespeisten Cache messbar. Eine falsche
Cacheübergabe im Python-Aufrufer kann damit nicht die alleinige Erklärung sein.
Modell, ONNX-Operatoren und Laufzeit sind noch nicht gegeneinander isoliert.
Der nicht bestandene Vier-Fragen-Test des vorigen Stands bleibt unverändert gültig.

## Ausgangsstand und Hypothese

Privater Forschungsbranch `research/mobile-state-archive-20261101`, Ausgangscommit
`ad84df0fb604b65d9bbb571309e09bdcffd508de`. Keine Änderung am Client, Handler,
Modell, Laufzeitpaket oder produktiven Dienst. Windows wurde frisch als online
gelistet. `adb devices -l` blieb leer; keine Android-Abnahme oder neue Kopplung.
Unter den frisch gelesenen Python-Prozessen lief kein eigener Probe-/Watchdoglauf.
Die übrigen Prozesse wurden nicht beendet oder verändert.

Hypothese: Die beobachtete R3-Abweichung wird ausschließlich durch die Cache-
Anbindung des Aufrufers verursacht. Widerlegungskriterium: Rechenwerte ändern
sich auch in zwei Vollberechnungen ohne eingespeisten Cache, wenn dem ansonsten
identischen Präfix genau ein nachfolgender Token angehängt wird. Beide Aufrufe
haben für die gemeinsamen Positionen dieselben Token und Positionsnummern sowie
denselben gültigen Teil der Attention-Maske. Die Gesamtlänge unterscheidet sich.

## Eingabe und kontrollierte Ausführung

Öffentliche R3-Kontrolle: englischer Systemtext `You are a helpful assistant.` und
Frage `What is gravity? Answer in one short sentence.`. Derselbe Chat-Template-
Aufbau ergibt 30 Token; angehängt wird Token 504 (`The`). Es werden keine neuen
Antworttexte generiert, keine HTTP-Anfragen ausgeführt und keine Dialogqualität
neu bewertet. Die exakten Token-IDs stehen im Rohbericht.

Vorhandener Herstellerexport SmolLM2-135M-Instruct int8, SHA-256
`a7c33f9ef85d06734cc9d1f943f7e2ba57c77e769df727f4d3e217d9f672b0cc`.
Die gepinnte R3-Quelle und darüber die gepinnte R2-Initialisierung wurden gelesen;
diese prüfen Modellobjekte, Wheels, entpackte Laufzeitbytes und Kandidatenquellen.
ONNX Runtime 1.31.1, CPUExecutionProvider, zwei Intra-Op-Threads,
Basic-Optimierung, kein Arena/Memory-Pattern/Prepacking, Telemetrie deaktiviert.
Hardware: vorhandener Intel Core 3 100U; Windows Python 3.14. Keine neue Beschaffung.

## Gemessene Ergebnisse

| Kontrolle | Ist-Ergebnis |
| --- | --- |
| Zweimal identische 30 Token, beide Vollberechnung | Alle 1 × 30 × 49152 Logitwerte bytegleich; SHA identisch; maximale Differenz 0 |
| 30 Token gegen das gemeinsame Präfix einer 31-Token-Vollberechnung | Nicht bytegleich; maximale absolute Logitdifferenz 19,609238862991333; mittlere absolute Differenz 2,8351132670774564 |
| Bevorzugter Token je gemeinsamer Position | 21 von 30 gleich, neun verschieden |
| Key-/Value-Präfix der ersten Schicht, Index 0 | Beide Tensoren bytegleich |
| Key-/Value-Präfix der Schichten 1 bis 29 | Alle 58 Tensoren unterscheiden sich |
| Dieselben 30 Token in Cache-Teilstücken nach Token 1 / 15 / 29 | Letzte Logitvektoren jeweils verschieden; maximale absolute Differenz 9,30059 / 9,16917 / 8,37879; bester Token an dieser einen Position jeweils gleich |

Die Kontrollwiederholung mit identischer Form war deterministisch. Das ist kein
allgemeiner Determinismusbeweis. Die Messung mit erweitertem Präfix zeigt eine
Abhängigkeit vom Gesamttensor bereits ohne externe Cacheübergabe. Sie entscheidet
nicht allein, ob dynamische Quantisierung, Graph-Export, Attention-Implementierung
oder eine Kombination die Ursache ist. Auch ein zusätzlicher Aufruferfehler ist
damit nicht ausgeschlossen. Kein kausaler Einzeloperator wurde umgeschrieben.

Der tatsächlich gelesene Hauptgraph enthält 1212 Knoten, darunter 120
`DynamicQuantizeLinear` und 30 `com.microsoft:GroupQueryAttention`. Dynamische
Quantisierung ist eine plausible Erklärungshypothese: Laut ONNX-Spezifikation
bestimmt der Operator seine Skalierung aus dem Wertebereich seines Eingabetensors.
Ein veränderter Tensorumfang kann diesen Wertebereich ändern. Das Vorkommen des
Operators beweist seine alleinige Verantwortung für den beobachteten Fehler nicht.

Messabschnitt 3,858805 s; überwachte Prozessdauer 8,833502 s, Exit 0, Kindprozess
beendet, kein Ressourcenabbruch. Gemessenes Minimum freien physischen Speichers:
709005312 Byte. Vor Start: C 275828736, D 551342080 freie Byte. Kein Cold-Cache-Reset,
keine Rangliste, Wire-Bilanz oder Millisekundenzusage. Alle Objekte wurden getrennt
unter dem vorhandenen Forschungsordner angelegt, kein Original gelöscht.

## Unabhängige Prüfung und Grenzen

Ein separater Node-Parser las erneut den Originalmodellgraphen, bestätigte dessen
SHA-256 und alle Hauptgraph-Knotenzahlen. Er prüfte zusätzlich Workerhash,
Prozessabschluss und die Konsistenz von Hashgleichheit und Gleichheitskennzeichnung
in 65 Ergebniszeilen. Status ausdrücklich
`PASS_HASH_GRAPH_AND_REPORT_CONSISTENCY_ONLY`. Das ist **keine unabhängige
Neuberechnung der neuronalen Arithmetik**; die Logit- und Cachepuffer wurden im
Messprozess verglichen und gehasht, nicht als vollständige Roharrays exportiert.
Damit gibt es weiterhin keine validierte FP32- oder andere unabhängige Modellreferenz.

Acht reproduzierbare Framingtests bestanden auf Linux und Windows. Sie betreffen
den kleinen lesenden Protobuf-Ausschnitt, keine allgemeine ONNX-Validierung.
`GRAPH-STRUCTURE.json` speichert Integerattribute in roher unsigned-Varintdarstellung:
der Wert 18446744073709551615 für `local_window_size` entspricht int64 -1. Nicht-
Integerattribute werden nur markiert, nicht semantisch ausgewertet. Das begrenzt
die zusätzliche Strukturinspektion; die unabhängig bestätigten Knotenzahlen sind
davon unberührt.

## Erhaltener Nachweis

Windows: `D:\Rhodium-Tests\OWNER-SMALL-MODEL-20261105-R1\probe-r4`.
Alle früheren R1/R2/R3-Belege bleiben erhalten. Das neue ZIP enthält zwölf eigene
Forschungsobjekte mit ihren Originalpfaden und exakten SHA-256-Werten, keine Modell-
oder Wheelpayloads, Eigentümerdaten, Cookies oder Schlüssel.

- Paket: `RHODIUM-CACHE-DIAGNOSTIC-R4-20261105.zip`, 22962 Byte
- Paket-SHA-256: `df482de8a9b4576d63f0345b1ec358aca86ebd28bc1ec452cd3721970aceebef`
- Kanonischer Root: `d44e459ee18e776bc015227250c40b435c3c50718be278b47a8d2e6b0926efed`
- Elternroot R3: `2ac951f8c943cd45fcaa75e968bb71a95a6365f56859ec3dda64187156e9b0c8`
- Rohbericht-SHA-256: `1989287067f88d555eb8b0bc9099d17914faab350e4bbcd9d523d47bc5101004`

Kanonisierung: UTF-8, rekursiv sortierte Schlüssel, keine zusätzlichen Leerzeichen;
Root über den Manifestkörper ohne `root_sha256`. ZIP-Rücklesen prüfte alle zwölf
Objekte; auf dem zweiten Host wurden Paket, Originalbytes, Root und Elternbezug
erneut geprüft. Signaturstatus UNSIGNED, Umfang PARTIAL. Kein Full-Master-Abschluss.
Der Code und die Belege werden ausschließlich im bestehenden privaten Forschungs-
branch erhalten. SHA-Werte sind keine Zugangsschlüssel.

Nächster fachlicher Schritt: Aktivierungsskalierungen oder eine unabhängige,
ausreichend ressourcenschonende Modellreferenz vergleichen. Nicht lediglich den
Cache deaktivieren und das als behobene Dialogqualität ausgeben. Die ausreichend
deutsche Dialoganbindung, persönliche Anmeldung, A14/Tablet-Laufzeit, Laptop-aus,
echte Eigentümerdaten-Restores und Geräteausfalltests bleiben offen.

Primärquellen, am 5. November 2026 gelesen:

- [ONNX DynamicQuantizeLinear](https://onnx.ai/onnx/operators/onnx__DynamicQuantizeLinear.html)
- [ONNX Runtime: Quantisierung und Debugging](https://onnxruntime.ai/docs/performance/model-optimizations/quantization.html)
- [ONNX Protobuf-Schema](https://github.com/onnx/onnx/blob/main/onnx/onnx.proto)
