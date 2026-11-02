# Lossless legacy-state migration and app wiring (research source)

`LegacyStateMigration.open(appFiles)` reads the existing chat/knowledge base, `.bak`
and `.new` files without invoking Android AtomicFile's mutating recovery operations.
Existing `.bak` takes precedence. A `.new` without any committed base/backup blocks
migration. Invalid committed data is rejected. Both chosen serializations must round-trip
to the same exact bytes before any shared active state is initialized.

Every present original object is retained in `shared-user-state-v1/legacy-preserved-v1`,
with exact bytes and SHA-256 checked against the source and a second source read before
activation. A deterministic `LEGACY-MANIFEST.json` records each slot, absence, size,
digest and chosen slot. Existing conflicting retained copies are never overwritten.
An interrupted/incomplete backup can therefore require diagnosis rather than automatic
replacement. Legacy originals are never renamed, deleted or rewritten by migration.

Once a shared active/previous state exists, legacy files are never remigrated. Corrupt
or previous-only shared state fails closed; recover it explicitly, do not overlay old data.
Migration uses a process monitor and file lock; these coordinate participating migration
calls, not arbitrary external legacy writers. A detected source change aborts activation.
Capture is not a filesystem-wide atomic snapshot against unrelated writers.

MainActivity source now loads this shared repository and routes new-thread, message and
knowledge-import writes through one pair commit. Candidates are copied before mutation;
in-memory state is published only after commit. One shared monitor covers both UI and
background knowledge writes. A save failure blocks both writers. Neither old store is
used as a fallback after activation. Old store classes remain unchanged for reference.

## Evidence and limits

The new 20-check suite executes actual temporary filesystem operations with controlled
public data, not installed Android data. It covers exact migration/retained originals,
`.bak` precedence and `.new` retention, invalid inputs, existing shared-state precedence,
empty first-use, conflicting backup refusal and corrupt-state refusal. Independent Node
code reopens the manifest and compares all present fixture originals/backups and hashes.
The existing 35-check shared-store suite and all previous pure Java suites remain required.

MainActivity has been parsed by the real Java compiler parser without Android libraries.
This establishes Java **syntax only**, not Android API linkage or a working APK. A full
Android build and instrumentation/device execution remain pending. No SDK was located
in the targeted checked locations; this is not a claim none exists anywhere.
No installed app, real owner data, signing key, Box core or Worker was modified.
No Android/storage/power-cut/device-failure/whole-Box acceptance is implied.

Next: obtain/locate the official Android build toolchain, build and check this wiring;
then add explicit document-picker archive export/import with transient recovery phrase
and tested rollback. Install only over a matching authorized signature without deleting
existing apps/data; test on authorized real A14/tablet, including laptop-off operation.
General dialogue-model integration remains a separate unfinished requirement.
