# R7: Gewichtsverweis mit echtem Windows-Modell geprüft

5. November 2026. Privater Forschungsbranch `research/mobile-state-archive-20261101`,
Ausgangscommit `ec5f8e8d2c7e5d7361e3a38909624f48d310fc74`.

**Der korrigierte Helfer wurde mit dem vorhandenen Originalmodell ausgeführt.**
Eine neue ONNX-Verweisdatei von 447651 Byte liest 274 große Initialisierer mit
136717568 Gewichtsbyte aus dem unveränderten 137147867-Byte-Original. Die vorhandene
ONNX-Laufzeit lädt diesen Verweis erfolgreich. Beide untersuchten Logitpuffer
stimmen bytegenau mit den gepinnten R4-Prüfsummen überein.

Damit ist die R6-Vorarbeit erstmals auf diesem echten Modell und Windows geprüft.
Der Quantisierungs-Gegenversuch selbst und die Dialogqualität sind damit noch
nicht abgenommen. Die bekannten Unterschiede beim angehängten Token bleiben
erhalten. Kein Modell wurde in einen produktiven Dienst oder eine App übernommen.

## Frischer Geräte- und Dienststand

Desktop Commander antwortete wieder; frisch gelistetes Gerät:
Rhodium-Germany-Tresor, `079d2f9f-2867-4d3e-89c1-39d0e80eff30`.
Windows 11 Home 10.0.26300, Intel Core 3 100U mit acht logischen Prozessoren.
Vor Start: C 6975737856 Byte und D 447033344 Byte frei; freier physischer Speicher
840196 KiB. Keine fremden Prozesse wurden beendet.

ADB wurde über den vorhandenen Pfad aufgerufen. Der Daemon startete regulär und
`devices -l` lieferte keine Geräte. Keine Portsuche, Kopplungsumgehung oder
Appinstallation. Der installierte A14-/Tablet-Stand bleibt unbekannt.
Der lokale Listener 127.0.0.1:18477 gehörte zum Python-Prozess 18768. Die vorhandene
OwnerAgentV2-Datei hatte weiterhin SHA-256
`587bac8956e0672e8eee757ec91b6345519a96879132f9e64d4e63210ab8fd21`.
Der Dienst wurde in diesem Versuch weder ersetzt noch neu gestartet.
Daraus folgt keine neue authentifizierte Werkzeug-, Browser- oder Dialogabnahme.

## Zwei tatsächlich gefundene Kompatibilitätslücken

R1 endete vor Erstellung des Verweises mit
`ALREADY_EXTERNAL_OR_LOCATION_SET`. Die Originaldatei enthält 698 Initialisierer:
635 ohne explizites Location-Feld und 63 mit `data_location=DEFAULT` (Wert 0).
Es gibt keine vorhandenen `external_data`-Einträge. R6 wies jedes vorhandene
Location-Feld ab und unterschied deshalb DEFAULT und EXTERNAL nicht hinreichend.

Ein neuer Test reproduzierte den Fehler. Die Korrektur akzeptiert genau einen
korrekt kodierten DEFAULT-Wert. EXTERNAL, mehrfach gesetzte oder falsch kodierte
Werte und vorhandene externe Referenzen bleiben gesperrt. Bei der Umwandlung
wird der alte DEFAULT-Wert durch genau einen EXTERNAL-Wert ersetzt.
Die Zwischenquelle bleibt als `external_weight_view_r7_default_only.py` erhalten.

R2 erreichte danach den ONNX-Modelllader, scheiterte aber an einer kleinen
INT64-Konstante für die Formberechnung von ReduceSum:
`Cannot parse data from external tensors`.
Ein weiterer neuer Test zeigte, dass der Helfer solche kleinen Initialisierer
bislang ebenfalls auslagerte. Die abschließende Korrektur erhält Initialisierer
unter 1024 Byte unverändert eingebettet. Größere Gewichte werden weiterhin nur
referenziert. Dies ist keine Deaktivierung einer Sicherheitsprüfung.

