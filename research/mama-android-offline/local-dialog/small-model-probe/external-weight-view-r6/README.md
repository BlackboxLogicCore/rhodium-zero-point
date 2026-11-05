# R6: Speicherarme Vorbereitung des Quantisierungs-Gegenversuchs

5. November 2026. Ausgangscommit `8f602cfe071bc05e881e3a81f187e4b392115b3d`,
privater Forschungsbranch `research/mobile-state-archive-20261101`.

**Neu implementiert und lokal geprüft:** Ein begrenzter Python-Helfer erzeugt eine
kleine ONNX-Verweisdatei, deren rohe Initialisierungsgewichte über relative
Dateiverweise und absolute Byteoffsets aus dem unveränderten Originalmodell gelesen
werden sollen. Die notwendigen Gewichtsbytes werden nicht noch einmal kopiert.
Das erleichtert die nächste kontrollierte Modellvariante bei knappem Windows-
Speicherplatz. Es ist noch **kein ausgeführter Quantisierungs-Gegenversuch**.

## Frischer Zugriff und Entscheidung

Desktop Commander listete den Windows-Tresor frisch als online, der letzte Kontakt
lag dabei mehrere Minuten zurück. Der anschließende ausschließlich lesende Aufruf
für Prozesse, Speicher, ADB und öffentliche Modellmetadaten endete mit
`MCP request timed out`. Ein zweiter kurzer Speicheraufruf lieferte ebenfalls keinen
Ergebnisnachweis; dessen wartender Aufruf wurde beendet. Beide Anfragen enthielten
keine Produktivmutation oder Modellinstallation. Aus ihnen wird kein erfolgreicher
ADB-, Speicher- oder Ausführungsbefund abgeleitet. Insbesondere wurde keine weitere
Modellinferenz oder ein Modell-Download auf Windows gestartet.

Der private Branch wurde weiterhin erreichbar gelesen und stand auf dem genannten
Ausgangscommit. Die unabhängige lokale Entwicklung erfolgte im bestehenden
Forschungsmodul. Es wurde weder eine neue Daueraufgabe eingerichtet noch ein
unveränderter Modell-/Historienlauf wiederholt.

Die offizielle Herstellerliste zeigte am festen SmolLM2-135M-Instruct-Stand
`12fd25f77366fa6b3b4b768ec3050bf629380bac` weitere Exporte: ungefähr 540 MB FP32,
182 MB q4 und 118 MB q4f16. Sie wurden nicht heruntergeladen oder getestet. Ohne
frischen Windows-Speicherbefund wäre ein weiterer Download nicht ausreichend
ressourcengeprüft. Die lokale Umgebung enthält zudem keine importierbare ONNX-
Laufzeit. Deshalb wird hier ausschließlich die ausgeführte Dateiverarbeitung
nachgewiesen, kein Ersatz für einen echten Modelllauf behauptet.

## Schnittstelle und Schutz vorhandener Daten

`create_view(source, destination, expected_sha256)` verlangt den exakten SHA-256
des Eingangs vor jedem Schreiben. Quell- und Zielnamen müssen verschieden sein
und im selben Verzeichnis liegen. Die Quellposition im ONNX-Verweis enthält nur
den einfachen Originaldateinamen; keine übergeordneten Pfade oder Netzwerk-URLs.
Symlinks, vorhandene Ziele, bereits externalisierte Initialisierer, widersprüchliche
Tensorpayloads, unerwartete Datentypen und ungültige Größen werden abgewiesen.
Das Original wird ausschließlich lesend geöffnet und mehrfach erneut gehasht.

Die Änderung ersetzt bei rohen Initialisierern `TensorProto.raw_data` durch
`external_data` mit `location`, `offset`, `length` und `data_location=EXTERNAL`.
Nichtgewichts-Felder bleiben bytegenau erhalten. Das Verfahren behandelt nur
Top-Level-Initialisierer, keine allgemeine Rekursion durch alle ONNX-Untergraphen.
Die neue Verweisdatei ist auf 8 MiB begrenzt. Ein vorhandenes Ergebnis wird nicht
überschrieben. Die Ausgabe wird synchronisiert und bytegenau zurückgelesen.
Bei einer nachträglich erkannten Quelländerung wird kein Erfolgsresultat geliefert;
gegebenenfalls bereits angelegte Diagnoseausgaben bleiben für die Prüfung erhalten.

Die Bindung gilt für die überprüften Originalbytes. Sie verhindert keine beliebigen
fremden Schreibzugriffe nach Abschluss der Prüfung. Vor späterer Inferenz muss der
Aufrufer das Original erneut gegen den erwarteten Hash prüfen. Die hier verwendeten
Offsets sind nicht generell auf 4096 Byte ausgerichtet; ein möglicher Einfluss auf
Laufzeit oder Memory-Mapping ist mangels Modelltest noch nicht bewertet.

## Tatsächlich ausgeführte Prüfungen auf Linux

