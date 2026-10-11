# Rhodium Germany – Fachbeschreibung und Benchmark-Einordnung

**Status: INTERNER TECHNISCHER ENTWURF.** Keine öffentliche Produktfreigabe, unabhängige Zertifizierung oder Wettbewerbsplatzierung. Stand: 11. Oktober 2026.

## Systemübersicht

Rhodium Germany ist eine modular organisierte Entwicklungs- und Prüfplattform für datenbezogene Verarbeitungsabläufe. Die dokumentierten Anwendungsfelder umfassen verlustfreie Datenkompression, Integritätskontrollen, selektive Wiederverwendung bereits vorhandener Datenblöcke, kontrollierte Datenannahme, Wiederherstellung nach Übertragungs- oder Verarbeitungsstörungen und nachvollziehbare Benchmark-Auswertung.

Die Entwicklungsarchitektur trennt experimentelle Komponenten von freigegebenen produktiven Komponenten. Für Kunden und Prüfer sollen ausschließlich isolierte Testkomponenten und definierte Schnittstellen bereitgestellt werden; interne Algorithmen und geschützte Konfigurationen gehören nicht zum öffentlichen Nachweispaket.

Diese Beschreibung benennt **Entwicklungsziele und dokumentierte Prüfgegenstände**. Sie behauptet nicht, dass sämtliche Komponenten bereits als marktreife Produkte, Sicherheitszertifizierungen oder branchenübergreifende Leistungsgarantien vorliegen.

## Technische Prüfprinzipien

**1. Verlustfreie Wiederherstellung.** Zu einer Eingabe werden eindeutige Prüfwerte (insbesondere SHA-256) dokumentiert; die Wiederherstellung ist nur bestanden, wenn Eingabe und rekonstruierte Ausgabe byteidentisch sind. Ein korrektes Restore beweist Datenintegrität in der getesteten Konfiguration, nicht automatisch hohe Kompression.

**2. Vollständige Nutzlastbilanzierung.** Für jede Kompressions- oder Übertragungskennzahl müssen sämtliche tatsächlich erforderlichen Ressourcen berücksichtigt werden: codierte Nutzdaten, Metadaten, Wörterbücher, Schlüssel-/Kataloginformationen, Versionen und ggf. bereits auf Empfängerseite vorhandene Daten. Die Aktivierung bereits vorinstallierter Daten mit einem kurzen Trigger ist nicht dasselbe wie die selbstständige Übermittlung beliebiger unbekannter Daten über wenige Bits.

**3. P=0 als Freigabepolitik.** Das Projektprinzip P=0 wird hier operationalisiert als „keine Freigabe bei fehlendem Prüfbeleg und keine Verschlechterung gegenüber einer vorab definierten Baseline“. Das ist eine **Prüf- und Entscheidungsregel**, kein Beweis mathematisch null Fehlerrisiko.

**4. Vergleichbarkeit.** Benchmarks sind nur innerhalb derselben Datenquelle, Eingabemenge, Hardware-/Softwarekonfiguration, Kompressions-/Dekompressionsstrategie und Messdefinition vergleichbar. Cold- und Warm-Läufe werden getrennt ausgewiesen. Cachetreffer können Warm-Übertragung massiv verkleinern; dafür nötige vorinstallierte Daten sind offenzulegen, ohne die zugrundeliegende Implementierung zu verraten.

**5. Schutz und Nachvollziehbarkeit.** Öffentliche Nachweise können Datenquellen, Testzeiten, Messwerte, Eingabe-/Ausgabe-Hashes, Vergleichssysteme und Versionsmanifest enthalten. Geschützter Quellcode, Kundendaten, private Schlüssel und interne Matrixdetails bleiben ausgeschlossen. Zwei unabhängige PASS-Prüfungen und ein Freigabemanifest sind Voraussetzung für eine Kunden-/Außenfreigabe.

## Technische Anwendungsfelder

| Anwendungsfeld | Was Rhodium überprüfen bzw. verbessern soll | Abnahme-/Bewertungskriterien |
|---|---|---|
| Kompression und Datenübertragung | Verlustfreie Reduktion von Übertragungsvolumen | Vollständige Wire-Bytes inkl. Overhead, Restore-SHA, Kompressions-/Dekompressionszeit |
| Telemetrie und wiederkehrende Datenströme | Vorhandene Blöcke wiedererkennen und gezielt referenzieren | Cold/Warm getrennt, Cacheumfang, Cache-Vorhaltung und Bandbreite |
| Zugangsgate / Türsteher | Eingaben klassifizieren, Integrität prüfen, nicht freigegebene Daten zurückweisen | Fehlerraten, definierte Angriffsmuster, Reproduzierbarkeit, getrennte Testumgebung |
| Wiederherstellung | Daten nach Verarbeitung oder Transport korrekt rekonstruieren | Bytevergleich, SHA-256, Fehlerfallprüfung |
| Automobil-/Industrie-/Robotikdaten | Ressourcenbedarf und Übertragung definierter Datenströme messen | Durchsatz, Latenz, CPU-/RAM-Peak, Echtzeitgrenzen separat belegen |
| Seismik / Raumfahrt / Wissenschaft | Reproduzierbare Tests mit dokumentierten Datensätzen | Originalquelle, Datensatzlizenz, Erfassungskette und Restore-Nachweis |
| Nachweisservice | Prüfbare Evidenz an Auftraggeber übergeben | Messmanifest, Baseline, zweite PASS-Prüfung, keine unzutreffenden Zertifizierungsbehauptungen |

