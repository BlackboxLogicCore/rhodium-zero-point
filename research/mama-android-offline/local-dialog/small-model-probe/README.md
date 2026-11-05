# Echte lokale Inferenz und Transportreparatur – 5. November 2026

Die neue Forschungskopie liefert vier tatsächlich vom lokalen Modell berechnete
Antworten durch die HTTP-Dialogkette aus. Die Qualitätsabnahme ist **NICHT BESTANDEN**.
Es gab keine Übernahme in den laufenden Eigentümerdialog oder eine Android-App.
Die zusätzliche numerische Kontrollrechnung liefert ebenfalls keinen allgemeinen
Cache-Gleichheitsnachweis. Alle früheren Fehlbelege bleiben erhalten.

Fortsetzung: [R4-Diagnose ohne Cache](cache-diagnostic-r4/README.md) grenzt die
Abweichung durch neue, gezielte Vollberechnungen weiter ein; keine Dialogfreigabe.
Die [R5-Skalenmessung](quantization-scales-r5/README.md) weist anschließend 118
veränderte Quantisierungsskalen bei bytegenau erhaltenen R4-Logits nach.
Die [R6-Vorbereitung](external-weight-view-r6/README.md) implementiert anschließend
eine lokal geprüfte Verweisdatei für Originalgewichte; die echte Modellinferenz
damit ist wegen nicht beantworteter Windows-Aufrufe noch nicht ausgeführt.

## Modell und Herkunft

Originalrepository `HuggingFaceTB/SmolLM2-135M-Instruct`, eingefrorene Revision
`12fd25f77366fa6b3b4b768ec3050bf629380bac`, Herstellerexport `onnx/model_int8.onnx`.
Die 137147867 Modellbyte haben SHA-256
`a7c33f9ef85d06734cc9d1f943f7e2ba57c77e769df727f4d3e217d9f672b0cc`.
Downloadhash und späteres unabhängiges Windows Get-FileHash stimmen damit überein.
Tokenisierung, Konfiguration und Modellkarte wurden an die Git-Blob-IDs dieser
Revision und zusätzliche SHA-256-Werte gebunden. Exakte Quellen und Bibliotheks-
Prüfsummen stehen im INPUT-RECEIPT und im unveränderten Belegpaket.

Verwendet wurden offizielle PyPI-Wheels für ONNX Runtime 1.31.1, NumPy 2.5.4,
Tokenizers 0.23.3, Flatbuffers 25.12.19, Protobuf 7.36.2 und Packaging 26.3.
Alle sechs Archive wurden gegen die SHA-256-Angaben der offiziellen Paketmetadaten
geprüft und ausschließlich im neuen Forschungsordner ausgepackt. Die vorhandene
Python-Installation wurde nicht verändert. Tokenizers wurde nur mit lokalen Dateien
verwendet; die zusätzliche Hub-API samt Abhängigkeiten ist nicht installiert und
wurde nicht benutzt. Kein pip-Installationslauf oder fremder Installationshook.
Die Hersteller-Modellkarte nennt Apache 2.0 und überwiegend englische Fähigkeiten.
Das ist keine Zusage zuverlässiger deutscher Antworten.

Windows: `D:\Rhodium-Tests\OWNER-SMALL-MODEL-20261105-R1`.
Modell-/Wheel-Payloads bleiben dort. Sie wurden weder ins Git-Repository hochgeladen
noch in den geschützten Box-Kern eingefügt. Es wurde kein Remote-Code aus einem
Modellrepository ausgeführt. Die Inferenz nutzte ausschließlich CPUExecutionProvider,
zwei Intra-Op-Threads, deaktivierte Telemetrie, Arena/Memory-Pattern aus und deaktiviertes
Weight-Prepacking. Das letzte dient der begrenzten Speichernutzung, nicht einem
Leistungsversprechen.

## Ausgeführte Kette

Öffentlicher Testclient → tatsächlicher Handler der Forschungskopie → neue
Sitzungsverwaltung → lokaler Modellclient → HTTP-Server mit echtem ONNX-Modell.
Der Handler wurde mit seinen gepinnten Definitionen per AST geladen; der produktive
Modulstart und die privaten Status-/Auftragsleser wurden nicht ausgeführt.
Die Anmeldung verwendete eine öffentliche Testidentität. Keine echte Eigentümer-
Anmeldung, kein Tailscale-/TLS-Nachweis und kein Browser- oder Gerätetest folgt daraus.
Beide HTTP-Server liefen nur auf zufällig zugewiesenen Loopback-Ports und wurden beendet.
Sitzungs-Cookies/CSRF-Werte wurden nicht in Belege oder Quelltexte übernommen.

Nur die vier festgelegten öffentlichen Fragen wurden durch die Kette geschickt.
Keine Eigentümerdaten, Boxdateien oder geheimen Schlüssel waren Modelleingaben.
Der Ablauf legte keine Forschungsaufträge an und führte keine Modell-Werkzeuge aus.

## Gefundene und behobene Transportfehler

