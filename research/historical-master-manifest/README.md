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
