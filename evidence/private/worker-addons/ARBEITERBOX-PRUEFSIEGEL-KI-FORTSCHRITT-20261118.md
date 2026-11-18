# RHODIUM GERMANY — Arbeiterbox: Prüfsiegel und Fortschrittsregister
**Interner Ergänzungsstand:** 18.11.2026  
**Status:** STAGING / DOKUMENTIERT / NICHT PRODUKTIV AKTIVIERT  
**Zweck:** Separat andockbarer Prüfnachweisbaustein und Änderungs-/Forschungsregister. **Keine Änderung an der versiegelten Arbeiterbox, Mama-Box, Forschungsbox oder am ausführbaren Kern.**

## 1. Eigentümerauftrag und P=0-Grenze
Der Eigentümer beauftragt am 18.11.2026 die Aufnahme des Themas **eigenes Rhodium-Germany-Prüfsiegel** und die geordnete Nachführung der Fortschritte vom 16.–18.11. in die Vorbereitungsunterlagen für die Arbeiterbox.

**Umsetzung dieses Commits:** Nur eine zusätzliche interne Textakte auf einem getrennten GitHub-Staging-Branch. Die lokal versiegelte Arbeiterbox auf dem Windows-Laptop wurde mangels authentifiziertem Dateizugriff **nicht** aktualisiert. Es wurden keine Schlüssel kopiert, keine Dateien im Tresor geändert, keine Funktionen eingeschaltet, keine Kunden unterrichtet und keine öffentlichen Aussagen neu freigegeben.

**Trennregel:** Arbeiterbox bleibt vollständig eigenständig und unverändert; Zusatzleistungen nur als unabhängige, temporär andockbare Service-/Nachweis-Komponente nach separaten Prüfgates. Mama-/Forschungsbox bleiben privat. Keine interne Entwicklungs- oder Skalierungslogik an externe Parteien weitergeben.

## 2. Schlüsselfund — genau belegter Zustand
**KR-20261118-OPel-RSA / Status: PUBKEY-FINGERPRINT MATCH**

- Historischer Windows-SSH-Eintrag vom 11.07.2026: RSA-Schlüsselbezug im damaligen Benutzerprofil `opel-`; Fingerabdruck `SHA256:bodXtPqGXnWHjp2wD4bDeOqsGzYSHKVOAG3n4U6fRlY`.
- Aktuelle Eigentümerkonsole vom 18.11.: `Test-Path 'C:\Users\opel-\.ssh\id_rsa'` ergab `True` (Datei vorhanden oder für die aktuelle Sitzung erreichbar).
- Aktuelle Eigentümerkonsole vom 18.11.: `ssh-keygen -lf 'C:\Users\opel-\.ssh\id_rsa.pub' -E sha256` ergab `3072 SHA256:bodXtPqGXnWHjp2wD4bDeOqsGzYSHKVOAG3n4U6fRlY opel-@SamsungLaptop (RSA)`.
- **Ergebnis:** Der aktuell ausgelesene Fingerabdruck des öffentlichen RSA-3072-Schlüssels entspricht exakt dem historischen Opel-Terminal-Protokoll. Dies ist ein kryptografischer **Public-Key-Fingerabdruck**, kein Klartext des privaten Schlüssels und kein frei verwendbarer API-/Signaturschlüssel.
- **Nicht behauptet:** Nutzungs-/Eigentumsfreigabe für diesen Schlüssel; erfolgreiche Signatur durch die Arbeiterbox; Zuordnung zum ursprünglichen IONOS-/Blackbox-Siegel; nachgewiesene Entstehung bei IONOS; aktive Kunden-Siegelung.
- Bestehende separate Signaturbelege mit z. B. `PILOT-001-RSA-20261106` sind **andere Nachweis-/Key-IDs**; keine Schlüsselidentität ohne öffentlichen Fingerabdruckvergleich annehmen.

**Sicherheitsregel:** Keine privaten Schlüsseldateien, Passphrasen, Tokens oder Recovery-Codes nach GitHub, in den Chat oder in Kundenberichte übertragen. Einen früheren SSH-Zugangsschlüssel ohne nachweisbare Befugnis nicht als produktiven Kundensignaturschlüssel einsetzen. Ein dedizierter Signaturschlüssel ist für den späteren Dienst vorzuziehen, aber nicht ohne Eigentümerfreigabe neu anlegen.

## 3. Anforderung: eigenes kryptografisches Rhodium-Prüfsiegel
**SEAL-001 / derzeit ENTWURF; KEIN ausgestelltes Kundensiegel**

Vorgesehen ist ein eigenständiger, verifizierbarer Signaturanhang zu bereits abgeschlossenen und freigegebenen Prüfergebnissen. Kundenfähige Außenbeschreibung nach erfolgreicher Abnahme:

