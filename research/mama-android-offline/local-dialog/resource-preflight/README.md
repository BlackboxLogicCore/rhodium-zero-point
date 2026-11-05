# Verlustfreie Ressourcenreparatur und Modellvorprüfung, 2026-11-05

Am vorhandenen Modellanschluss-Stand 9a5a6dd wurde weitergearbeitet.
Windows-Tresor frisch online; ADB weiterhin ohne autorisiertes Gerät.
Kein vorhandener Dienst wurde gestoppt. Keine Dateien wurden gelöscht.

## Ausgeführt

Die drei separat angelegten offiziellen Android-Toolarchive wurden vor und nach
NTFS-Komprimierung ihrer Extraktionen gegen die bestehenden offiziellen Pins
geprüft. Alle 11.823 extrahierten Dateien (564984181 logische Byte) wurden jeweils
streamend direkt mit den ZIP-Originalbytes verglichen und SHA-256-gehasht.
Der Dateisatz musste exakt den Archiven entsprechen; Reparse Points wurden abgewiesen.

Nur diese drei Verzeichnisse wurden mit Windows compact.exe komprimiert:

- D:\Rhodium-Tests\ANDROID-BUILD-TOOLS-20261102\jdk.zip.extracted
- D:\Rhodium-Tests\ANDROID-BUILD-TOOLS-20261102\platform-35_r02.zip.extracted
- D:\Rhodium-Tests\ANDROID-BUILD-TOOLS-20261102\build-tools_r35_windows.zip.extracted

Alle drei compact-Aufrufe Exit 0. Byte-/SHA-Inventar vor und nach der Änderung
identisch; beide Inventardateien anschließend unabhängig mit Get-FileHash bestätigt:
`fae014b19d0a9e11d454c366f23cce56b3ee1cd3250b7ed3b2303abbe84aafbc`.

Der freie Platz auf D stieg während des begrenzten Laufs von 757243904 auf
880910336 Byte, Differenz 123666432 Byte (117,94 MiB). Diese Differenz ist eine
Laufwerksmomentaufnahme und kann durch parallele Systemaktivität beeinflusst sein.
Laufzeit 97,812 Sekunden. Java 17.0.20, javac 17.0.20 und AAPT2 2.19-11948202
starteten danach jeweils erfolgreich. Kein erneuter Android-App-Build.

Rohbelege mit vollständigem Dateiinventar und Befehlsausgaben bleiben unter
`D:\Rhodium-Tests\TOOLKIT-NTFS-COMPRESSION-20261105-R1`.

## Tatsächliche Modellvorprüfung

Offizielle Metadaten wurden frisch über HTTPS gelesen. Qwen2.5-0.5B-Instruct-GGUF,
Revision 9217f5db79a29953eb74d5343926648285ec7e67, Q2_K hat 415182688 Byte,
SHA-256 9ee36184e616dfc76df4f5dd66f908dbde6979524ae36e6cefb67f532f798cb8.
Das ist ein Metadatenpin; die Modellbytes wurden noch nicht heruntergeladen.

Das offizielle llama.cpp b12125 Windows-CPU-Archiv wurde dagegen vollständig
heruntergeladen, 24730921 Byte; Python-Hash und unabhängiges Get-FileHash passen
zum SHA-256 aus den offiziellen GitHub-Release-Metadaten:
`968091ccb8c230e0cf7e0eed386310703bebae4a4fd4375f0c57db53958307d8`.
Das ist keine zusätzlich verifizierte Authenticode- oder Attestationssignatur.

R1-Auswahl aller DLLs plus Server und Lizenz: 51523357 Byte. Reserveprüfung
D_RESERVE_INSUFFICIENT vor Extraktion und Modell-Download. R2 berechnete stattdessen
die PE-Import-Abhängigkeiten von Server/Server-Impl plus zwei dynamisch geladenen
CPU-Backends (x64/Haswell); Auswahl 28924701 Byte, 11 Objekte. Auch R2 stoppte
vor Extraktion und Modell-Download. Kein Laufzeitprogramm aus diesem Archiv gestartet.

Die Schutzreserve wurde nicht abgesenkt: D mindestens 384 MiB zusätzlich zum
vollständigen geplanten Download/Extrakt, C mindestens 256 MiB. R2 benötigte somit
846760573 freie Byte auf D; beobachtet waren 823390208, Differenz 23370365 Byte.
Das ist nur die Speicherplatzvorprüfung, keine Zusage ausreichenden RAMs oder
Modellqualität. C hatte zuletzt 293859328 freie Byte. Alle gestarteten Helfer sind
beendet. Kein neuer Dauerjob.

Erhaltene Ablage: `D:\Rhodium-Tests\OWNER-LOCAL-MODEL-20261105-R1` mit verifiziertem
Runtime-ZIP und R1-Auswahlbericht. R2-Auswahl steht im abgeschlossenen Prozessprotokoll.
Der separate echte Modell-Probehelfer auf Windows wurde vorbereitet, aber nicht
aufgerufen. Kein INPUT-RECEIPT oder MODEL-PROBE-PASS liegt vor.

## Weiter und zurück

Die Werkzeugkomprimierung ist mit `compact.exe /U /S:<exakter Verzeichnispfad> /A /Q`
pro obigem Verzeichnis umkehrbar. Vor Entpackung muss der zusätzlich notwendige
freie Platz vorhanden sein. Anschließend wieder mit den erhaltenen gepinnten ZIPs
byteweise vergleichen. Kein Entkomprimieren bei aktuell knappen Reserven nötig.

Den Komprimierungshelfer nicht unverändert erneut starten: Er verweigert ein
vorhandenes Ausgabeverzeichnis. R2 kann erst nach frischer Platz-/RAM-Prüfung und
Prüfung etwaiger paralleler Arbeiten fortgesetzt werden. Das vorhandene Runtime-ZIP
verwenden; keine doppelte Beschaffung. Keine produktive Bereinigung zur Umgehung
der Reserve. Bei ausreichender Kapazität Runtime-Auswahl, Modellhash, Herkunft und
Lizenz prüfen, dann einen zeitlich begrenzten echten Modelltest durchführen.

Es gab keine Änderung an Mama-Kern, Arbeiterbox, Apps, Eigentümerdaten oder Schlüsseln.
Modell-Dialog, Android-Installation, Laptop-aus, echter Zweigeräte-Restore und die
Gesamtabnahme bleiben offen. Der Ressourcenbericht ist UNSIGNED.