Zwölf gezielte Tests bestanden. Der fehlende Helfer wurde zuvor im roten Zustand
als `ModuleNotFoundError` beobachtet. Die Tests betreffen unter anderem korrekte
Offsets, direkte Originalbytegleichheit, Größenreduktion der zusätzlichen Datei,
falsche/fehlende Quellhashes, Schutz vorhandener Ziele, Ziel-/Quellgleichheit,
andere Verzeichnisse, Symlinks, bestehende externe Referenzen, Trunkierung und
mehrere Graphen. Sie sind keine neuen Dialog-, Android- oder Restore-PASS.

Danach wurden zwei neue kontrollierte öffentliche Identity-Testdateien erzeugt.
Ein eigenständiger Node-Parser las Original und Verweisdatei erneut und bestätigte
die Originalgewichtsbytes über die gespeicherten Offsets direkt, SHA-256 und alle
erhaltenen Nichtgewichts-Felder. Er importiert weder den Python-Helfer noch eine
ONNX-Laufzeit. Status `PASS_ORIGINAL_WEIGHT_BYTES_OFFSETS_AND_NON_WEIGHT_FIELDS_ONLY`.

| Fall | Gewichtsbytes im erforderlichen Original | Originaldatei gesamt | Zusätzliche Verweisdatei |
| --- | ---: | ---: | ---: |
| Öffentliche Textbytefolge | 86016 | 86181 | 217 |
| Öffentliche Bytewerte 0 bis 255, wiederholt | 5242880 | 5243050 | 221 |

Die Originaldateien wurden anschließend erneut direkt mit den ursprünglichen
Generatorbytes verglichen. Beide blieben unverändert. Diese Zahlen sind ausdrücklich
**keine Modellkompression und kein eigenständiges 217-/221-Byte-Modell**: Das gesamte
Original wird zusätzlich benötigt. Die Gesamtabhängigkeit wird nicht verkleinert.
Die Wiederverwendung soll lediglich weitere physische Gewichtskopien vermeiden.
Die Fixturelaufzeit 0,796139 s schließt Python-Dateiarbeit und beide Node-Prozesse
ein; sie misst keine Inferenz, keine Geräteübertragung und keine Wiederherstellung.

Die zugehörigen Originale liegen unter `build/external-weight-view-r6-first` und
sind zusätzlich mit ihren exakten Bytes im Forschungsbelegpaket erhalten.
Es wurden weder echte Besitzerdateien noch private Box-Kernbestände gelesen.

## Erhaltener Forschungsbeleg

- Paket: `EXTERNAL-WEIGHT-FIXTURE-R6-20261105.zip`, 34057 Byte
- Paket-SHA-256: `76a66c330659d6591b4f972aae6f765114c06261fba4dc5517f74273ecb23a30`
- Root: `0341a9e63b083787d81daf9f3d8bec798c59201833d75bf3410e4e30227cbb13`
- Elternroot R5: `bd224adc7d8e00d8f6a59526a0d9e7376a4487e5b80c70e2b672876621d52bf2`

Das kanonische Manifest bindet 13 eigene Quell-, Prüf- und Fixtureobjekte mit
SHA-256, Bytezahl und Originalpfad. UTF-8-JSON, rekursiv sortierte Schlüssel,
keine zusätzlichen Leerzeichen; Root über den Körper ohne `root_sha256`.
Das fertige Archiv wurde vollständig zurückgelesen und jedes Objekt sowohl direkt
mit dem eingebrachten Originalbytepuffer als auch über SHA verglichen. Der tatsächliche
Elternbezug zum erhaltenen R5-Paket wurde geprüft. PARTIAL / UNSIGNED, keine
erfundene Signatur. Kein historischer Master-Abschluss und kein Zugangsschlüssel.

## Nächste Ausführung

Wenn die Windows-Verbindung wieder antwortet: aktuellen Speicher-/Prozessstand
lesen, den Helfer hashgesichert bereitstellen, einen Verweis neben dem gepinnten
öffentlichen Originalmodell erzeugen und unabhängig gegen dessen Gewichtsbytes
prüfen. Erst danach den Verweis mit der vorhandenen ONNX-Laufzeit laden und die
bekannten R4-Logithashes vergleichen. **Windows, echte Modellgewichte, ONNX-Checker
und Runtime-Kompatibilität wurden mit diesem neuen Helfer noch nicht geprüft.**

Diese kleine Ableitung soll anschließend die kontrollierte Quantisierungsvariante
ermöglichen, ohne das 137-MB-Original wiederholt zu duplizieren. Der gezielte
Gegenversuch, deutsche Dialogqualität und alle realen Geräte-/Restore-/Ausfalltests
bleiben offen. Produktive Dienste und Arbeiterbox wurden nicht verändert.

Primärgrundlagen, am 5. November 2026 gelesen:
[ONNX External Data](https://onnx.ai/onnx/repo-docs/ExternalData.html),
[ONNX TensorProto-Schema](https://github.com/onnx/onnx/blob/main/onnx/onnx.proto),
[Herstellerexporte am festen Stand](https://huggingface.co/HuggingFaceTB/SmolLM2-135M-Instruct/tree/12fd25f77366fa6b3b4b768ec3050bf629380bac/onnx).
