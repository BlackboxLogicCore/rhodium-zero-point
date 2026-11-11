# Greedy-Generierung mit und ohne Cache-Wiederverwendung

Der isolierte Versuch vom 11. November 2026 verwendete die gepinnte feste R8-Modellfassung unter ONNX Runtime 1.31.1 auf Windows-CPU mit ausgeschalteter Graphoptimierung. Der neue Worker wurde aus dem per SHA-256 geprüften R11-Worker erzeugt. Beide Varianten verwendeten dasselbe Modell, dieselbe Tokenisierung und jeweils höchstens sechs neue Tokens.

Bei allen drei öffentlichen Eingaben waren Tokenfolge und Stoppzustand gleich. Die Wiederholung des vollständigen Präfixes brachte in diesem Test keinen Qualitätsgewinn. Die vorbereitete Dialoghistorie mit WOLKE wurde korrekt beantwortet und endete mit einem Stopp-Token. Bei der englischen Addition kam 4 statt 5. Beim deutschen Kennwort begann die Antwort auf Englisch und enthielt innerhalb des Budgets kein BIRKE. Beide letzten Antworten erreichten das Tokenlimit.

Der reine Versuch dauerte 14,350 s. Der Watchdog endete nach 14,673 s mit Exit 0 und beendete nur seinen eigenen Prozess. Die übrigen Laufzeitwerte sind im Prüfbeleg je Modellschritt aufgeführt.

Modellreport SHA-256 `132948226664338abbd593d433128cc37abef6762c86a75c0563741be97bc59d`. Watchdogreport SHA-256 `920ac96d7c447b12e499ca9273e540f7da225fa75256e6af03cb9b9bcea0ca06`. Beide Reports wurden von Windows zurückgelesen, in einer zweiten Umgebung gehasht und die Tokenvergleiche aus den Ergebnislisten neu berechnet. Der Versuch verwendete weder den HTTP-Dialoghandler noch eine echte Eigentümersitzung. Er belegt keine Geräteabnahme.
