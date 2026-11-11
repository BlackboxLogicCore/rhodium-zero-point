# HTTP-Regressionstest für den Sitzungsverlauf

Windows führte mit identischer gepinnter Handler-Fassung und getrennten Testprozessen den alten und korrigierten Sitzungsadapter aus. Beide HTTP-Strecken blieben auf Loopback. Simulierte Identität und Modellantworten dienten als Testdaten.

Im alten Stand beantwortete der Owner-Handler die dritte Nachricht mit HTTP 502, und der Modellserver erhielt nur zwei Anfragen. Im korrigierten Stand kam HTTP 200 mit der dritten Antwort und der Kennzeichnung `history_trimmed` zurück. Der Modellserver erhielt drei Anfragen und bei der dritten das jüngste vollständige Nachrichtenpaar plus die aktuelle Eingabe. Der Regelrouter blieb in beiden Fällen unbenutzt. Mit der Korrektur bestanden insgesamt 12 Handler-Tests.

Die Quellen wurden vor der Ausführung gehasht. Die Hashes beider Testlogs und des Reports wurden danach aus den geschriebenen Dateien neu berechnet. Report-SHA-256 `18a8edb703cb9150b4ddaa82283076a1e08a131d71764afe56a1749804ec42d8`.

Aufruf und Eingaben sind in `verify.py` festgehalten. Laufzeit, echter Eigentümerzugang, Sprachmodellqualität und Android-Abnahme sind durch diesen Test nicht geprüft. Der geplante separate Modellversuch R13 startete wegen der bestehenden RAM-Untergrenze keinen Modellprozess.
