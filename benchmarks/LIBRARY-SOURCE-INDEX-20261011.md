# Rhodium – Bibliothek/Benchmark-Quellenindex (INTERN)
Stand: 2026-10-11. **Metadaten- und Fundstellenindex**, kein neuer Benchmarklauf, keine unabhängige Zertifizierung. Dieses Repository ist privat zu halten. **Keine Originalcodes, privaten Kundendaten oder geheimen Matrixdetails hochladen.**

## Neu in der ChatGPT-Bibliothek identifizierte Quellen

Die folgende Liste ist eine Bestandsaufnahme **zusätzlich** zu den bisher lokal dokumentierten neun Versuchen unter [BEST-EVIDENCE-REGISTER-20261011.md](BEST-EVIDENCE-REGISTER-20261011.md).

| Fundstelle in Bibliothek | Typ / vermuteter Zweck | Arbeitsstatus |
|---|---|---|
| `/Rhodium-germany.de/BEST-EVIDENCE-REGISTER.xlsx` | Vorhandenes Nachweisregister | Inhalt und Dubletten abgleichen |
| `/BENCHMARK-FAMILIE-32.csv` | 32 Benchmarkbereiche | Testfamilien prüfen |
| `/Rhodium_Benchmark_Teilinventur_2026-10-10.zip` | Teilinventur | Paketinhalt inventarisieren |
| `/Rhodium-Benchmark-Bestwerte.zip` | Sammlung ausgewählter Bestwerte | Originalprotokolle abgleichen |
| `/Rhodium-germany.de/Rhodium-Spickzettel-2026-10-07.md` | Prüf- und Auswertungssammlung | Methodik/Berichtsaussagen analysieren |
| `/Rhodium-germany.de/Rhodium_Germany_Systemakte_2026-10-10.md` | Systemakte | Verweise und Teststände prüfen |
| `/Rhodium-Germany_Produktakte_A-Z.md` | Produkt-/Leistungsübersicht | Nachweise Produktversprechen zuordnen |
| `/Rhodium-germany.de/blackbox_benchmark_report.html` | Blackbox-Benchmarkbericht | Messwerte aus Originalbericht prüfen |
| `/RHODIUM_BENCHMARK_INBOX.zip` | Eingangs-Nachweispaket | Prüfen und klassifizieren |
| `/Rhodium-germany.de/Blackbox-2026-10-08.zip` | Blackbox-Paket | Prüfen und klassifizieren |
| `/Rhodium-germany.de/ARC-100-Nachweise-20261007.zip` | ARC-Nachweispaket | Einreichregeln und PASS unterscheiden |
| `/Rhodium-enwik9-Forschungsversuch.zip` | enwik9-Forschungsversuch | 1-GB-Test abgrenzen |
| `/Rhodium-Cyber-Probetests-20261009.json` | Sicherheitsprobetests | Autorisierung und Teststatus prüfen |
| `/03-AUTOMOTIVE-FAST75.json` | Automotive-Prüfauftrag | Noch kein Ergebnisnachweis |
| `/04-AUTOMOTIVE-BASELINE-COMPARE.json` | Automotive-Vergleichsauftrag | Noch kein Ergebnisnachweis |
| `/05-ROBOTICS.json` | Robotik-Prüfauftrag | Noch kein Ergebnisnachweis |
| `/06-BATTERY-CONTINUOUS-STREAM.json` | Batterie-/Stream-Prüfauftrag | Noch kein Ergebnisnachweis |
| `/07-NASA-JUNO.json` | NASA-Juno-Prüfauftrag | Noch kein Ergebnisnachweis |
| `/08-P0-INTEGRITY-ADVERSARIAL.json` | Integritäts-Prüfauftrag | Noch kein Ergebnisnachweis |
| `/09-RECOVERY.json` | Wiederherstellungs-Prüfauftrag | Noch kein Ergebnisnachweis |
| `/10-PERFORMANCE-CPU-RAM.json` | CPU/RAM-Prüfauftrag | Noch kein Ergebnisnachweis |
| `/11-NETWORK-MAWI.json` | Netzwerk-Prüfauftrag | Noch kein Ergebnisnachweis |
| `/12-SEISMIC.json` | Seismik-Prüfauftrag | Noch kein Ergebnisnachweis |

Hinweis: `99-SHOPIFY-PUBLISHER.json` ist ein Publikationsauftrag, kein Benchmark.

## 558 Berichte – dokumentierte Berichtsaussagen

Die Datei `Rhodium-Spickzettel-2026-10-07.md` fasst **558 verschiedene cold/warm-Berichte** zusammen, die jeweils `PASS_REAL_ROUNDTRIP`, `bit_identical=true` und `hash_match=true` meldeten. Dies ist **eine Auswertung protokollierter Aussagen**, nicht ein hier erneut ausgeführter Test aller Rohdaten. Die einzelnen Berichte sind vor öffentlicher Freigabe zu prüfen. Aus dem Spickzettel geht außerdem hervor, dass manche Berichte negative Reduktionswerte (Datenvergrößerung) enthalten: ein gemeldetes PASS für Restore bedeutet **nicht automatisch** eine erfolgreiche Kompressionsverbesserung.

## Vorgehen / Schutz

1. Quelle identifizieren, Status `TASK / RESULT / SUMMARY / CODE / DUPLICATE` trennen.
2. Originalmessung, SHA256, Inputdaten, Baseline, bytegleiche Wiederherstellung, zwei unabhängige PASS und Manifest überprüfen.
3. Ein Bestwert pro **vergleichbarer** Datenquelle und Benchmarkprofil; negative Resultate nicht als Rekord ausweisen.
4. Kern und Kundendaten strikt privat; keine automatische Veröffentlichung.
5. Kein Löschen oder Überschreiben; bitidentische Dubletten nur nach Hash und Backups festlegen.

**Nächster Schritt:** Originale aus der Bibliothek lesen und belegte Einzeltests schrittweise zum Nachweisregister übertragen. GitHub führt zunächst nur diesen Quellenindex.