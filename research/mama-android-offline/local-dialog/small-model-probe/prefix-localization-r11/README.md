# R11 Eingrenzung der Cache-Abweichung

Windows-CPU, R8-Kontrollgraph, öffentlicher Rechenprompt aus R9/R10. Für 22 Präfixlängen verglichen wir Vollberechnung, fortlaufenden Einzel-Token-Cache und jeweils frisch berechneten Blockcache plus letztem Einzel-Token. Die Graphoptimierung blieb abgeschaltet. Der Watchdog bestätigte Exit 0.

Erster numerischer Logit-Unterschied bei Länge 2 (0,00002623), mit bytegleichen Cache-Tensoren. Der erste Cache-Unterschied und die erste Überschreitung von 0,0001 liegen bei Länge 18. Die maximale Logit-Differenz ist dort in beiden Einzel-Token-Pfaden 5,452993. Der zuerst aufgelistete abweichende Cache-Tensor ist past_key_values.17.key. Diese Reihenfolge bezeichnet keinen bewiesenen verursachenden Operator. Bei Länge 22 wechselt Top-1 im fortlaufenden Pfad, während der neu berechnete Blockcache mit letztem Einzel-Token Top-1 erhält. Die große Abweichung bei Länge 18 setzt keine Kette früherer Einzel-Token-Aufrufe voraus.

Der vollständige Bericht liegt auf Windows in probe-r11/HELD-OUT-VALIDATION.json. PREFIX-SUMMARY.json enthält dessen SHA-256, Laufdaten und die je Präfix gemessenen Vergleichswerte. Der nächste gezielte Vergleich betrifft die Eingänge und Ausgänge der Operatoren vor der Cache-Abweichung bei Länge 18. Der Lauf prüft einen öffentlichen Prompt und keine Antwortqualität oder Android-Funktion.