> Rhodium Germany: kryptografisch signierter Prüfnachweis für den konkret bezeichneten Datenintegritäts- oder Funktionslauf. Prüfbericht, Geltungsbereich und Signatur können anhand des bereitgestellten öffentlichen Prüfschlüssels auf Unverändertheit und Herkunft der Signatur kontrolliert werden. Keine unabhängige Zertifizierung.

Ein Nachweisdatensatz enthält minimal: Bericht-ID, Freigabe- und Prüfstatus, datensparsame Testreferenz, UTC-Zeit, freigegebene Prüfsumme des Ergebnisdokuments, Prüfumfang/Gültigkeitsgrenzen, Algorithmus/öffentliche Schlüssel-ID, externe Signaturdatei und nachvollziehbares Verifikationsergebnis. Der technische Test-PASS und die erfolgreiche **Signaturverifikation** sind verschiedene Aussagen. Das Siegel garantiert nicht automatisch Richtigkeit des geprüften Programms, Fehlerfreiheit oder externe Zertifizierung.

**Vor jeder Aktivierung zwingende Gates:**
1. Schlüsselinhaber und Berechtigung klären; bisherigen Opel-RSA-Schlüssel nur lesend identifizieren; separaten vorgesehenen Signaturschlüssel und Trust-Anker festlegen.
2. Signatur und Verifikation in isoliertem Test ohne Geheimnisexport mindestens zweimal unabhängig erfolgreich; Veränderung von Bericht/Signatur und falschem Schlüssel jeweils nachweisbar abgewiesen.
3. Unveränderte SHA-256-Kennung des versiegelten Arbeiterbox-Kerns vor/nach der *separaten* Erweiterung; kein Zugriff auf Mama/Forschung.
4. Prüfbericht ist kundenspezifisch, minimal, datenschutzkonform; keine Testdetails/Schlüssel/Interna nach außen.
5. Dokumentierte Abnahme, persönliche Eigentümerfreigabe und ausdrücklicher produktiver Release. Ohne Gates: ENTWURF, nicht automatisch versiegeln oder anbieten als vorhandene produktive Funktion.

