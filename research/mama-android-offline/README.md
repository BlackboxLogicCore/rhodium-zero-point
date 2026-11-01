# Rhodium Germany — Mama Mobile V2 (private research)

**Scope:** This Android-native, user-initiated local research program is independent of an active Windows laptop. It is **not** a complete executable replica of the Windows Mama-Box. The original Mama and Worker remain untouched.

## Verified-in-source functions (mobile device runtime acceptance required)

1. SHA-256 byte-exact audit of the nine originally snapshotted Mama policy/source/descriptor files.
2. Deterministic native Android roundtrip matrix on 40 defined sample cases, with original/restored SHA-256 equality. **This matrix is a new research bijection, not proven equivalent to the Windows matrix**.
3. Policy routing recognizing LOCAL_SELF_INSPECT and blocking empty/unrecognized/external owner-approval actions. Routing never invokes the Windows executable or executes a task.
4. User-authorized, read-only Android folder inventory (limited to 512 files, 256 MiB total hashing; no deletion).
5. **New:** Native local AES-256-GCM encrypt/decrypt using Android/Java crypto, PBKDF2-HMAC-SHA256 (260,000 iterations), 96-bit random nonce and random 128-bit salt, authenticated header, embedded source SHA-256 and exact-length validation. Max 24 MiB plaintext. Owner must manually enter a password, choose input and save output using Android document chooser.
6. **New:** Automatic first-launch local acceptance: nine source hash checks, 40 matrix roundtrips, eight native crypto positive/negative tests and three policy decisions, with in-app proof.
7. **New:** ZIP export of the locally stored JSON proof files using Android's system file chooser.
8. The older browser-based SafeFlow remains a separate app. **RGMPKT02 packets are not verified compatible with its format.**

## Security and format

No Android INTERNET permission, no root, no OS shell, no foreign Android runtime dependencies, no external file uploads. Android `ContentResolver` grants are explicitly controlled by the person using the phone.

Packet layout (all lengths in bytes; big-endian integer):
- Magic ASCII `RGMPKT02` (8), version (1), salt (16), nonce (12), original size (4), original SHA-256 (32), followed by AES-GCM ciphertext and 16-byte authentication tag.
- Header is authenticated as AES-GCM Additional Authenticated Data. A complete package holds the **entire encrypted payload**. This is **not** a 1.1-byte seed compression technology.
- Passwords are locally derived on the device; the API uses char arrays cleared after operations. Output file writes occur only on user confirmation.

## Installation and data preservation

V2 package is **`de.rhodiumgermany.mamamobile.v2`**; V1 remains a separate package and its private evidence is not deleted or migrated. Install debug APK only on the owner-approved research Android device. Android must approve the new app installation.

Note: V2's full-acceptance tests are executed after first launch, not claimed passed merely because GitHub CI compiled the APK. A green Github build establishes source integrity and compilation/JVM crypto tests, not a certified mobile deployment.

## Limits

- No Android port for Windows Python orchestration, Windows .exe capabilities, DPAPI, local C:/D: inventory or Mama core native execution.
- No proof of universal P=0 error rate, platform failover in milliseconds, partner-grade security or full mobile sync.
- This app operates offline. The separate previously installed Rhodium Owner-Agent handles Tailscale-restricted status reporting, not remote command execution.
- New V2 source stays on the private research branch; no deployment to the Arbeiterbox.

## CI

`python3 verify_exact_sources.py` verifies the nine source SHA-256 values and offline manifest, `ci/VerifyNativeCrypto.java` exercises the same Java crypto implementation with JDK-17 and an isolated test-only JSON shim, and `gradle :app:assembleDebug` builds Android-native APK.
