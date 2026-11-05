# Rhodium Germany – USGS original live data controls, 2026-11-05

## Scope and evidence classification
Three real USGS earthquake GeoJSON feeds were fetched over HTTPS by the authorized Rhodium Windows environment. Each received response was streamed in-memory in 64 KiB chunks into a separate buffer twice and SHA-256 was compared to the source response. This is **external live data acquisition + identity-stream integrity control**, **not** Rhodium proprietary engine recognition, customer-container restoration, independent third-party verification, or a performance benchmark. No synthetic input. No persistent full-payload storage. Feeds are mutable; byte counts and hashes describe the captured responses only.

| Source | Events | Bytes | SHA-256 of response UTF-8 | Run 1 | Run 2 |
|---|---:|---:|---|---|---|
| https://earthquake.usgs.gov/earthquakes/feed/v1.0/summary/all_day.geojson | 186 | 133153 | E2948208DD1307C6D4191EF8BE59C8C933A7CAC4B4CFE5F73F096DED2A3F95E9 | PASS | PASS |
| https://earthquake.usgs.gov/earthquakes/feed/v1.0/summary/2.5_day.geojson | 27 | 19622 | E22C46DCCB2881A5E47617230824E951B5951973DDD08D984FC2C14F52A2757E | PASS | PASS |
| https://earthquake.usgs.gov/earthquakes/feed/v1.0/summary/4.5_week.geojson | 90 | 63225 | D9C06AEBFB71FE13CD7487EDDFEFCD4B975D7D88147957CADA6CE2E55E8CA6D5 | PASS | PASS |

## Historical test segregation
The legacy 9-bit experiment is historical test material only, not the current engine or an integration requirement. Do not infer arbitrary payload reconstruction from a short recognition value.

## P=0 gate and next work
Preserve the previous verified best-of reference. Never promote an identity-stream control to an engine recovery PASS. For each actual Rhodium engine test, record engine version and code hash, source authorization, customer-side/preprovisioned catalog state, input and output SHA-256, byte equality, latency and throughput, two independent attempts, failure handling, and written owner approval. The customer controls the data and destination container; the private core stays separate. A missing engine adapter or authorized target means BLOCKED, not PASS.

## Operational note
The initial attempt used a SHA256.HashData method unavailable in the connected Windows PowerShell/.NET runtime; the subsequent successful tests used SHA256.Create().ComputeHash().
