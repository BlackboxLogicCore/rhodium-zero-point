# Android: Dateiprüfung des vorhandenen Owner-Updates

Am 05.11.2026 auf Rhodium-Germany-Tresor ausgeführt. **PASS_FILE_RELEASE_GATE_NOT_DEVICE_ACCEPTANCE.** Das bestehende signierte Paket wurde gefunden und unabhängig geprüft; kein erneuter Build und keine erneute Signierung.

| Prüfung | Beobachtung |
| --- | --- |
| Paket und Versionscode | de.rhodiumgermany.mama.ownerchat, V3-Referenz → V5-Kandidat |
| V5-Build | 17dc82f839dad580327cb69c84608942e322a8e1; 0.5-private-knowledge-p0-intake |
| Manifestdaten | minSdk 26, targetSdk 35, MainActivity als Launcher |
| Signatur | V3 und V5 jeweils genau ein Signierer, identischer Zertifikat-SHA-256, v2 und v3 verifiziert |
| Paketinhalt | 23/23 ZIP-Einträge direkt bytegleich zum unsignierten Build; keine zusätzlichen ZIP-Einträge |
| Ausrichtung | 4-Byte-Prüfung erfolgreich |
| Negativkontrollen | Unsignierte Datei abgewiesen; genau ein Bit in den komprimierten classes.dex-Daten einer temporären Kopie geändert und mit Signaturfehler abgewiesen (Exit 1) |
| Ausführung | Prüfprozess Exit 0, 4,764 s im Prüftreiber einschließlich Toolarchiv-/Datei-Hashprüfung |

V5: 92.041 Byte; SHA-256 c5c3befda84383e5328136bbfdc76532e8845176de77a20bf731b0ce4bf68dd5.
Öffentlicher Zertifikatfingerabdruck: 077a1c0f2b5aaba0a58e84e134945e5d6f77027ed7fec888bd0e284dfbb30e2f. SHA-Prüfwerte sind keine Zugangsschlüssel.

[Originaler Prüfbeleg](RELEASE-GATE-VERIFICATION.json), SHA-256 7500c5691efa4a17c53ba1e67c147cd6ac0778ff5a93f0d41b7d919e62bc0d01. Prüftreiber SHA-256 d253fef04210283d39e197efc156f7176043d83666b6c1ce532c7517d75e8157. Vorgefundene SDK-/JDK-Archive gegen vorhandene Herkunftspins und sechs ausgepackte Tooldateien gegen ihre Archivobjekte geprüft. Signaturprüfung mit [Android SDK apksigner](https://developer.android.com/tools/apksigner). Keine APK und kein Schlüsselmaterial ins Repository übertragen.

Erster Lauf: Parser erwartete sdkVersion; das vorhandene aapt2 gibt minSdkVersion aus. Tatsächliche Ausgabe für beide APKs gelesen und den Parser korrigiert. R1 bleibt erhalten, R2 mit frischem Ausgabeverzeichnis abgeschlossen. Der vorherige Übertragungsversuch des Helfers lief ohne Datei aus; vor erneutem Schreiben wurde die Abwesenheit geprüft.

Originale und Signiermaterial wurden nicht geändert; Schlüsselmaterial wurde nicht gelesen. Der Test vergleicht die V3-Referenzdatei, nicht den tatsächlich installierten Stand. ADB zeigte kein autorisiertes Gerät; A14 und Tablet wurden weder installiert noch abgenommen. Der bereits vorhandene Windows-Wiederherstellungsbeleg dokumentiert zwei getrennte JVM-Restores eines öffentlichen Fixtures, keine neue Geräte- oder Eigentümerdatenabnahme.

Nächster Schritt bei autorisiert sichtbarem Android-Gerät: Hersteller, Modell und API sowie installierten Paketstand und Signatur lesend feststellen. Erst danach die Sicherung des bestehenden Zustands und die zielbezogenen Tests für ein Update durchführen. Laptop-aus-, Ausfall-, Dialog- und Restore-Abnahmen mit echten Zielgeräten bleiben offen.
