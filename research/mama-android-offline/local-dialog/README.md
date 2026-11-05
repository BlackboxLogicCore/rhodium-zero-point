# Externer lokaler Modellanschluss – Forschungsstand 2026-11-05

Implementiert ist ein Python-stdlib-Client für einen separat betriebenen lokalen
Modellserver mit `/v1/chat/completions`. Dieser Client enthält kein Sprachmodell.
Er wurde weder mit der Android-App noch mit dem produktiven OwnerDialog verbunden.
Mama-Kern und Arbeiterbox werden durch diesen Baustein nicht gelesen oder geändert.

Nur `http://127.0.0.1:<port>/v1/chat/completions` wird akzeptiert, ohne Zugangsdaten,
Query oder Fragment. Keine DNS-Auflösung, Proxy-Umgebung, Weiterleitung oder
Werkzeugausführung. Nachrichten sind begrenzt, Rollen alternieren, der Systemtext
wird vom Client gesetzt. Gesprächsverlauf bleibt im Prozessspeicher. Keine
automatische Übernahme von Ownerdaten. Antworten müssen zur konfigurierten
Modellkennung passen, ein Textende melden und dürfen keine Toolaufrufe enthalten.
Modellkennung ist eine Serverangabe, kein kryptografischer Modellnachweis.
Socket-Timeout 30 Sekunden und zusätzliche Deadline beim Lesen des Antwortkörpers;
keine harte Echtzeit- oder gesamte HTTP-Header-Deadline zugesichert.

## Tatsächlich ausgeführte Prüfung

`python -m unittest discover -s research/mama-android-offline/local-dialog -p 'test_*.py'`

Alle 10 Tests der neuen Python-Komponente bestanden auf Linux/Python 3.12 in
5,031 Sekunden und auf Windows 11/Python 3.14 in 7,244 Sekunden.
Zuvor zeigte der Stub 21 Assertionfehler in diesen zehn Tests. Quellen auf Windows
vor Ausführung mit Python SHA-256 und anschließend unabhängig mit Get-FileHash
gegen die lokalen Quellen geprüft. Beide Quellen stimmen überein.

Es sind echte HTTP-Anfragen an einen Loopback-Testserver mit kontrollierten,
öffentlichen Antworten. Mehrere Gesprächsrunden, Unicode, Zielbeschränkung,
Rollen-/Mengengrenzen, Redirect, falsches Modell, Toolaufruf, leere/abgebrochene
Antwort, übergroße/kaputte Antwort und Verbindungsfehler werden geprüft.
Der Testserver ist kein Sprachmodell. Kein Modell-, Qualitäts-, Android-,
Laptop-aus-, Backup-, Restore- oder Geräteausfall-PASS folgt daraus.
Unveränderte Java-Suiten und der bereits fertige APK-Build wurden nicht wiederholt.

Windows-Ablage: `D:\Rhodium-Tests\OWNER-LOCAL-MODEL-TRANSPORT-20261105-R1`.
Dort liegen Quellen, `run-verification.py`, `TEST.log`, `VERIFICATION.json`.
Der abgelegte Bericht hat SHA-256
`2345f09af56b1eba396aed28a18258e020bf2e6da5e383bbc5838cbcd189e19d`.
Die in diesem Verzeichnis gespeicherte JSON-Kopie wurde zur Lesbarkeit neu serialisiert.

## Fortsetzung und tatsächliche Grenzen

Aktueller Branch vor dieser Erweiterung remote `17dc82f839dad580327cb69c84608942e322a8e1`,
lokal `564403162f01362ac6df6c0f92892f4e4d495c69`. Windows frisch online,
ADB-Geräteliste leer. Kein autorisiertes Handy/Tablet für Laufzeittests sichtbar.
Aktiver OwnerAgentV2-Quellhash unverändert
`587bac8956e0672e8eee757ec91b6345519a96879132f9e64d4e63210ab8fd21`.
Listener 18477 und 18581 gehörten den vorhandenen Prozessen 21352 und 24744.

Ressourcenmomentaufnahme: C frei 297766912 Byte, D frei 760152064 Byte;
freier physischer Speicher 959084 KiB bei 8064488 KiB insgesamt, Intel Core 3 100U.
Kein Modell-/Runtime-Download unter dieser knappen Reserve gestartet, keine Daten
bereinigt und keine Dienste gestoppt. Gezielte Modellpfade lieferten keinen Fund;
das ist keine vollständige Rechnerinventur. Offizielle Qwen- und llama.cpp-Quellen
wurden nur recherchiert, nicht installiert oder als verifiziertes Paket ausgegeben.

Nächster Integrationsschritt ist ein hashgesichert vorhandenes bzw. bei ausreichender
Reserve bezogenes Modell in einem separaten lokalen Runtime-Prozess. Modellhash,
Runtime-Herkunft, Lizenz und Hardware vor Start prüfen. Danach echte freie und
mehrstufige Dialoge über diesen Client ausführen, Inhalte auf Qualität prüfen und
erst anschließend den bestehenden OwnerDialog mit geeigneter Sicherung anbinden.
Android bleibt bei seinem bisherigen Offline-/Netzwerk-Berechtigungsumfang.

Für einen später bestätigten lokalen Server lautet der manuelle Forschungsaufruf:
`python local_model_dialog.py --endpoint http://127.0.0.1:PORT/v1/chat/completions --model MODELLKENNUNG`

`PORT` und `MODELLKENNUNG` sind Platzhalter; es wurde kein zusätzlicher Dauerjob
angelegt. `/exit` beendet die Sitzung. Antworten sind ungeprüfte Modellvorschläge.
Dieser Teilstand erfüllt die Gesamtgeräteabnahme noch nicht.
