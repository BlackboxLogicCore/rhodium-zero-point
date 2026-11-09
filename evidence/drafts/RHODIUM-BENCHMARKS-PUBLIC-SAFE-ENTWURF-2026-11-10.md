# RHODIUM GERMANY – ÖFFENTLICHER BENCHMARK-AUSZUG (ENTWURF)
**Version 10.11.2026 · Noch NICHT veröffentlicht / nicht vom Eigentümer extern freigegeben**

Die folgenden Angaben beruhen auf historisch dokumentierten Rhodium-Prüfberichten. Sie beschreiben **einzelne Testumgebungen**, keine allgemeine Leistungs- oder Fehlerfreiheitsgarantie. Die technischen Originalprotokolle und Empfängerbedingungen sind intern archiviert; vor öffentlicher Verwendung sind die betreffenden Originalbelege nochmals zu prüfen.

| Prüffamilie | Historisch protokollierter Testumfang | Dokumentierter Befund | Reichweite |
|---|---|---|---|
| 4-GiB-Rekonstruktion (08.11.) | 4.294.967.296 Byte, deterministischer Testdatensatz, zwei Läufe | 2/2 PASS berichtet, 31,76 und 33,39 s, keine abweichenden Blöcke | Vorgegebener Generator/Empfängerzustand, kein allgemeiner WAN-Restore |
| Failover/Recovery (08.11.) | 10.000 Aufträge, 100 virtuelle Kontexte, Prozessabbruch | Doppel-PASS und ca. 140 ms Wiederanlauf berichtet | Konkreter Testaufbau |
| Agentenaktivierung (08.11.) | 10.000 lokale Aktivierungen, 1 signifikantes Trigger-Bit | PASS in 0,656 s berichtet | Lokaler Prozesskanal, kein 1-Bit-Gesamttransport |
| Kaltstart-Restore (08.11.) | 130.459 Originalbyte; 13.430 komprimierte Byte | Bitidentischer PASS berichtet | Konkreter Datensatz |
| Doppel-Recovery (07.11.) | Zwei Recovery-Läufe mit je vier Prüfpunkten | 2× 4/4 PASS berichtet | Definierter Recovery-Test |
| Externe Relay-Prüfung (06.11.) | Drei Übertragungen | 3/3 PASS berichtet | Protokoll- und Runner-Zuordnung vor externer Bewerbung prüfen |

Die **größere technische Belegsammlung** umfasst weitere historische 1-/10-/100-MB-Integritätsprüfungen, externe Roundtrips und 9-Bit-/Agentenversuche. Diese Tabelle beansprucht ausdrücklich nicht, alle unabhängigen Benchmarks abzuzählen. Die Eigentümerangabe von über 80 Benchmarks ist derzeit kein deduplizierter Registerwert.

**Freigabestatus:** Redaktionell vorbereitet, keine externe Publikation, kein Upload zu GitHub, Kaggle oder Shopify und keine Kundenfreigabe. Interne Pfade, private Schlüssel, Signaturdetails und Kernarchitektur sind bewusst nicht enthalten.