# RHODIUM GERMANY – INTERNAL REFERENCE AND CUSTOMER IDENTIFIERS V1
Status: **PRIVATE SPECIFICATION; NOT DEPLOYED TO CUSTOMER BOXES OR MOTHER BOX**.
Date: 2026-10-10. Owner approval required before release.

## Frozen benchmark baseline – keep identical
- Private baseline: `tests/boss_9bit_preknowledge_prototype.py`
- Git blob SHA-1: `168512a6a16d10dfa66b8af56271d64ebd0f2c35` (repository content identity; verify before every run).
- Passed prototype benchmark: https://github.com/BlackboxLogicCore/rhodium-zero-point/actions/runs/38023233531/attempts/2
- Exactly one trigger byte `0xA7` plus one ignition bit `1`, or **9 logical protocol bits**, padded to **2 bytes** in the local test packet.
- Original and reconstructed test file: 1,048,576 bytes; SHA-256 and byte identity PASS; temporary reconstruction processes cleaned up.
- The prototype used **receiver-side preinstalled generative knowledge and executable program**; the original BOSS core, remote A-to-B network transmission, transfer of the guardian itself, and a prize submission were **NOT** verified.
- Immutable baseline does not certify arbitrary data compression or Hutter-Prize eligibility.
- Do not alter the frozen path, algorithm, input/output contracts, baseline SHA, or PASS criteria to obtain a green result.

## Customer-specific identification (design, not an accomplished release)
- Each customer gets an **independent, customer-scoped secret** (stored securely inside its isolated customer environment; never in source control).
- Define the **cryptographic fingerprint** as a full-length 256-bit (32-byte) authenticated HMAC-SHA-256 tag of the data or canonical statement under the scoped key. Its bytes cannot be represented losslessly in one byte.
- A **one-byte recognition marker** (0..255) may be used as a short *index/visual token* assigned within an isolated customer context; it is **NOT** a cryptographic fingerprint, secret, proof of identity, or globally unique identifier (only 256 distinct byte values). It can repeat across customers.
- Provide **one or two independent recognition indicators** in the customer's private lookup record (e.g. key-version and domain-scoped reference), together with the full HMAC for definitive verification. Additional values or context must not be quietly excluded from wire size.
- Never conflate the `0xA7` ignition byte with a unique per-customer marker; adding customer identity to a nine-bit protocol requires a previously agreed mapping or more transmitted bits. Account for all receiver-side knowledge and code in outside-party benchmarking.
- Comparison must be constant-time for full authentication tags. Rotate/revoke keys with versioned records; do not replace SHA-256 with an 8-bit alias.
- Never publish raw biometric data, customer secrets, proprietary reconstruction logic, or internal matrix weights.

## Installation plan for separate isolated boxes
1. EXPERIMENT: independently implement and test a **new isolated fingerprint module**; freeze existing baselines and record complete measured overhead.
2. RESEARCH: test each change with two independent positive PASS results and negative/collision checks, then sign the full manifest.
3. MOTHER: review and approve only the hash-pinned and separately verified module. Mother does NOT run experimental self-modification.
4. WORKER/CUSTOMER: deploy only the approved module per tenant; distinct keys, separate storage, no master/core access. Roll back if performance, correctness, isolation or authentication regression occurs.
5. Do not assume GitHub files automatically execute on offline machines.

## P=0 autonomous self-densification request – safeguards
- Inventory modules, runtime paths, manifests, tests, and evidence by SHA-256, without deletions.
- Split into independent review agents/steps: correctness, performance, duplication, secret boundaries, recovery/rollback, and security.
- Rank possible improvements; prototype changes **only in isolated experimental copies**. No rebuild of live core, no deleting files, no pushing secret material to GitHub.
- Benchmark baseline vs candidate on identical datasets, record bit-identical SHA-256 restore, timings, peak memory, retained vs wire bytes, and regression. Include overhead.
- If an improvement is not proven, **BLOCKED/NO_CHANGE**, never a fabricated PASS. Require **two independent PASS plus manifest** before any release.
- P=0 is a gate against known regressions, not a mathematical guarantee that no future improvement or undiscovered defect exists.
- Report progress and final measured outcome. The request terminates after bounded coverage, not endless optimization.

Deployment status: **SPEC_ONLY**. A live multi-box execution requires authenticated access to the actual Rhodium boxes.