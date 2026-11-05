# Eigentümerdialog und lokale Modellsitzungen – Forschung 2026-11-05

Ausgangspunkt remote 1ca7daac772e3b2b46e79e9c2260b0ae46c60ae2, lokal
25882f4664996bb1c8a7a2e7b0c3286da180b15d. Frisch gelisteter Windows-Tresor
online, keine eigenen älteren Helfer laufend, ADB-Geräteliste leer.
Platz C 290430976 Byte, D 823390208 Byte; freier RAM 835368 KiB.
Der zuvor gesperrte Modell-Download wurde unter diesen Bedingungen nicht wiederholt.

## Neue Implementierung

`session_model_dialog.py` verwaltet ausschließlich vorübergehende Modellverläufe
für bereits durch den Eigentümer-Handler authentifizierte Sitzungen. Es ist selbst
kein Authentisierungsmechanismus. Höchstens 16 Sitzungen standardmäßig, konfigurierbar
bis 64; Ablauf standardmäßig 15 Minuten, im Kandidaten passend zur bisherigen
Websitzung eine Stunde. Höchstens acht vollständige Frage/Antwort-Paare und 32768
UTF-8-Inhaltsbyte pro Sitzung. Älteste vollständige Paare werden bei Bedarf entfernt;
`history_trimmed` kennzeichnet dies. Sehr lange Antworten werden vollständig
zurückgegeben, aber nicht als zukünftiger Kontext gespeichert. Kein dauerhaftes
Chatarchiv, keine neue Backup-/Restorefunktion und keine garantierte RAM-Überschreibung.

Eine laufende Antwort sperrt nur ihre eigene Sitzung. Andere Sitzungen können
fortfahren. Unbekannte/abgelaufene Sitzungen dürfen nichts an den Modellserver
senden; nach Schließen und Wiederöffnen wird eine alte laufende Antwort verworfen.
Fehlgeschlagene Anfragen verändern den gespeicherten Verlauf nicht. Keine Werkzeuge,
keine Forschungswarteschlange, keine automatische Übermittlung von Core-/Ownerdaten.
Der bestehende Client akzeptiert ausschließlich den numerischen Loopback-Endpunkt.

`build_owner_dialog_candidate.py` liest den vorhandenen Windows-Webdialog und baut
eine separate Kopie mit explizitem, standardmäßig abgewähltem Modellmodus.
Schnellbefehle bleiben auf dem bisherigen Regelpfad. Der Modellmodus fällt bei
Fehlern oder fehlender Konfiguration nicht auf eine Auftragsanlage zurück.
Antworten heißen `MODEL_RESPONSE_UNVERIFIED`, Fehler sind ausdrücklich markiert.
Der Kandidat nutzt nur bei expliziter Prozesskonfiguration
`RHODIUM_LOCAL_MODEL_ENDPOINT` und `RHODIUM_LOCAL_MODEL_ID`; Standard ist keine
Modellanbindung. Eine Konfiguration wäre noch keine Qualitäts- oder Geräteabnahme.

## Tatsächlich ausgeführt

- Linux/Python 3.12: komplette neue Python-Komponentensuite 19/19 in 5,161 Sekunden.
  Darin 10 unveränderte Transporttests und 9 neue Sitzungsfälle. Der vorherige Stub
  scheiterte in den neun neuen Fällen mit sieben Assertionfehlern und zwei Fehlern.
- Windows/Python 3.14: dieselben 19/19 Fälle in 7,866 Sekunden.
- Windows: 11/11 HTTP-Integrationsfälle mit den tatsächlichen `Handler`-/`prune`-
  Definitionen aus der erzeugten Kopie in 3,278 Sekunden. Zwei echte lokale HTTP-
  Verbindungen pro Dialogfluss: Testclient zum Handler und Handler zum Modell-Fixture.
- Windows/Node: das tatsächliche Kandidaten-Frontend mit DOM-/fetch-Fixture in
  0,135 Sekunden ausgeführt, vier Anfragen mit geprüftem Standardmodus, explizitem
  Modellmodus, erhaltenem Schnellbefehlmodus und CSRF-Header. Kein echter Browser.

Die HTTP-Prüfung extrahiert nur Handler/prune per AST. Modulstart, Tailscale-Abfrage,
produktive Statusleser und Auftragsfunktionen wurden nicht ausgeführt. Stattdessen
wurde eine öffentliche Fixture-Identität an den unveränderten Authentisierungs-
prüfungen verwendet. Das ist kein Beweis echter Tailscale-Anmeldung oder TLS.
Die allgemeinen Modellantworten stammen aus einem ausdrücklich markierten
HTTP-Testserver, der kein Sprachmodell enthält. Kein echter KI-Dialog-PASS.

