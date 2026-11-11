# Sitzungsverlauf und HTTP-Größenlimit

Am 11. November 2026 erzeugte ein neuer Loopback-Test zwei Modellantworten mit Steuerzeichen. Der dritte Aufruf scheiterte im vorherigen Stand mit `REQUEST_TOO_LARGE`. Die Rohzeichen passten in das Sitzungsbudget, die JSON-Escapes überschritten das HTTP-Budget von 65.536 Bytes.

Der korrigierte Sitzungsadapter verwirft bei diesem lokalen Größenfehler jeweils das älteste vollständige Nachrichtenpaar und behält die aktuelle Eingabe. Der Testserver erhält pro Antwort genau einen Aufruf. Fehlgeschlagene Antworten aktualisieren den gespeicherten Sitzungsverlauf nicht.

Linux und Windows bestanden jeweils 22 Transport- und Sitzungstests. Der Windows-Test verwendete die mit SHA-256 geprüften Quellkopien in `D:\Rhodium-Tests\OWNER-DIALOG-HISTORY-BUDGET-20261111-R1`. Beim ersten Testaufruf behandelte PowerShell die unittest-Ausgabe auf stderr als Fehler. Der zweite Aufruf leitete die Testausgabe innerhalb des Python-Prozesses nach stdout und endete mit Exitcode 0.

Der HTTP-Server antwortete mit öffentlichen Testdaten. Sprachmodellqualität, Eigentümeranmeldung und Android-Laufzeit bleiben außerhalb dieser Prüfung. Die Korrektur ist auf den Sitzungsadapter begrenzt.
