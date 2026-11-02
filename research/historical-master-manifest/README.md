# Historisches Master-Manifest: erste Originalpruefphase

Dieser isolierte Forschungsbaustein erstellt eine echte hierarchische Hashkette aus einem vorhandenen Originalregister. Er ist **kein vollstaendiges Full-Master-Manifest seit Januar** und fuehrt keine Box-Benchmarks aus.

## Implementierter Umfang

- Die Originaldateien werden lesend neu mit SHA-256 gehasht. Dateigroesse, Dateikennung und Aenderungszeit werden vor und nach dem Lesen verglichen; instabile Dateien erhalten keinen gueltigen Inhaltshash.
- Historische Pfade, Testgruppen sowie berichtete PASS/FAIL/CANCELLED-Werte bleiben getrennt von dieser frischen Datei-Integraetspruefung erhalten.
- Zu jeder Registerposition entsteht ein kanonisches Objektmanifest. Gruppen-Untermanifeste referenzieren diese Objekte; das Root-Manifest referenziert die Gruppen und die Duplikatkarte. Die unveraenderten Seed-Bytes und der verwendete Builder-Quelltext werden ebenfalls gehasht eingebunden.
- Kanonisierung: nach ASCII-Eigenschaftsnamen sortiertes JSON, ASCII-Unicode-Escapes, keine Zwischenraeume, ausschliesslich sichere ganze Zahlen. Zeitabhaengige Laufbelege liegen ausserhalb der Root-Berechnung. Zwei Laeufe ueber denselben unveraenderten Seed und Originalstand ergeben dieselbe Root-Pruefsumme.
- Gleiche Groesse und SHA-256 ergeben Referenzgruppen; sie sind keine Loeschfreigabe. Originale werden weder verschoben noch geloescht.
- Schluessel-/Credential-Pfade werden vor jedem Oeffnen ausgeschlossen. Ein bestehendes Ausgabeverzeichnis wird niemals ueberschrieben. UNC-/Netzwerkpfade und relative Originalpfade werden abgelehnt.
- Der unabhaengige Node-Pruefer berechnet alle Untermanifest-Hashes erneut und liest die erfolgreich gehashten Originale ein zweites Mal. Er prueft den Bezug jeder Position zum Seed, historische Statuswerte, Gesamtzaehler und Duplikatreferenzen. Es wird kein Builder-Code importiert oder ausgefuehrt.
- Mangels eines hier verwendbaren autorisierten Manifest-Signierers steht der Signaturstatus ausdruecklich auf **UNSIGNED**. APK-Signierschluessel werden nicht zweckentfremdet.

## Vorhandener erster Seed

`D:\RHODIUM\05_EVIDENZ\BEST-EVIDENCE-REGISTER\CONSOLIDATED-20261015\MASTER-EVIDENCE-REGISTER.json`

Der am 02.11.2026 gelesene Seed enthaelt 2.369 Positionen und 216 Gruppen. Das sind Registerpositionen beziehungsweise historische Gruppen, keine 2.369 bestandenen Tests. Diese Zahlen beschreiben den Seed, bis der Originalprueflauf ein eigenes Ergebnis geliefert hat.

## Ausfuehrung ohne neue Pakete oder Richtlinienaenderung

Die Programme verwenden ausschliesslich die Standardbibliotheken des bereits vorhandenen Python beziehungsweise Node. Der Baustein liegt ausserhalb des produktiven Box-Kerns.

```text
C:\Python314\python.exe -B -m unittest discover -s D:\Rhodium-Tests\MASTER-MANIFEST-20261102 -p test_master_slice.py -v
C:\Python314\python.exe -B D:\Rhodium-Tests\MASTER-MANIFEST-20261102\master_slice.py --index ORIGINALREGISTER.json --output NEUER_PRIVATER_AUSGABEORDNER
node D:\Rhodium-Tests\MASTER-MANIFEST-20261102\verify_master_slice.js NEUER_PRIVATER_AUSGABEORDNER\MASTER-MANIFEST.partial.json ERWARTETER_ROOT_SHA256
```

Der erwartete Root-Hash ist ein Integritaetsanker, kein geheimer Zugangsschluessel und ohne Signatur kein Eigentuemer-Authentizitaetsbeweis.

## Ausgaben

`MASTER-MANIFEST.partial.json`, zugehoeriger SHA-256-Beleg, `objects/`, `families/`, `DUPLICATE-MAP.json`, unveraendertes `SOURCE-INDEX.json`, `BUILDER-SOURCE.py`, Laufzeitbeleg `BUILD-RECEIPT.json` und ein separater `PUBLIC-SAFE.json`-Entwurf ohne interne Pfade. Der oeffentlich geeignete Entwurf ist nicht zur Veroeffentlichung freigegeben.

## Noch auszufuehrende Erweiterungen

Weitere nachweisbar zugehoerige Originalregister und die 89 Wurzeln der Inventur vom 22.10. einbeziehen; alte Namen und Archive mit ihren Mitgliedern zuordnen; Hardware-/Daten-/Cold-Warm-/Wire-Kontext pro Messung aus Originalberichten verknuepfen; vergleichbare Best-Ever-Werte ermitteln; unvollstaendige Ketten als Indizien korrelieren; moegliche kombinierte Endruns in isolierter Umgebung ausfuehren. Nichts davon wird durch diesen ersten Baustein als erledigt ausgegeben.

Die Android-Installation, echte Offline-/Ausfalltests auf Handy und Tablet, eine vollstaendige dialogfaehige Mama und die persoenliche Schluesseluebergabe sind separate noch abzunehmende Aufgaben.

## Erweiterung: historischer Bericht-Leseplan