## Bisherige Ergebnislage – ausdrücklich nachgewiesene Reichweite

Die aktuell gelisteten lokalen Berichte umfassen u. a. einen bitidentischen **enwik9-1-GB-LZMA-Referenzlauf** mit 230.153.052 übertragenen Archivbytes und einen **100-MB-Teiltest**, in dem XML-Vortransformation plus LZMA einen 66.610 Byte kleineren Archivwert als die lokale Referenz lieferte. Keines davon belegt einen Hutter-Preisrekord.

Ein separater Gatekeeper-Test mit zwei kleinen Prüfpaketen meldete bestandenen Restore und SHA-256-Prüfung. Die in diesem Ablauf verwendete 9-Bit-Steuerung darf nicht als universelle 9-Bit-Kompression des Paketinhalts dargestellt werden: zusätzliche komprimierte Nutzlast wurde übertragen. Siehe [BEST-EVIDENCE-REGISTER-20261011.md](BEST-EVIDENCE-REGISTER-20261011.md).

Der Bibliotheksbericht `Rhodium-Spickzettel-2026-10-07.md` referenziert 558 Cold/Warm-Berichte mit gemeldeten bitidentischen Wiederherstellungen. Diese Zahl beschreibt **ausgewertete Report-Aussagen**, nicht 558 hier neu unabhängig ausgeführte Tests oder 558 Verbesserungen. Einige Reduktionswerte in den Berichten sind negativ, also Datenvergrößerungen. Siehe [LIBRARY-SOURCE-INDEX-20261011.md](LIBRARY-SOURCE-INDEX-20261011.md).

## Kaggle: fachliche Eignung und Teilnahme

Kaggle prüft eine **wettbewerbsspezifische Aufgabe**. Für Klassifikationswettbewerbe sind Vorhersagen in einem vorgeschriebenen Dateiformat und eine reproduzierbare Bewertungsmetrik erforderlich; Kompressionsraten sind dort allein kein bewertbares Ergebnis.

| Vorherige Kandidatenliste | Eignung / Anforderung | Stand |
|---|---|---|
| Playground S6E10, Airline Satisfaction | Tabellarische binäre Klassifikation, ROC-AUC, final 31.10.2026; Merchandise, kein Geldpreis | **Aufgabe geprüft; kein Kaggle-Probelauf** |
| Titanic | Binäre Klassifikation; Testdaten und zulässiges Format erforderlich | Noch kein Probelauf |
| House Prices | Regressionsaufgabe; Preisvorhersagen nötig | Noch kein Probelauf |
| Spaceship Titanic | Binäre Klassifikation | Noch kein Probelauf |
| Store Sales | Zeitreihenprognose | Noch kein Probelauf |
| ARC Prize 2026, ARC-AGI-2 | Eigenständige visuelle Abstraktion / Reasoning; Preisgeld möglich | Kein nachgewiesener passender Rhodium-Löser |
| ARC Prize 2026, ARC-AGI-3 | Interaktive/agentische Aufgaben; Preisgeld möglich | Kein nachgewiesener passender Rhodium-Löser |
| Kaggriculture | Interaktiver landwirtschaftlicher Simulations-Agent | Kein geeigneter Rhodium-Agent getestet |
| Biohub Cell Tracking | Visuelles 3D-Tracking biologischer Strukturen | Keine entsprechende Lösung getestet |
| RSNA Knee Abnormality Detection | Multimodale medizinische Bilder; 12 Labels und AUC; für Einreichung Notebook/Regelkonformität nötig | Keine entsprechende Lösung getestet |

**Quellenhinweise für vorläufige Wettbewerbsprüfung:**
- https://www.kaggle.com/competitions/playground-series-s6e10
- https://www.kaggle.com/competitions/rsna-knee-abnormality-detection
- https://www.kaggle.com/competitions

**Operativer Status 2026-10-11:** Desktop-Commander-Rechner wieder online. Das Kaggle-CLI ist installiert, doch ein echter `kaggle competitions list`-API-Test wurde mit `Authentication required` abgewiesen. Ein Wettbewerbsprobelauf wurde hier deshalb **nicht gestartet**. Die Anmeldung ist separat mit bestehenden Berechtigungen zu klären; keine Schlüssel in GitHub-Dateien oder Chat kopieren.

## Vermarktung und Testabnahme

Für Lizenzpartner eignet sich ein **Blackbox-Nachweispaket**: Produktbeschreibung, klarer Kundennutzen, Benchmarkmethodik, anonymisierte Ergebnisdaten, nachprüfbare Hashes, Testumgebung und Einschränkungen. Die Mutterbox und der Forschungs-/Geheimkern werden nicht veröffentlicht.

Angebote werden getrennt nach kontrollierter Datenverarbeitung, überprüfbaren Sicherheits-/Integritätsfunktionen, Wiederherstellung und spezialisierten Industriepiloten erstellt. Aussagen wie „unhackbar“, „Weltrekord“, „unabhängig zertifiziert“ oder „garantiert P=0 für alle Daten“ sind ohne entsprechende Nachweise nicht zulässig.

**Freigabe:** Dies ist zunächst eine fachliche **interne** Beschreibung. Vor Kundennutzung müssen die Originalmessungen, die Wirkung des Gesamtsystems, die Preis-/Leistungsparameter und die zwei unabhängigen PASS-Nachweise pro freizugebender Konfiguration bestätigt werden.