Die erste rote Location-Suite umfasste vier Fälle; die erweiterte Abschlusssuite
fünf. Diese Zwischenstände werden nicht addiert. Abschließend bestanden die
fünf gezielten Fälle und alle zwölf vorhandenen Helferregressionen auf Windows,
ohne übersprungene Tests. Keine alten Java-/Restore-/Dialogtests wurden
unverändert erneut als Fortschritt gezählt. Die lokale Ausführungsumgebung war
nicht verfügbar; eine neue Linux-Prüfung dieser Korrektur wurde nicht ausgeführt.

Vorheriger Helfer:
`de56abba5ce71644ff955a8c47e363f06fa3fc6d137621f16c103346b0d45b7f`.
Abschließend ausgeführter Helfer:
`520b4239a7d7b1e3dd503a43449308653c73e79c3c027d335a3e8fcee850e6d7`.
Die erfolglosen R1-/R2-Berichte, Quellen und Ressourcenwachen bleiben erhalten.

## R3: tatsächliche Inferenz und unabhängige Dateiprüfung

Bestehendes Herstellermodell SmolLM2-135M-Instruct int8,
SHA-256 `a7c33f9ef85d06734cc9d1f943f7e2ba57c77e769df727f4d3e217d9f672b0cc`.
Alle Modell-, Wheel- und Laufzeitbytes wurden durch die unverändert gepinnte
R2-Initialisierung geprüft. Keine neuen Abhängigkeiten installiert oder Modelle
heruntergeladen. ONNX Runtime 1.31.1, CPUExecutionProvider, zwei Intra-Op-Threads,
Basic-Optimierung; Arena, Memory-Pattern und Prepacking aus.

Verweis:
`D:\Rhodium-Tests\OWNER-SMALL-MODEL-20261105-R1\model\rhodium-weight-view-r7-r3.onnx`.
Sein SHA-256 lautet
`89156e40c00f7a18c5456fee4856b6732770c6d26302c5c6d14233ca9aaabece`.

Die unveränderten öffentlichen R4-Eingaben wurden durch den neuen Verweis
vollständig berechnet: dieselben 30 englischen Eingabetoken sowie dieselben
Token mit angehängtem Token 504. Keine Textantworten oder HTTP-Anfragen.
Jeweils das gemeinsame Präfix von Form 1 × 30 × 49152 wurde als Float32-LE-Datei
mit 5898240 Byte erhalten.

| Ergebnisdatei | SHA-256; jeweilige R4-Referenz exakt getroffen |
| --- | --- |
| PREFIX-30-LOGITS.f32le | `aad3b38f5aa86f03bff29aaff8840b51a1fac260eb365ab7225af34d92fb33bd` |
| EXTENDED-PREFIX-LOGITS.f32le | `54fd450a4d5980f4f284420d137bb16e19e4914e6707aa8f6de50a1064862d60` |

Ein eigenständiger Node-Parser las Original, Verweis und beide Ergebnisdateien.
Er bestätigte direkt die 136717568 referenzierten Gewichtsbyte, ihre Offsets und
SHA-Werte sowie die erhaltenen übrigen Tensor- und Modellfelder. Das Original
wurde abschließend zusätzlich mit Windows Get-FileHash bestätigt.
Der Parser behandelt explizites DEFAULT=0 nur als zulässigen Ausgangszustand;
EXTERNAL oder fehlerhafte Location-Felder im Original würden ihn abbrechen lassen.

Node las außerdem die tatsächlichen Float32-Ergebnisdateien erneut. Beide
Dateihashes stimmen mit Bericht und gepinnten R4-Werten überein. Die direkte
numerische Prüfung reproduzierte die maximale Präfixabweichung
19,609238862991333 und 21 gleiche bevorzugte Tokenpositionen von 30.
Das bestätigt, dass die bekannte Abweichung durch den Verweis nicht verdeckt wird.
Die neuronale Arithmetik wurde weiterhin nicht mit einer zweiten Laufzeit oder
einem unabhängigen FP32-Modell nachgerechnet.

