# Rhodium Germany Mama Mobile — independent offline research core

This is a **mobile native Android port of testable, platform-independent parts** of the owner's native Mama orchestration. Built from a SHA-256 indexed byte-exact snapshot of nine owner-provided source files, including the original Python orchestration source, policy, manifest, seal and five capability descriptors. **Original Python is packaged for audit only; the Android execution is native Java**. Windows EXE capabilities are deliberately NOT executed or claimed equivalent.

Functions:
1. Offline hash audit of all nine exact source assets; no internet, no backup permission.
2. Offline policy routing and task decomposition from original capability descriptors with fail-closed behavior for actions that require Windows executables, remote state or owner approval.
3. Native deterministic matrix reversible tests and SHA-256 matching using local buffers.
4. Read-only Android Storage Access Framework inventory / SHA-256 grouping on a user-picked folder (separate from Windows C/D inventory). No deletion, no upload.
5. Local per-run JSON evidence in private app storage (no arbitrary shell, no remote upload).
6. Mobile SafeFlow remains a separate already-installed PWA with verified 6/6 local browser tests.

Important distinctions: Does not operate on Windows C/D, cannot run Windows .exe or the original Python interpreter, and is NOT a full identical executable Mama clone or complete production security verification. The full original Mama on Windows remains unchanged.

Build from this directory with JDK 17 + Android SDK 35 and Gradle 8.10.2: `gradle :app:assembleDebug`. The APK is a new package `de.rhodiumgermany.mamamobile`, isolated from the already-running owner status agent.

No INTERNET permission, no sensitive device permissions, no dependencies beyond Android platform Java runtime. Private research only. Customer or Mama production promotion needs owner authorization and regression proofs.
