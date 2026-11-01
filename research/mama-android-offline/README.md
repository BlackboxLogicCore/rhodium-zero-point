# Rhodium Mama Owner – eigener, offlinefähiger Android-Forschungsagent

Privater, vollständig eigenständig geschriebener **Android-Anwendungskern** ohne
fremde KI-Modelle, externe Sprachdienst-API, versteckte Cloud-Calls,
Python-Runtime, serverseitigen Mini-Chat-Proxy oder Drittanbieter-Bibliotheken.
Er nutzt ausschließlich Android-Java-/Systemfunktionen. Die Build-Infrastruktur
(GitHub Actions/Android SDK) ist **nicht** Bestandteil der App-Laufzeit.

## Was im Quellcode implementiert ist

- Chat statt sechs Testschaltflächen: Nachrichten, Verlauf und Aufträge.
- AES-256-GCM-verschlüsselter lokaler Verlauf mit Android Keystore; keine Uploads.
- Eigene deterministische Auftragsklassifizierung mit fail-closed Policy.
- Eigentümernotizen im verschlüsselten lokalen Speicher.
- Originalquellen-Integrität: 9 Quellen bytegenau und SHA-256-geprüft.
- Native, getrennte Android-Matrix mit 40 Testfällen, nicht identisch
  zum ursprünglichen Windows-Algorithmus.
- Forschungsvorlagen, etwa Hutter/enwik, ohne erfundene Recherchen.
- Benutzerautorisierte, ausschließlich lesende Android-Ordnerinventur.
- Original SafeFlow als byteexaktes HTML in der APK, SHA-256
  E401905BA622791E0F4E3A5A84BFBE84608DEA41D81F8E220D3023DE66EE4825,
  geladen ausschließlich über ein lokales Android-WebView-Interface.
  Ver- und Entpacken mit WebCrypto (AES-GCM/PBKDF2), Ein-/Ausgabe nur über
  Androids vom Eigentümer gewählte Dateiauswahl.

## Was noch NICHT nachgewiesen oder vorhanden ist

- **Keine selbsttrainierte allgemeine Sprachintelligenz / kein LLM**.
  Die aktuelle Dialoglogik ist regelbasiert und begrenzt. Sie simuliert
  weder autonome Intelligenz noch aktuelle Internetkenntnisse.
- **Keine eigene universelle Spracherkennung und Sprachausgabe**.
  Es wird bewusst kein Fremdanbieter-Spracherkenner als eigene KI etikettiert.
- **Keine Android-Umsetzung aller Windows-Binaries und Mama-Funktionen**.
- **Keine direkte Android-Mama-Fernsteuerung**, kein WLAN/Tailscale-/Internet-
  Permission in dieser APK. Für einen sicheren Direktkanal ist ein
  gesondertes eigenes authentifiziertes Netzwerkprotokoll zu entwickeln;
  der vorhandene Tailscale-Statuskanal ist ein separater Alt-Prototyp
  mit Drittherstellertransport.
- Offline-WebView + Dateiauswahl/Export im neuen gemeinsamen Chat-Modul
  sind **bis zum echten Android-Live-Test nicht abgenommen**.
- Keine automatische Deinstallation alter Rhodium-Apps und keine Datenmigration:
  Die vorhandenen V1/V2-Nachweise dürfen nicht verloren gehen.

## Governance und Sicherheit

Die App hat **keine INTERNET-Berechtigung**, verändert keine Mama-/Arbeiterbox
unter Windows und enthält keine Fähigkeit zum Ausführen fremder Shell-Befehle.
Unbekannte, irreversible und externe Aufträge werden nicht ausgeführt;
bestehende Daten werden nur mit expliziter Android-Auswahl gelesen.

Für P=0 gilt: keine Übernahme ohne Vergleich, Prüfungen und Eigentümerfreigabe.
Ein lokaler **PASS** beweist nur das tatsächlich geprüfte Merkmal.

## Abnahmekriterien

1. Android CI Build + überprüfbar offline APK, keine Fremd-Laufzeit.
2. Exact SHA für alle 9 ursprünglichen Quellen und SafeFlow-Asset.
3. Android-Live-Gerät: chatten, Verläufe nach Neustart entschlüsseln,
   blockierte Aktionen testen, Matrix- und Integritätsnachweise kontrollieren.
4. SafeFlow im eingebetteten WebView: Datei → verschlüsseltes Paket →
   originale Datei; manipulierte Daten müssen abgewiesen werden.
5. Erhaltene Altnachweise prüfen, bevor ältere App-Versionen entfernt werden.
6. Erst danach separat eigene Sprach-/Internet-/Mama-Protokollfähigkeiten
   nachweisen; niemals voreilig als fertige autonome Mama deklarieren.

Build: JDK 17, Android SDK 35, Gradle 8.10.2:
`gradle --no-daemon :app:assembleDebug`
