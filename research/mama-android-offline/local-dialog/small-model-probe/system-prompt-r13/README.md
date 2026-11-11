# Systemanweisung des Rhodium-Adapters im Modellvergleich

Am 11. November 2026 wurden drei öffentliche R12-Eingaben auf Windows erneut mit demselben gepinnten R8-Modell getestet. Die Variante mit Systemanweisung verwendete den exakten Text aus dem hashgeprüften Dialogadapter. Modell, Tokenizer, Cache-Verwendung und Budget von sechs neuen Tokens waren gleich. Die drei Kontrollausgaben ohne Systemanweisung reproduzierten R12 einschließlich Tokenfolgen und Stoppzuständen.

Mit Systemanweisung änderten sich alle drei Ausgaben. In beiden Varianten erfüllte nur die vorbereitete Dialoghistorie mit WOLKE das Kriterium. Die deutsche Kennwortaufgabe blieb innerhalb des Budgets unerfüllt. Bei der Addition kam mit Systemanweisung 3, in der Kontrolle 4. Die beiden Antworten erreichten das Tokenlimit. Eine allgemeine Qualitätsaussage folgt aus diesen drei Fällen nicht.

Der erste Versuch erreichte die bestehende Mindestreserve vor dem Start nicht. Beim nächsten Versuch überschritt die 135-Token-Eingabe den Testdeckel von 128 Tokens. Der abgeschlossene Versuch verwendete deshalb einen Testdeckel von 192 Tokens. RAM-Untergrenze, Prozesswächter und Tokenbudget für die Ausgabe blieben gleich. Der Watchdog meldete Exit 0, 8,58 Sekunden und 890.191.872 Bytes minimale freie physische Speicherkapazität. Die erfolgreichen Quelldateien wurden separat erzeugt.

Der Versuch lief isoliert auf Windows. Die Systemanweisung wurde am Modell geprüft. Die Tests verwendeten keine Eigentümerdaten und führten keine Anmeldung oder Android-Abnahme durch.
