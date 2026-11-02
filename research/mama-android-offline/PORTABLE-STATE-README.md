# Portable Nutzdatensicherung — Forschungsbaustein V1

`PortableStateArchive` ist ein neu implementierter reiner Java-Baustein fuer
die vorhandenen `ChatMemoryIndex`- und `LocalKnowledgeIndex`-Formate. Er nimmt
einen vom Aufrufer konsistent erfassten Byte-Snapshot beider Bestaende entgegen,
validiert beide Serialisierungen und verschluesselt sie gemeinsam. Beim Oeffnen
werden beide Bestaende authentifiziert und vollstaendig validiert, bevor ein
Ergebnisobjekt zurueckkommt. Die Aufruferdaten werden nicht veraendert.

## Format und Grenzen

- Format `RHSTATE1`: 44 Byte Header, anschliessend AES-256-GCM-Chiffretext mit
  128-Bit-Tag. Der Header ist als AAD authentifiziert.
- Frisches 16-Byte-Salt und 12-Byte-IV je Verschluesselung aus `SecureRandom`.
- PBKDF2-HMAC-SHA256 mit fest 600000 Iterationen; keine vom Archiv waehlbare
  beliebige KDF-Arbeit. Die Wiederherstellungsphrase bleibt ausserhalb des Archivs.
- Der Baustein akzeptiert 12 bis 1024 Zeichen fuer die Wiederherstellungsphrase.
  Das ist eine Eingabegrenze, keine Garantie fuer die Staerke beliebiger Phrasen.
- Chat maximal 10 MiB, Wissen maximal 9 MiB, plus Laengen-/Formatdaten. Keine
  App-Binaerdateien, Windows-Programme, Keystore-Schluessel oder Owner-Tokens.
- Rueckgaben liefern defensive Bytekopien. Fehlerhafte Tags, falsche Phrase,
  abgeschnittene/angehaengte Daten und ungueltige Bestandsformate werden abgewiesen.
- Keine Dateischreibvorgaenge, Netzzugriffe oder Aktivierung des App-Bestands.
  JVM-/Provider-internen Kopien wird keine vollstaendige Speicherloeschgarantie gegeben.

Die vorhandenen Android-`PrivateChatStore`/`PrivateKnowledgeStore`-Klassen
verwenden app-private AtomicFile-Dateien und beschreiben Android-FBE als
Speicherschutz. Ihnen wird keine bisher nicht vorhandene eigene Dateiverschluesselung
oder exportierbare Keystore-Recovery zugesprochen.

## Tatsaechliche Pruefungen

Die bestehende reine Java-Baseline bestand unveraendert 33/33, 42/42, 37/37 und
138/138 Checks. Der neue Baustein bestand 17/17 Verhaltenstests lokal und auf
Windows Java 17. Auf beiden Hosts wurden ausserdem zwei jeweils frische Java-
Prozesse gestartet, die dasselbe verschluesselte kontrollierte Archiv oeffneten.
Chat- und Wissensbytes stimmen mit den kontrollierten Originalbytes jeweils
direkt und per SHA-256 ueberein. Ein unabhaengiges Node-`crypto`-Programm
entschluesselte und verifizierte dieses Archiv auf beiden Hosts ebenfalls.

Die Fixture-Phrase im **Testcode** ist oeffentlich und ausdruecklich kein
Eigentuemerschluessel. Es wurden keine echten Owner-Nutzdaten oder Credentials
verarbeitet. `verify-portable-state-fixture.js` und `run-portable-state-fixture.py`
sind ausschliesslich auf dieses kontrollierte Testpaket ausgerichtet.

Windows-Ergebnisse: `PORTABLE-STATE-WINDOWS-VALIDATION.json`; lokale Logs und
Laufzeiten: `PORTABLE-STATE-LOCAL-VALIDATION.log`, `PORTABLE-STATE-TIMINGS.json`.
Die gemessenen Windows-480/328 ms fuer zwei Restore-Prozesse umfassen JVM-Start,
KDF, Entschluesselung und Fixture-Dateischreibung. Es sind keine Handy-, Box-,
Ausfall- oder Vollbackup-Laufzeiten.

## Noch noetige App-Integration

Die UI ist in diesem Stand noch nicht angebunden; es wurde kein neuer APK-Build
gestartet und keine App installiert. Vor einer Datenaktivierung braucht die App
eine atomare gemeinsame Zustandsablage, Sicherung des bisherigen Bestands und
einen ausdruecklichen Import-/Exportablauf ueber Androids Dateiauswahl. Die
beiden bestehenden getrennten Stores duerfen nicht durch zwei unabhaengige
Schreibvorgaenge scheinbar atomar ersetzt werden. Die echte Android-Provider-,
Offline-, Laptop-aus-, Geraetewechsel- und Recovery-Abnahme bleibt auszufuehren.
Die bestehenden Pakete/Signierschluessel bleiben erhalten.

Dieser Baustein ist keine dialogfaehige KI und keine neue Sprachmodell-Anbindung.
Der gelesene Owner-Dialog meldet `language_model=NOT_INSTALLED`; seine Regeln
und Auftragsablage werden nicht als allgemeines Sprachmodell ausgegeben.

Grundlagen: [Android Kryptografie](https://developer.android.com/privacy-and-security/cryptography),
[Android SecretKeyFactory](https://developer.android.com/reference/javax/crypto/SecretKeyFactory).
Verwendet werden ausschliesslich vorhandene JCA-/Java-/Node-Standardbibliotheken;
kein zusaetzliches Runtime-Paket und keine neue externe KI im Box-Kern.