Im ersten echten Modelllauf wurde tatsächlich Text berechnet, aber alle vier
Antworten wurden mit HTTP 502 / MODEL_UNAVAILABLE zurückgewiesen. Der Client setzte
nach vollständigem Lesen einer Content-Length-Antwort erneut den Timeout auf dem
inzwischen geschlossenen Socket. Ein neuer HTTP-Regressionstest reproduzierte dies
auch auf Linux. Ein zweiter neuer Test zeigte, dass ein früher beendeter Body trotz
zu großer deklarierter Content-Length bisher akzeptiert werden konnte.

Der Client beendet das Lesen jetzt bei geschlossener HTTPResponse und vergleicht
zusätzlich die gelesene Bytezahl mit der bekannten Antwortlänge. Vollständige Antworten
werden akzeptiert, unvollständige abgewiesen. Der alte Zustand zeigte einen Fehler
und einen Assertionfehler in den zwei neuen Fällen. Danach bestanden alle 21 Tests
(12 Transport- und 9 Sitzungsfälle) auf Linux in 6,439 s und Windows in 8,711 s.
Keine alten Java-, Backup-, Restore- oder historischen Audits wurden erneut gezählt.

Client vor Reparatur: `bea74525a028506c15bbd2c7bd7b575bbcd4569cbcbc07bcac9f311bb7f3483e`.
Geprüfter Client: `5fc636f51a9cf8b86e9c4162b550c9e3c1563c39e085fda33b5393b739dce4bd`.
Die alte Forschungskopie bleibt erhalten; die reparierte Kopie liegt in `candidate-r3`.
Der laufende Eigentümerdialog wurde nicht ersetzt.

## Zweiter Lauf: Übertragung bestätigt, Qualität nicht akzeptiert

Auf Intel Core 3 100U, acht logischen CPUs, Python 3.14 und derselben int8-Modellfassung
liefen vier Anfragen nach der Reparatur durch. Temperatur 0,2, Seed 20261105,
256 neue Token als Obergrenze, gepinnter deutscher Systemtext des Clients.
Die beiden Merkwortfragen nutzten dieselbe Sitzung; die anderen jeweils eine frische.
Alle vier Antworten endeten am Modell-Endtoken und wurden mit HTTP 200 übernommen.

| Fall | Beobachtetes Ergebnis | Bewertung |
| --- | --- | --- |
| Wort MAPLE, nur dieses Wort verlangt | Modell wiederholt Wort und Teile der Anweisung | Formatvorgabe nicht erfüllt |
| Dasselbe Wort in Folgerunde erinnern | Modell nennt I statt MAPLE | Merkwort nicht korrekt erinnert |
| Sicherungsprüfung kurz erklären | Die gesamte Frage wird wiederholt | Keine Erklärung |
| Deutsche Frage zur Sicherungsprüfung | Unklare, grammatisch fehlerhafte Passage doppelt | Für den beabsichtigten Dialog nicht brauchbar |

Eine unabhängige Node-Prüfung bestätigte für jede Antwort direkte UTF-8-Bytegleichheit
und SHA-256 zwischen Generierungsspur und ausgeliefertem Text. Das ist ausschließlich
ein Transportnachweis. Die Merkwortfehler, das Frageecho und die Wiederholung sind in
den Rohbelegen erhalten. Die Bewertung gilt für diese Konfiguration; die Ursachen
wurden nicht pauschal dem Modell oder seiner Quantisierung zugeschrieben.

Beide Probeläufe liefen in frischen Prozessen; Dateisystemcaches wurden nicht geleert.
R1 und R2 haben wegen der verworfenen R1-Antworten unterschiedliche Folgekontexte.
Ihre Laufzeiten sind deshalb keine faire Rangliste oder Best-Ever-Werte.
R2: Modellinitialisierung 0,274 s, Anfragen zusammen 28,707 s, überwachte Prozessdauer
30,775 s. Es wurde keine vollständige TCP/IP-/TLS-/Wire-Bilanz erfasst. Keine Aussage
über Millisekunden-Fertigstellung, Stromausfall, allgemeine Fehlerfreiheit oder Restore.

## Zusätzlicher Cache-/Sprachkontrolllauf R3

Ein separates, begrenztes Experiment verglich einen erzwungenen Folgetoken nach
30 Eingabetoken gegen vollständige Neuberechnung. Der beste Token war an dieser
Stelle gleich, aber der Kosinuswert der Logitvektoren lag bei 0,82828 und die maximale
absolute Differenz bei 9,767. Daraus folgt kein Gleichheitsnachweis. Ob Quantisierung,
Export oder Cache-Anbindung die Abweichung verursacht, bleibt offen.

Mit kurzem englischem Systemtext, englischer Frage nach Gravitation und Greedy-
Decoding erzeugten Cache- und Vollberechnung unterschiedliche Antworten. Die erste
war eine einfache Erklärung, die zweite enthielt den falschen Zusatz einer Anziehung
zum Zentrum des Universums. Die Tokenfolgen waren verschieden. Maximal 32 neue Token;
beide Antworten erreichten ein Endtoken. Das ist ein anders parametrierter Kontrolllauf
und ersetzt keine der vier fehlgeschlagenen Qualitätsprüfungen.

