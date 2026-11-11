# Größere historische Wiederherstellungsdateien

Am 11. November 2026 wurden die 90 bisher am 16-MiB-Limit ausgesparten Referenzen mit 1-MiB-Blöcken geprüft. 88 Dateien waren bytegleich mit der jeweiligen Quelle aus demselben Lauf. Alle 90 Restore-Dateien entsprachen dem historischen SHA-256. Für zwei 128-MiB-Dateien fehlten die jeweiligen Quellen. Die beiden Restore-Dateien waren im zusätzlichen Direktvergleich bytegleich. Diese beiden Fälle belegen die Übereinstimmung der erhaltenen Restore-Dateien untereinander und mit dem historisch dokumentierten Digest.

Damit sind im geprüften Bestand 1.006 Restore-Referenzen gegen erhaltene Originale bytegenau und per SHA-256 bestätigt. Zwei weitere haben den Hash- und Restore-zu-Restore-Beleg. 148 Restore-Dateien fehlen weiterhin, sechs Phasen haben keinen Restore-Pfad.

Der Hauptlauf las 13.512.110.128 Bytes in 36.773 ms. SHA-256 des privaten Hauptberichts `6a420843403071955210338ee559a0cc06ff20d49bb618edfd65014618b213f9`. SHA-256 des Zusatzberichts `6f1e8973ac24136bd1bddd08cbf721ad96f9be220de1ef6b9f664a1b5e57e53c`. Die Berichte liegen unter `D:\Rhodium-Tests\MASTER-MANIFEST-20261102\PAYLOAD-STREAM-EVIDENCE-20261111-RUN1`. Die Prüfer lasen vorhandene Dateien. Kein neuer Restore und kein Wire-Nachweis.
