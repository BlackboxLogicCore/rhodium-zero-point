# Rhodium Owner Voice V2 — private Sprachkonsole

Ausgangsbasis: vorhandene Owner Mobile V1. Die Boxen und ihre Sicherheitsregeln bleiben unangetastet.

## Was funktioniert

- Android-Browser: Spracheingabe via SpeechRecognition, falls Browser verfügbar; Sprachausgabe via SpeechSynthesis
- Freisprechen: erkannte Sprache optional sofort als Auftrag senden, Antwort vorlesen. Zum Aktivieren des Mikrofons ist ein Tippen nötig.
- Auftragsjournal und lokaler JSON-Export der V1
- Eigenständiger lokaler HTTP-Dienst mit `/health`, `/api/chat`, Sitzungsprüfung und Audit-Journal (nur SHA der Aufträge)
- Keine externen Veröffentlichungen oder Datenfreigaben

## Was **noch nicht** funktioniert

- Kein autonomes KI-Modell im Paket. Ohne angeschlossenen bestehenden Owner-Executor lautet der Status **QUEUED_NOT_EXECUTED**.
- Keine nachgewiesene Smartphone-zu-Mama-Box-Verbindung. Der Dienst bindet ausschließlich `127.0.0.1` und ist nicht aus dem Internet erreichbar.
- Kein unbeaufsichtigtes Dauer-Mikrofon, keine native Android-APK. Für echte KI-Gespräche muss ein erlaubter Modell-/Agent-Dienst integriert werden.

## Lokaler Test

Windows PowerShell im Ordner mit `server.py`:

```powershell
py -3 server.py
```

Browser: `http://127.0.0.1:18721`; Status `http://127.0.0.1:18721/health`.

**Wichtig:** Die bestehende V1-Oberfläche erwartet für den echten Agent-Auftrag einen autorisierten HTTPS-Endpunkt; sie spricht den lokalen `server.py` nicht ohne entsprechende sichere Gateway-Integration an. Den Sitzungsschlüssel niemals als öffentliches Token verwenden. Private Remote-Bereitstellung nur über eine kontrollierte HTTPS-Verbindung mit zusätzlicher Authentisierung.

Optionale lokale Executor-Schnittstelle: Um einen **vorher überprüften und freigegebenen** einzelnen ausführbaren Agent-Adapter zu verwenden, `RHODIUM_OWNER_EXECUTOR` auf dessen vollständigen Pfad setzen. Der Adapter erhält UTF-8-Auftrag auf stdin, liefert eine Textantwort auf stdout. Nie auf einen Shell-Interpreter, frei eingebbare Pfade oder externe Veröffentlichungsaktionen verweisen. Ohne diesen Adapter wird nichts ausgeführt.