# R5: Quantisierungsskalen gemessen – 5. November 2026

**Neue ausgeführte Diagnose, keine Dialogfreigabe.** Von 120 dynamischen
Quantisierungsskalen ändern sich 118, wenn der öffentlichen 30-Token-Eingabe aus R4
ein Token angehängt wird. Die erste Änderung betrifft in Schicht 0 den Ausgang der
Normalisierung nach der Attention-Berechnung. Die zusätzlichen Messausgänge lassen
die ursprünglichen Logitwerte beider untersuchten Vollberechnungen bytegenau gleich
zu R4. Es handelt sich damit nicht um einen durch die Instrumentierung neu erzeugten
Logitunterschied.

Ausgangscommit: `4cded936d323545130e833be2a0e3a33d90fddbb`, privater Branch
`research/mobile-state-archive-20261101`. Windows wurde frisch online gelistet;
ADB meldete keine Geräte, kein eigener vorheriger Modell-/Watchdogprozess lief.
Arbeiterbox, aktive Dienste, vorhandene Installationen und Eigentümerdaten wurden
nicht verändert. Die fehlenden echten Gerätetests bleiben offen.

## Kontrollierte Modellkopie

Das vorhandene Herstellermodell bleibt unter `model/model_int8.onnx` unverändert.
Ein neuer lesender Helfer erzeugt exklusiv eine getrennte Kopie unter
`D:\Rhodium-Tests\OWNER-SMALL-MODEL-20261105-R1\probe-r5\model-with-scale-outputs.onnx`.
Er kopiert den vollständigen ursprünglichen Graphinhalt und sämtliche übrigen
Modellfelder und ergänzt ausschließlich 120 skalare Float32-Ausgänge für die
bereits vorhandenen `DynamicQuantizeLinear`-Skalierungen. Keine Rechenoperation,
Gewichtsdatei oder Quantisierungsvorschrift wurde ersetzt. Ein vorhandenes Ziel
wird abgewiesen, kein Original überschrieben oder gelöscht.

| Objekt | Bytezahl / SHA-256 |
| --- | --- |
| Unverändertes Original | 137147867 / `a7c33f9ef85d06734cc9d1f943f7e2ba57c77e769df727f4d3e217d9f672b0cc` |
| Getrennte Messkopie | 137155207 / `391aca2393b0c05d94c2cf80cb85e23fe99769f68426a0510660a87017da5422` |

Ein unabhängiger Node-Parser verglich nach Ende der Inferenz die Originalmodellbytes
direkt mit den entsprechenden Teilen der Kopie: Alle ursprünglichen Graphbytes
einschließlich Gewichten sowie die sonstigen Modellfelder sind erhalten. Der
Zusatz besteht genau aus 120 eindeutigen Float32-Skalar-Ausgangsdefinitionen nach
dem ONNX-Schema. Beide Modellhashes wurden erneut berechnet. Das ist keine
allgemeine ONNX-Validierung, sondern eine Prüfung dieser konkreten Ableitung.
Die beiden Modellpayloads bleiben ausschließlich im Windows-Forschungsordner.

## Messung und Ergebnis

Dieselbe öffentliche englische Eingabe wie R4, 30 Token, danach Token 504 (`The`).
Zwei Vollberechnungen mit leeren Eingangscaches, keine Antwortgenerierung und kein
HTTP-/Anmeldetest. Gepinnte R2-Initialisierung prüft zuvor die vorhandenen Modell-
und Laufzeitobjekte; ein neuer Download oder Paketinstallationslauf war nicht nötig.
Intel Core 3 100U, Python 3.14, ONNX Runtime 1.31.1, CPUExecutionProvider, zwei
Intra-Op-Threads, Basic-Optimierung; Arena, Memory-Pattern und Prepacking aus.

| Kontrolle | Beobachtung |
| --- | --- |
| 30-Token-Logits mit Messausgängen gegen R4 | Bytegenau gleich, SHA `aad3b38f5aa86f03bff29aaff8840b51a1fac260eb365ab7225af34d92fb33bd` |
| Gemeinsames 30-Token-Präfix der 31-Token-Rechnung gegen R4 | Bytegenau gleich, SHA `54fd450a4d5980f4f284420d137bb16e19e4914e6707aa8f6de50a1064862d60` |
| Skalen insgesamt | 120 finite positive Float32-Skalare je Rechnung |
| Gleiche Skalenbytes | 2 |
| Verschiedene Skalenbytes | 118 |
| Erste geänderte Skala | `/model/layers.0/post_attention_layernorm/output_0_scale` |
| Ihr Wert bei 30 Token | 0,009827342815697193; Float32-LE `dd02213c` |
| Ihr Wert bei 31 Token | 0,009923814795911312; Float32-LE `7f97223c` |