R3: Modellladen 0,174436 s; kompletter Worker einschließlich Eingangsprüfungen,
Dateierstellung und zwei Berechnungen 2,234330 s; überwachte Prozessdauer
2,423007 s. Exit 0, beendet, kein Guard-Abbruch; Minimum beobachteten freien
physischen Speichers 581152768 Byte. R1 und R2 endeten ebenfalls vollständig,
jeweils mit Exit 1. Keine Dateisystemcaches geleert, kein Cold-Benchmark, keine
Wire-/Restore-/Milliskundenaussage. Im Closeout liefen keine eigenen
Probe-/Watchdog-Pythonprozesse mehr.

Die Verweisdatei ist **kein eigenständiges kleines Modell und keine Kompression**.
Sie benötigt weiterhin das vollständige Original mit exakt den gepinnten Bytes.
Die vollständige Abhängigkeit umfasst mindestens Original plus Verweis:
137595518 Byte; Laufzeit, Tokenizer und weitere benötigte Dateien kommen hinzu.
Die Einsparung betrifft weitere physische Gewichtskopien für Forschungsvarianten.

## Beweiskette und Grenzen

Windows-Prüfordner:
`D:\Rhodium-Tests\OWNER-SMALL-MODEL-20261105-R1\probe-r7-r3`.

Das neue private Paket enthält 38 eigene Quell-/Prüfobjekte in vier Gruppen
(TOOLS, R1, R2, R3). Fünf größere Modell-/Ergebnisobjekte bleiben ausschließlich
auf Windows; ihre Pfade, Bytezahlen und Hashwerte sind im Manifest gebunden.
Die Modellpayloads und beiden Float32-Dateien wurden nicht hochgeladen.
Keine Eigentümerdaten, Zugangswerte, Tokens oder Box-Kerninhalte wurden gelesen
oder in die Belege übernommen.

- ZIP: RHODIUM-REAL-WEIGHT-VIEW-R7-20261105.zip, 69872 Byte
- ZIP-SHA-256: `c80ae7406985b8a802b2f7ada7ccef4d55dd31c3f6a87ae585a6138f740511d2`
- Root: `31790fc947b1b768b41ee257eecfb3ceace4d8f3d43197a013ed4316e4114e86`
- Elternroot R6: `0341a9e63b083787d81daf9f3d8bec798c59201833d75bf3410e4e30227cbb13`

Kanonisierung: UTF-8-JSON, rekursiv sortierte Schlüssel, keine zusätzlichen
Leerzeichen; Gruppendigest über den jeweiligen Gruppenkörper ohne
group_sha256 und Root über den Manifestkörper ohne root_sha256.
Die native Erstellung las alle 38 archivierten Originalobjekte bytegenau zurück.
Ein separater JavaScript-SHA-256-Prüfer bestätigte nach dem Transfer unabhängig
den gesamten ZIP-Hash und die vier kanonischen Gruppen sowie Root und Elternpins.
Seine zwei bekannten SHA-256-Testvektoren bestanden. Die Git-Blob-ID der
übertragenen ZIP-Datei stimmte zusätzlich mit der zuvor nativ berechneten
Objektkennung überein. Die großen Windows-only-Objekte wurden dabei nicht erneut
auf einem zweiten Rechner gelesen. Alle Angaben sind PARTIAL / UNSIGNED.

Dies ist eine belegte technische Voraussetzung für den kontrollierten
Quantisierungs-Gegenversuch. Dieser bleibt als nächster Inferenzschritt offen,
ebenso ausreichende deutsche Dialogqualität und die echten Geräte-, Eigentümer-
Restore-, Laptop-aus- und Ausfallabnahmen. Es gab keine produktive Aktivierung.
