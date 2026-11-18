# Mama-Matrix: geschützter Steuerungs- und Integrationstest

Status: VORBEREITET, NICHT VERBUNDEN. Keine Änderung an Mama-, Forschungs- oder Arbeiterbox.

## Vorhandene Anschlüsse
- Owner Voice V2: `/health`, `/api/chat`; ohne autorisierten Executor: `QUEUED_NOT_EXECUTED`.
- Lokaler OwnerDirectMCP laut internem Inventar: `127.0.0.1:18477`; authentisierter Aufruf bislang nicht verifiziert.
- Private Bridge: begrenzte Aufgaben, keine beliebigen Fernbefehle.

## Adapter-Vertrag (nur für isolierten Prototyp)
Eingabe: `{request_id, question, mode:"read_only", deadline_ms}`.
Ausgabe: `{request_id, status, answer, evidence, engine_id, timestamp}`.
Zulässige Statuswerte: `PASS`, `FAIL`, `BLOCKED`, `UNSUPPORTED`.
Ein Adapter darf ausschließlich an einen lokal verifizierten, authentisierten Owner-Executor gebunden werden; keine generische Shell, keine Token in Logs, kein Remote-Listener, kein Schreibzugriff auf Boxen.

## Integrations-Gates
1. Authentisierung: unberechtigter Zugriff wird abgewiesen; keine Zugangsdaten im Nachweis.
2. Identität: Antwort ist nachweislich vom Mama-Box-Dienst, nicht aus einer simulierten Antwort.
3. Sprachtest: „Warum öffnet sich die Autotür nicht?“ erkennt Fragewort, Negation, Verb, Nomen.
4. Kontexttest: „Schloss“ unterscheidet Türschloss von Bauwerk; Kontextwechsel nachvollziehbar.
5. Graphentest: Tür ↔ Autotür ↔ Auto; Scharnier, Schloss, Dichtung; Rückweg überprüfbar.
6. Ursachen: mögliche Ursachen sind von bestätigten Befunden getrennt.
7. Zeit/Raum: zeitliche und örtliche Relationen nachweisbar.
8. Widerspruchstest: widersprechende Quellen werden markiert, nicht still überschrieben.
9. Vollständigkeit: fehlende Kanten/Belege werden als unbekannt ausgewiesen.
10. Wiederholbarkeit: zwei identische Testläufe mit gleichen Eingangsdaten, Ergebnis und Nachweisvergleich.
11. P=0: vor/nachher Hashes geschützter Dateien, keine Mutation; Abbruch bei Abweichung.
12. E2E: Handy → autorisierte Steuerung → echte Mama-Box → Antwort → Handy, mit korreliertem request_id.

## PASS-Kriterium
`GESAMTMATRIX_PASS` nur, wenn Gates 1–12 mit Rohbelegen bestanden sind. Bei fehlendem authentisiertem Mama-Box-Zugriff: `BLOCKED`; bei nicht unterstützter Funktion: `UNSUPPORTED`. CI-/GitHub-Erfolg allein ist kein Geräte- oder Mama-Box-E2E-Nachweis.

## Nächster sicherer Schritt
Den lokalen OwnerDirectMCP-Adapter und seine erlaubten Methoden am tatsächlichen Owner-Gerät **lesend** prüfen; nur bei erfolgreicher Authentisierung den isolierten Test ausführen. Niemals einen Authentisierungs- oder P=0-Schutz umgehen.
