# Windows-Export für den Rhodium-Nutzdatenstand

Der Export liest Chat und Wissen über das vorhandene gemeinsame Repository aus Build 17dc82f. Er verschlüsselt beide Nutzdatenbestände als RHSTATE1-Archiv. Der Helfer schreibt und vergleicht die Archivbytes zunächst im Zielordner und veröffentlicht die geprüfte Datei per Hardlink. Das Ziel muss frei sein und das Dateisystem muss Hardlinks unterstützen. Der Versuch lief auf dem vorhandenen Windows-Dateisystem.

Den Starter aus einer lokalen Windows-Konsole ausführen. Pfade zum wiederhergestellten Zustand und zur neuen Sicherung entsprechend ersetzen.

```powershell
$root = 'D:\Rhodium-Tests\ANDROID-BUILD-TOOLS-20261102'
$java = Join-Path $root 'jdk.zip.extracted\jdk-17.0.20+8\bin\java.exe'
$jar = Join-Path $root 'OWNER-WINDOWS-RESTORE-17dc82f\owner-archive-restore.jar'
$classes = Join-Path $root 'OWNER-WINDOWS-EXPORT-20261106-R1\classes'
& $java -cp "$jar;$classes" de.rhodiumgermany.mamamobile.OwnerArchiveExport 'C:\Pfad\restored' 'D:\Pfad\neue-sicherung.rhsa'
```

Die Phrase wird zweimal verdeckt in der Java-Konsole abgefragt. Die Wiederherstellung erfolgt über den vorhandenen geschützten Windows-Starter.

Am 06.11.2026 wurden zwei getrennte verschlüsselte Archive aus einem öffentlichen Testzustand erzeugt und je einmal in einen frischen Zielordner eingelesen. Beide Wiederherstellungen ergaben die ursprünglichen Chat- und Wissensbytes. Get-FileHash bestätigte denselben SHA-256 für Quelle und beide Wiederherstellungen. Die Archive hatten unterschiedliche SHA-256-Werte. Der Versuch, ein bestehendes Archiv zu überschreiben, scheiterte und dessen Bytes blieben erhalten. Kompilierung und Prüflauf dauerten zusammen 4,616 Sekunden.

Der zusätzliche Start ohne Konsole gab Exit 2 zurück und hinterließ kein Archiv. Beim ersten Aufruf dieses Tests behandelte PowerShell die erwartete stderr-Meldung als Abbruch. Der korrigierte Prüfaufruf erfasste den Java-Exitcode und prüfte den Ausgabepfad. Die interaktive Eingabe mit Eigentümerdaten und der Import eines Windows-Archivs auf einem echten Android-Gerät bleiben offen.

Ablage und Belegdatei auf Windows befinden sich im Ordner OWNER-WINDOWS-EXPORT-20261106-R1 unter ANDROID-BUILD-TOOLS-20261102. Die Werte aus der Windows-Belegdatei stehen in VERIFICATION.json.