Der unabhängige Node-Prüfer dekodierte sämtliche 240 Float32-Bytefolgen, verglich
sie mit den protokollierten Zahlen, berechnete die Zahl unterschiedlicher Skalen
erneut und bestätigte die Hashbindung an den unveränderten R4-Rohbericht. Er prüfte
außerdem Workerhash und erfolgreichen Prozessabschluss. Sein Status lautet
`PASS_MODEL_DERIVATION_FLOAT_BYTES_AND_RECORDED_LOGIT_BINDING_ONLY`.
**Die neuronale Arithmetik wurde nicht mit einer zweiten Laufzeit nachgerechnet.**
Es gibt weiterhin keine unabhängige FP32-Modellreferenz und keine Qualitätsabnahme.

Aus der neuen Messung folgt: Die dynamische Quantisierung hängt bei diesem Export
und diesen Eingaben vom veränderten Gesamttensor ab. Das ist eine konkrete
Eingrenzung der R3/R4-Abweichung. Der Test beweist nicht, dass Quantisierung allein
alle Logit- oder Antwortfehler erklärt. Insbesondere wurden Skalen/Nullpunkte nicht
kontrolliert festgehalten oder einzelne Operatoren ausgetauscht. Aus einer solchen
Änderung dürfte erst nach eigener Prüfung eine Reparaturbehauptung folgen.

Messung einschließlich Eingangsprüfungen und Modellkopie: 6,570988 s. Überwachter
Prozess: 6,891854 s, Exit 0, beendet, kein Guard-Abbruch. Minimum beobachteten freien
physischen Speichers 635330560 Byte. Vor Start C 277360640, D 551198720 freie Byte.
Die neue Modellkopie benötigt etwa 137 MB zusätzlichen Forschungsplatz. Die Wache
kontrolliert C-/D- und RAM-Reserven und darf nur ihren eigenen Kindprozess stoppen.
Keine neue Daueraufgabe. Dateisystemcaches wurden nicht geleert; diese Messung ist
kein Cold-Benchmark, Wire-Nachweis oder Vergleich mit R2-Antwortzeiten.

## Tests, Belege und Fortsetzung

Sieben neue Helferprüfungen bestanden auf Linux und Windows: Varintgrenzen,
ungültige Werte, skalarer Typ, unveränderte synthetische Originalfelder,
falsche Anzahl von Quantisierern und Schutz eines bereits vorhandenen Ziels.
Sie prüfen die Instrumentierung und sind keine zusätzlichen Dialog-/Geräte-PASS.
Alte Java-/Restore-/Dialogtests wurden nicht unverändert erneut gezählt.

Das Paket `RHODIUM-SCALE-DIAGNOSTIC-R5-20261105.zip` enthält neun eigene Original-
Forschungsobjekte, ihre historischen Pfade und exakte Prüfsummen. Keine Modell-
oder Wheelpayloads, Eigentümerdaten, Cookies oder Schlüssel wurden übertragen.

- ZIP: 18092 Byte; SHA-256 `bce4564e092afeb258537585906974606c6de278a20b9ea457f107b8fc898b0c`
- Root: `bd224adc7d8e00d8f6a59526a0d9e7376a4487e5b80c70e2b672876621d52bf2`
- Elternroot R4: `d44e459ee18e776bc015227250c40b435c3c50718be278b47a8d2e6b0926efed`
- Rohbericht: SHA-256 `bd05cc39ddb8bcfe668b34778e3cb6d19170ac0195e90423d6a5a6a019f7e7d5`

Kanonisches UTF-8-JSON mit rekursiv sortierten Schlüsseln und ohne zusätzliche
Leerzeichen; Root über den Manifestkörper ohne `root_sha256`. Das ZIP wurde
zurückgelesen und alle neun Objekte geprüft. Der zweite Host bestätigte zusätzlich
Archivhash, Originalbytes, kanonischen Root und tatsächlichen Elternbezug zum
erhaltenen R4-Paket. Alle älteren Fehlbelege bleiben erhalten. PARTIAL / UNSIGNED;
keine Signatur erfunden, kein historischer Full-Master-Abschluss, kein Eigentümerzugang.

Nächster Schritt bleibt eine validierte Modellkonfiguration mit ausreichender
deutscher Qualität: gezielter Gegenversuch an Quantisierung bzw. ressourcengeprüfte
Referenz mit anderer Quantisierung. Den jetzigen Export nicht allein durch
Abschalten des Caches als repariert ausgeben. Die persönliche Anmeldung und
A14-/Tablet-, Laptop-aus-, echte Restore- und Ausfallabnahmen bleiben offen.

Primärgrundlage für die Skalen-/Typdefinitionen:
[ONNX DynamicQuantizeLinear](https://onnx.ai/onnx/operators/onnx__DynamicQuantizeLinear.html)
und [ONNX Protobuf-Schema](https://github.com/onnx/onnx/blob/main/onnx/onnx.proto),
am 5. November 2026 gelesen. Die Messwerte stammen aus dem eigenen Versuch.