`report_plan.py` liest ausschliesslich drei benannte CSV-Mitglieder und deren
Pruefsummenliste aus einem per SHA-256 fixierten Inventurpaket. Es extrahiert
oder startet keine archivierten Programme und oeffnet keine Bericht-Originale.
Die Registerzeilen bleiben unveraendert in hashgebundenen Untermanifesten erhalten.
Cold-/Warm-Zeilen werden nur bei identischer ID, Originalpfad und Bericht-SHA
verknuepft. Konflikte und nicht zugeordnete Zeilen bleiben separat sichtbar.
Relative, Netzwerk- und geschuetzte Ziele gelangen nicht in den Lese-Seed.

Ausgabe: `TARGETED-REPORT-SEED.json` fuer einen spaeteren echten Originalprueflauf
mit `master_slice.py`, `links/`, originale CSV-Bytes unter `registers/`,
historische Bestwert-Angaben ohne neue Rangfolge, kanonische `REPORT-PLAN-ROOT.json`
und ein privater Public-Safe-Entwurf. Der unabhaengige Node-Pruefer liest nur
diese Plan-Dateien. Sein PASS ist ausdruecklich **PASS_PLAN_HASH_CHAIN_ONLY**.
Eine Bytepruefung der Originalberichte sowie Hardware-/Zeit-/vollstaendige
Wire-Zuordnung bleiben offen. Kein alter Bestwert wird als frisch bestaetigt
ausgegeben. Die bisherigen Original-Slice-Programme bleiben unveraendert.

```text
python -B report_plan.py --archive INVENTUR.zip --expected-archive-sha256 ERWARTETER_ARCHIV_SHA256 --output NEUER_PLANORDNER
node verify_report_plan.js NEUER_PLANORDNER/REPORT-PLAN-ROOT.json ERWARTETER_PLAN_ROOT_SHA256
python -B -m unittest discover -s . -p "test_*.py" -v
```

Die echten Windows-Originalprueflaufe des ersten 2369er-Slices sind separat auf
dem Geraet belegt. Sie werden durch diesen offline erstellten Leseplan weder
wiederholt noch ersetzt. Bei dessen Erstellung ist kein Windows- oder
Android-Funktionsnachweis hinzugekommen.

## Erweiterung: originale Berichtsketten

`chain_audit.py` folgt ausschliesslich den Cold-/Warm-Sender-, Empfaenger- und
Proxy-Berichtsreferenzen von hashgebundenen, passenden Originalberichten eines
vorhandenen Teilmanifests. Es prueft Parent- und Untermanifesthashes, liest die
Bericht-JSONs stabil und erhaelt fehlende, geaenderte oder unlesbare Positionen.
Quellprogramme und Engines werden nie gestartet. Restore-Dateien werden nur
auf Existenz und Dateityp geprueft, ihre Nutzdaten werden nicht gelesen.

Bei zueinander passenden Rollen, Sessions und Vorwaerts-/Rueckzaehlern wird die
Summe beider Richtungen einmal gebildet. Sender-, Receiver- und Proxy-Zaehler
duerfen nicht dreifach addiert werden. Das Ergebnis heisst
`CONSISTENT_HISTORICAL_COUNTERS`, niemals frischer Endrun-PASS. Diese
Anwendungszaehler enthalten keinen Nachweis des TCP/IP- oder sonstigen
unteren Protokoll-Overheads. Historische Hardware und Best-Ever-Rangfolge
bleiben separat zuzuordnen. Zeiten werden als berichtete Dezimalstrings erhalten.

`CHAIN-CHILD-SEED.json` fixiert aktuell gelesene Berichte fuer einen zweiten
Originallesevorgang und den unabhaengigen Node-Pruefer. Die Pins stammen
aus dem aktuellen lesenden Audit, **nicht aus einem alten Register**; diese
Herkunft steht ausdruecklich im Seed. Das Audit bindet seinen Quelltext und
das vorgelagerte Root-Manifest ein. Ein bestehender Ausgabeordner wird abgelehnt.

```text
python -B chain_audit.py --root UPSTREAM_ROOT --expected-root UPSTREAM_SHA --output NEUER_AUDITORDNER
python -B master_slice.py --index NEUER_AUDITORDNER/CHAIN-CHILD-SEED.json --output NEUER_CHILD_SNAPSHOT
node verify_master_slice.js NEUER_CHILD_SNAPSHOT/MASTER-MANIFEST.partial.json CHILD_ROOT_SHA
```

V1.3 erhaelt veraltete Verweise und darf daneben genau den benannten Dateinamen
im `reports/`-Nachbarordner pruefen. Diese Zuordnung bleibt als
`SIBLING_CANDIDATE_NOT_HISTORICAL_IDENTITY_PROOF` sichtbar. Optionales
`--relocations INDEX.json` bindet einen expliziten, mit alten Registerhashes
versehenen Kandidatenindex ein; nur ein aktuell passender Inhaltshash erlaubt
die Zuordnung. Das ist kein Beweis einer neuen Testausfuehrung. Keine rekursive
Suche und keine Aenderung alter Berichte erfolgt. Ein geschuetzter deklarierter
Pfad darf keinen Fallback ausloesen.

Das ausdruecklich gekennzeichnete Format
`RHODIUM-NATIVE-TWO-RUNNER-STORE-AND-FORWARD-V1` mit
`not_simultaneous_live_tcp=true` wird separat als historischer Replay gefuehrt.
Ein Vergleich seiner berichteten Sende-/Lesebytes ist keine Live-TCP-Abnahme.
Auch `local-test`-Runnernamen bleiben erhalten und werden nicht zu getrennten
Hosted-Runnern umgedeutet.