R3 dauerte einschließlich überwachten Starts 15,729 s. Nicht als Vergleich zum
R2-Sampling oder als universelle Cache-Diagnose ausgeben. Nächster Diagnoseschritt ist
eine unabhängige Referenz der Inferenz/Quantisierung, bevor eine Modellkonfiguration
für den Eigentümerdialog freigegeben wird. Den schwachen Stand nicht produktiv aktivieren.

## Beweiskette und Grenzen

Das erste unveränderte ZIP umfasst 20 eigene Forschungsobjekte in vier Gruppen:
Inputbelege, R1, R2 und Helfer. Canonical JSON: UTF-8, rekursiv sortierte Schlüssel,
keine zusätzlichen Leerzeichen; SHA-256 jeweils über die angegebenen Originalbytes.
Historische Windows-Pfade sind als original_path erhalten. Der Root wird über den
Manifestkörper ohne root_sha256 berechnet; jede Gruppe besitzt einen eigenen Hash.

- R1/R2 Root: `e2804c55965b62cef1a4e78f3285d112e47511ef840930c74ed06c5f1779f552`
- ZIP SHA-256: `1936ef92d7f2f2075d677ee7114278b0083a3e056c4f25f1420bfbc1df501526`
- R3 Root: `2ac951f8c943cd45fcaa75e968bb71a95a6365f56859ec3dda64187156e9b0c8`
- R3 ZIP SHA-256: `7cd2fa81e5e8e708fe1ba2490fbddf3ba9bf9063346e49bdc9962ab38e6d45a4`

Das R3-Untermanifest bindet fünf weitere Originalobjekte sowie Root und ZIP-Hash des
vorherigen Pakets. Native Node-Prüfung bestätigte die 20 R1/R2-Originaldateien, Gruppen
und Root. Nach dem Transfer wurden zusätzlich sämtliche 20 bzw. fünf ZIP-Objekte,
Archivhashes, kanonischen Roots und Elternbezug erneut auf dem zweiten Host geprüft.
Alle Manifeste sind UNSIGNED. Sie sind Teilnachweise dieses Modellversuchs und kein
abgeschlossenes historisches Full-Master-Manifest. SHA-Prüfwerte sind keine Zugänge.

Die Ressourcenwachen stoppten keinen fremden Prozess. R1/R2/R3 endeten jeweils mit
Exit 0; alle eigenen Modellprozesse und Testserver sind beendet. Stichproben-Minima
freien RAMs lagen bei 589230080 / 787607552 / 560984064 Byte; dies sind gemessene
Beobachtungen, keine garantierten Schranken. Ende R2: C 282017792 und D 551399424
freie Byte. Die native Installation blieb unverändert. Arbeiterbox und produktive
Dienste wurden nicht verändert. Kein Modell-Dauerjob und keine neue Automation.

Offen bleiben insbesondere ausreichende deutsche Antwortqualität, unabhängige
Validierung des Generierungspfads, tatsächlicher persönlicher Eigentümerzugang,
A14-/Tablet-Installation und Laufzeitprüfung, Laptop-aus, echte Zweigeräte-Sicherung,
Wiederherstellung echter Eigentümerdaten und Gesamtgeräteabnahme. Bereits vorhandene
Wiederherstellungs-Fixtures sind keine neue Geräteabnahme dieses Versuchs.

Quellen: Hersteller-Modellkarte und Dateien unter
https://huggingface.co/HuggingFaceTB/SmolLM2-135M-Instruct/tree/12fd25f77366fa6b3b4b768ec3050bf629380bac ;
ONNX Runtime: https://onnxruntime.ai/docs/install/ ;
Prepacking-Option: https://github.com/microsoft/onnxruntime/blob/main/include/onnxruntime/core/session/onnxruntime_session_options_config_keys.h .

Fortsetzung: [R7 auf dem echten Windows-Modell](real-weight-view-r7/README.md) korrigiert explizites DEFAULT und kleine Formkonstanten. Der Gewichtsverweis liefert für zwei Eingaben die exakten R4-Logithashes; keine Dialogfreigabe.


## R8: Quantisierung als kontrollierter Einflussfaktor

[Kontrollierter Gegenversuch und Belege](quantization-control-r8/README.md): bei unverändertem Ausgangspräfix bytegleiche Logits; nach zusätzlichem Token mit gemeinsam festgehaltenen Skalen/Nullpunkten maximale Präfixabweichung 19.6092 → 0 und geänderte Top-1-Positionen 9 → 0. Gilt nur für diesen öffentlichen Präfix; keine produktive Kalibrierung, Modell- oder Geräteabnahme.


## R9: Drei neue Eingaben und Cache-Aufteilungen

[Prüfbericht und Belege](held-out-cache-r9/README.md): R8 erhält die letzte ursprüngliche Präfixposition nach zusätzlichem Token bei drei neuen Eingaben bytegleich. Sechs von neun Cache-Aufteilungen sind bytegleich; Token-für-Token weicht in allen drei Fällen ab, davon einmal mit anderem Top-1. Die feste Ein-Präfix-Kalibrierung erfüllt damit keine allgemeine Cache-/Dialogabnahme. Keine produktive Übernahme.