## Gefundener und im Kandidaten behobener HTTP-Fehler

R1 scheiterte auf Windows bei einer abgelaufenen Sitzung mit WinError 10053: Der
Handler konnte schließen, während noch Anfragedaten ungelesen waren. Neun der zehn
R1-Integrationsfälle waren erfolgreich; das wurde nicht als Gesamt-PASS gewertet.

R2 liest zunächst höchstens 3000 Anfragedatenbyte mit zusätzlicher Zwei-Sekunden-
Deadline für den Body. Erst danach erfolgen Authentisierung, Origin-/CSRF-Prüfung
und Dispatch. Kein JSON-/Modell-/Regeldispatch vor Authentisierung. Der bisherige
Handler lehnt unverändert ab; die kleine Body-Annahme vermeidet den beobachteten
Windows-Verbindungsreset im geprüften Lauf. Unvollständige Bodies werden
begrenzt abgewiesen. Keine harte Echtzeitgarantie oder vollständige HTTP-Härtung
wird hier behauptet.

Der neue Unvollständigkeitsfall wurde vor der Reparatur am Originalhandler
beobachtet rot ausgeführt; nach der Reparatur bestanden alle elf Fälle, einschließlich
fehlender Anmeldung, falschem Origin/CSRF, abgelaufener Sitzung, getrennten Sitzungen,
Modellfehler und erhaltener Regelroute.

## Belege und Erhalt des Ausgangsstands

Windows: `D:\Rhodium-Tests\OWNER-DIALOG-MODEL-INTEGRATION-20261105-R1`.
Darin bleiben R1-Kandidat und Fehlerprotokoll erhalten. `candidate-r2` enthält die
geprüfte Kopie. R1-/R2-Receipts und Prüfprotokolle sind getrennt. Kein vollständiger
Kandidatendienst wurde gestartet; nur beendete Testserver auf zufällig zugeteilten
Loopback-Ports. Kein zusätzlicher Dauerjob oder Tailscale-Serve-Eintrag.

`WINDOWS-VERIFICATION-R2.json` SHA-256
`15453f5ead9fd605228c24b641c36888e2bb547cbd94f5d511e149a132a9237d`.
Die JSON-Kopie im Repository ist zur Lesbarkeit neu serialisiert.

Unabhängiges Get-FileHash bestätigte danach:

| Objekt | SHA-256 |
| --- | --- |
| Laufender Original-OwnerDialog, unverändert | ee034df0a36f6234e62e33fce24d69c5fcde807633ac3c53c8e558db722dfb27 |
| Forschungskandidat R2 | 56824cb6cad55a6b88a9b53243bc69b93ac2e2b4927174485cee4d2fb55ea74c |
| Neue Sitzungsverwaltung | 53b9c889a915d131cefbd7c64bcedff77c84f2d74b77730dd50b8716e6c3cde5 |

Alle vier Originaldateien des Webdialogs wurden zusätzlich vor und nach dem Lauf
mit ihren Pins verglichen. Keine produktive Datei, App, Eigentümerdatei oder
Schlüsselablage geändert. Der native OwnerAgent und die Arbeiterbox blieben unberührt.
Keine geschützte Originaldatei aus dem Windows-Dienst ins Repository kopiert; dort
liegen die neuen externen Helfer, Patchregeln und Nachweise.

## Reproduzierbarkeit und nächste Schritte

Komponentenprüfung: `python -B -m unittest discover -s local-dialog -p 'test_*.py'`.
Der vorhandene Workflow enthält nun diesen Schritt, ohne neue Push-Trigger.
Kein Cloud-Build wurde gestartet. Java-/APK-/historische Audits unverändert nicht
neu gezählt. Die Windows-Handlerprüfung verlangt die vorhandene private Quelle;
Der Builder verweigert abweichende Quellpins. Die Prüfskripte sind Forschungshelfer;
der Windows-Treiber prüfte ihre übertragenen Quellen vor Ausführung gegen SHA-256.
Ein vorhandenes Kandidatenverzeichnis wird nicht überschrieben.

Nächster produktbezogener Schritt bleibt ein hinreichend versorgter, hashgesicherter
lokaler Modellserver, dann echte mehrstufige Dialoge und Qualitätsprüfung über den
Kandidaten. Vor einer Übernahme den dann aktuellen Dienst- und Quellstand erneut
prüfen und sichern. Die R2-Kopie nicht als installiert ausgeben. Echte Browser-,
Tailscale-, A14-/Tablet-, Laptop-aus-, Zweigeräte-/Restore- und Gesamtprüfung bleiben
offen. Keine allgemeine Fehlerfreiheit aus diesen begrenzten Tests ableiten.