## 4. Fortschrittsregister 16.–18. November (keine Doppelzählung)
| ID | Datum | Entwicklung / Befund | Status | Nächster kleinster Prüfschritt |
| --- | --- | --- | --- | --- |
| RG-20261116-BENCH | 16.11. | Bestehende Prüfregister und historische Resultate in einem Benchmark-Gesamtpaket konsolidiert; u. a. dokumentierte EPIC9-, Datenintegritäts-, Recovery- und Fachdaten-Testfamilien. Zahlen sind unterschiedliche Einheiten und Zeitstände, kein neu gestarteter Gesamt-Benchmark. | DOKUMENTIERT / historisch differenziert | Vor jeder Kundenbehauptung konkreten Original-Lauf, Daten- und Hashbeleg zuordnen. |
| RG-20261117-VERSTAENDNIS | 17.11. | Technisches Verständnis präzisiert: Minimal-Trigger und Empfängerzustand vom tatsächlichen Transport und Ergebnis trennen. Vorhandene historische PASS anerkennen, nur noch offene Einzelnachweise ergänzen. | ARBEITSREGEL DOKUMENTIERT | Gegen einen definierten realen E2E-Test abgleichen. |
| RG-20261117-KI | 17.–18.11. | Konzept für eigenständige KI-/Agentenarbeit weitergeführt: Kontext statt isolierter Worte, Aufgabenverkettung, Zusammenhang zwischen Begriffen, Herkunft, Zeit, Raum, Ursachen und Widersprüchen. | KONZEPT / FORSCHUNG; keine autonome Produktabnahme | Kontext-, Widerspruchs- und Aufgabenketten-Tests mit Soll/Ist und getrennten PASS-Belegen. |
| RG-20261118-MATRIX | 18.11. | Gesamtskizze einer Begriffs-/Bedeutungs-/Grammatik-/Kontextmatrix und fortlaufendes Aufgabenregister mit Vorgänger/Nachfolger dokumentiert. | KONZEPT / NICHT PRODUKTIV | Reproduzierbare Verständnisfälle und Protokolle prüfen, bevor Fähigkeiten angeboten werden. |
| RG-20261118-OWNER | 18.11. | Private Owner-KI-/Mama-Bedienung, Identitäts-/Recovery- und „Lebensschrank“-Modell skizziert; Integrationsentwurf und Gate-Auflagen referenziert (historischer Draft PR #26). | KONZEPT / DRAFT; Handy→Mama-E2E nicht bestätigt | Autorisierten Executor und zwei reale Ende-zu-Ende-Läufe nachweisen. |
| RG-20261118-KEY | 18.11. | Opel-RSA-3072-Public-Key-Fingerabdruck in aktueller PowerShell mit historischem Terminalprotokoll identisch bestätigt. | PUBLIC-KEY-FINGERPRINT MATCH; kein Signaturtest | Autorisierung und Signatur-/Verifikations-Gates getrennt prüfen. |
| RG-20261118-SEAL | 18.11. | Eigenes Rhodium-Prüfsiegel als getrenntes externes Nachweismodul spezifiziert. | ENTWURF; NICHT AUSGELIEFERT | Isolierter Pilot, doppelte Verifikation, negative Tests, Kernintegrität, Owner-Release. |

Weitere Ideen (z. B. Weltmatrix, Lebensschrank, Vermittlung, Finanz-/Partnerabläufe) bleiben Forschung/Planung bzw. separate Service-/Pipelinecontainer. Sie dürfen **nicht** allein durch diese Fortschrittsakte zu produktiven Arbeiterbox-Funktionen erklärt werden.

## 5. Herkunft, Zuordnung und offene Fragen
**Dokumentierte interne Ausgangsbasis:** `Rhodium-Benchmark-Gesamtpaket-2026-11-16.md`, `Rhodium_Germany_Verstaendnis_Skizze_2026-11-17.md`, `Rhodium_Fortlaufende_Gesamtskizze_2026-11-18.md`, `Rhodium_Gesamtskizze_Lebensschrank_Mamabox_2026-11-18.md`; GitHub-Repo `BlackboxLogicCore/rhodium-zero-point`, Benchmark-Familien F08/F09 und frühere `RHODIUM-SIGNED-WORKER-V1`-Protokolle. Hinzu kommen die direkten PowerShell-Ausgaben des Eigentümers vom 18.11.2026.

**Offen:** Hat der ursprüngliche IONOS-/Blackbox-Fingerabdruck einen anderen Schlüssel? Welche Box nutzt heute welchen Signatur-/Prüfschlüssel? Bestehen die Signatur-, Eigentums- und Isolations-Gates? Direkter Windows-C:/D:-Zugriff ist derzeit nicht verfügbar. Kein Lösch- oder Reparaturauftrag.

## 6. Release-Marker
`owner_documentation_request=YES`  
`staging_record_written=YES`  
`worker_core_changed=NO`  
`worker_binary_deployed=NO`  
`signed_customer_report_created=NO`  
`independent_certification_claimed=NO`  
`external_publication=NO`  
`production_approval=NO`  
`P0_policy=ORIGINALS_UNCHANGED`

## 7. Nachtrag 18.11.2026: neue seismische A–D-Rohwellenprüfung und KI-K1–K6

**Eigenständige private Forschungsakte gesichert:** [Rhodium KI- und Seismik-Rohwellen-Prüfplan (intern)](../research/RHODIUM-KI-SEISMIK-ROHWELLEN-PRUEFPLAN-20261118.md).

**Seismik-Prüfidee:** Mindestens drei zeitlich synchronisierte Original-Messstationen; A Einzelstation/Grundschwingungen, B räumliche und zeitliche Beziehungen, C Laufzeiten/Phasenverschiebung/Interferenz, D Gegenprüfung mit Ereignissen, Wetter und Sensorqualität. Hypothese: relationale Anomalien könnten im Einzelfall früher als Einzelamplituden auffallen. **Keine ausgeführte A–D-Prüfung und keine belegte Erdbebenvorhersage.** Ein Abruf von `IU.ANMO.00.BHZ` war wegen Zeitüberschreitung blockiert.

**Alte seismische PASS getrennt erhalten:** historische 194/194 USGS-IDs (Katalogabgleich vom 12.11.) und frühere EarthScope-Decoderstichprobe (350/350 Datensätze) sind keine A–D-Rohwellen-Testresultate.

**KI-Verständnisprüfung als neue Prüfspezifikation:** K1 Quellen-/Begriffsidentität, K2 Zeit/Ort, K3 Relations- und Ursachenabgrenzung, K4 Widersprüche/Negativtests, K5 fortlaufende Aufgaben- und Nachweiskette, K6 P=0/Byte- und Kernintegrität. **Keine neue produktive KI-Abnahme.**

Die neue Akte ist **nur auf diesem privaten Staging-Branch** angelegt. Sie ist **nicht** die aktive Arbeiterbox. Eine Übernahme bleibt den getrennten Prüfgates und persönlicher Freigabe vorbehalten.


## Nachtrag: Klavier-/BING-Fixpunktmethodik und kontrollierter Pilot (18.11.2026)

Die gesonderte private [Prüfabschlussakte](../research/RHODIUM-PRUEFABSCHLUSS-KLAVIER-DIREKTMATRIX-20261118.md) hält direkte deterministische Zuordnung registrierter Signal-/Kontext-Fixpunkte ohne Vollsuche fest. Ein unabhängiger isolierter Referenztest meldete **23/23 synthetische Fälle PASS**: Kontext-, Negativ-, Dreistationen-Synthetik- und temporäre RSA-PSS-Signaturverifikation. **Kein realer Owner-KI-PASS, keine echte Seismik-A–D-Messung und keine produktive Prüfsiegel-Abnahme.** Seitenmetadaten wurden separat geprüft; Shopify API aktuell BLOCKED. Dieser Branch ist keine ausgeführte Arbeiterbox.
