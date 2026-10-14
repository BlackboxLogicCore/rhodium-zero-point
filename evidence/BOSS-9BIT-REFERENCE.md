# Rhodium BOSS 9-Bit Reference

Status: VERIFIED_ON_GITHUB_ACTIONS
Reference run: 38512146156
Reference commit: 83946dfbbd5a1116629310d7357da1242f2a3742
Date: 2026-10-14

## Verified scope

- Deterministic BOSS 9-bit reproduction harness
- Two distinct 1-byte input cases
- Defined wire representation: 9 bits (1.125 byte equivalent)
- Recognition key creation: PASS
- Temporary work-agent creation: PASS
- SHA-256 original equals restored: PASS
- Bit-identical restore: PASS
- P=0: PASS
- GitHub Actions overall result: SUCCESS

## Claim boundary

This reference verifies the defined deterministic 1-byte/9-bit harness. It does not claim that arbitrary-size unknown data can be losslessly transmitted over a real network using only 9 bits. No independent laboratory certification is claimed.

## Disclosure boundary

No private Rhodium core logic, private keys, credentials, matrix secrets, weights, or reconstruction-critical implementation details are part of this reference.
