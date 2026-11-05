# Geschützter Wiederherstellungsordner auf Windows

Der Starter verwendet das vorhandene Wiederherstellungs-JAR für Build 17dc82f. Er erstellt unter dem lokalen Anwendungsdatenordner des aktuellen Windows-Kontos einen neuen Ordner. Bei der Erstellung setzt er eine geschützte Zugriffsliste mit vererbbaren Vollzugriffsregeln für dieses Konto und SYSTEM. Er liest die Berechtigungen zurück, bevor er den Java-Helfer startet.

In einer lokalen Windows-Konsole ausführen. Den Pfad zur Sicherungsdatei anpassen.

```powershell
& 'C:\Python314\python.exe' -I -B 'D:\Rhodium-Tests\ANDROID-BUILD-TOOLS-20261102\OWNER-PRIVATE-RESTORE-20261105-R1\owner_private_restore.py' 'C:\Pfad\sicherung.rhsa'
```

Die Phrase gehört an den verdeckten Prompt des vorhandenen Java-Helfers. Der Starter zeigt den neuen Zielpfad an. Die Wiederherstellungsdateien enthalten entschlüsselte Nutzdaten und liegen im Unterordner restored. Der Schutz beruht auf den Windows-Dateiberechtigungen und dem Speicherschutz des Geräts.

## Prüfung vom 05.11.2026

Zwei getrennte JVM-Aufrufe stellten das vorhandene öffentliche RHSTATE1-Testarchiv in zwei frisch angelegten Ordnern wieder her. Der Python-Prüfer baute aus den ursprünglichen Chat- und Wissensbytes den erwarteten Paarzustand und verglich ihn direkt mit vier Ergebnisdateien. Der erwartete und bytegleiche Zustand hat den SHA-256 9de84ecb62ec265629dc029e7ea202598ae57c06e0c80548b56cc31c8fb38919.

Der erste Prüflauf scheiterte beim ACL-Readback. Das Prüfskript hatte das aktuelle Konto als Dateieigentümer vorausgesetzt. Die Dateien und der Unterordner waren im ausgeführten Kontext Eigentum der eingebauten Administratorengruppe. Die Zugriffsregeln waren korrekt vererbt. Der korrigierte Prüfer kontrollierte beide Ordnerbäume auf exakt zwei Zugriffsregeln und berücksichtigte die beobachtete Eigentümerschaft. Der zweite Prüflauf endete mit Exit 0 in 2,586 Sekunden im Treiber. Administratoren und SYSTEM bleiben Teil des Windows-Vertrauensmodells.

Die Prüfung verwendete die vorhandene Java-Fixture-Schnittstelle. Der interaktive Prompt und echte Eigentümerdaten bleiben zu prüfen. Android- und Geräteausfalltests sind offen.

Starter-SHA-256 c6d94b3c003c8982813055e05270c66c54842b86077eeda84ecaf49907ab65e1.
Prüfer-SHA-256 935444e51c1b070af48a45d92021f51d29b500fe6eb86c0a24bacbfe0f2f5bdb.
