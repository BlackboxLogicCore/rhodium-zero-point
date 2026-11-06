# RHODIUM – eingefrorener Nachweis Coldstart 50/50

Status: **FROZEN / REFERENZ ÜBERNOMMEN** (Nachweisarchiv; keine Freigabe der Arbeiterbox)

- GitHub Repository: BlackboxLogicCore/rhodium-zero-point
- Workflow: .github/workflows/coldstart-research.yml
- Workflow-Lauf: https://github.com/BlackboxLogicCore/rhodium-zero-point/actions/runs/42299957641
- Workflow-Ergebnis: completed / success
- Protokollierte Versuche: 50
- Protokollierte PASS: 50
- Ursprungs-Commit: cc7a8b720c0eb6cd385d353e59dfd061fd798c91
- Eingefrorener Git-Tag: rhodium-frozen-coldstart-50pass-20261106
- Einfrierung: 2026-11-06

## Nachweisumfang
Der Workflow erzeugt synthetische 131072-Byte-Blöcke, komprimiert sie mit zlib, überträgt einen Trigger zusammen mit den komprimierten Blöcken innerhalb des GitHub-Runners und prüft die SHA-256-Gleichheit der rekonstruierten Daten. Die 50 Versuche waren erfolgreich.

## Grenzen
Dies ist kein Beleg für allgemeine Datenrekonstruktion ausschließlich aus 9 Bit und kein End-to-End-Test zwischen unabhängigen physischen Geräten. Der Workflow ist als belegter Forschungsnachweis eingefroren, ohne Mama- oder Arbeiterbox-Code zu verändern.

## P=0 Übernahme
Originale unverändert lassen. Referenz als FROZEN/PASS im Nachweisregister führen. Produktfreigabe und unabhängiger Gerätetest bleiben separate Entscheidungen.
