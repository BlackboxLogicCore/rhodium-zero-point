# Shared user-state repository V1 (research)

`AtomicUserStateRepository` stores one validated pair of exact chat and knowledge
serializations in a single `active-state.bin`. It is not yet called by MainActivity.
No installed application, legacy store, Worker or Box core has been changed.

## Commit and recovery rules

- Caller supplies a private directory, later an Android app-private files subdirectory.
- A snapshot is immutable. Both serialized inputs are validated before filesystem writes.
- Cooperating repository instances use a canonical-directory process monitor and an OS file lock.
- Updates require the expected current pair digest (optimistic content comparison).
  The digest is a content identifier, **not a credential or monotonically increasing version**.
- The complete previous pair is published first; the complete active pair is published second.
  Each uses a same-directory temporary file, file-descriptor sync, and required `ATOMIC_MOVE`.
  There is no non-atomic fallback. Failed previous writes abort the active update.
- `rollback` swaps back to a validated previous pair while retaining the replaced pair.
- Missing/corrupt/trailing/over-limit data raises an error; it never silently becomes empty.
  Explicit `recoverMissing` can republish a hash-pinned previous pair only when the active
  file is absent. It cannot overwrite an existing corrupt file. Preserve that original for diagnosis.
- Initialization is explicit and refuses either pre-existing state slot. Retained previous-only
  initialization must be recovered explicitly, never reinitialized.
- Archive export captures one locked pair. Import decrypts/authenticates and validates both
  payloads before acquiring the commit lock; a concurrent change causes stale-writer rejection.

The format is `RHPAIR01`, big-endian int chat length + bytes, int knowledge length + bytes,
then SHA-256 of all preceding bytes. Checksums detect accidental damage, not malicious replacement.
Active/previous files are **not separately encrypted**. Directory privacy and OS storage encryption
are prerequisites. Only portable exports use the existing authenticated encrypted archive format.

## Measured scope

Self-tests use generated, public, controlled data in fresh temporary filesystem directories.
They exercise exact pair bytes, independent encrypted imports and fresh JVM reopening, rollback,
two competing JVM writers, invalid imports, stale updates, failed previous-slot writes,
interrupted-initialization recovery and corrupted active data. An independent Node parser checks
the pair checksum and compares both payloads directly with fixture originals.

Linux/Windows JVM results do not establish Android filesystem/provider compatibility, power-cut
durability, actual device failover, real owner-data recovery, or a working dialogue model.
File sync is tested through normal operation; directory entries are not explicitly fsynced.
No sudden-power-loss/disk-full test has been performed. Unsupported atomic replacement must fail.
Locks protect participating writers, not arbitrary filesystem edits by another program.

## Next integration

Read current MainActivity/legacy stores and parallel changes first. Preserve and byte-verify legacy
chat and knowledge files before an explicit migration into a new private directory; retain old files.
Route **every** subsequent chat/knowledge save through this one repository before activating archive UI.
Do not mix old independent writes with the new pair. Add explicit Android document-picker export/import,
transient recovery-phrase input and rollback handling; never log or persist the phrase.
Build/sign without replacing existing owner keys; then test on authorized A14/tablet, including laptop-off
and actual app restart/device failure. None of those later integration steps is claimed here.
