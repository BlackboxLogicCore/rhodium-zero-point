# Existing Private Bridge Repair Implementation Plan

> Execute inline, as the owner explicitly requested autonomous completion without repeated process questions.

Goal: restore the existing scheduled private bridge after the owner proved its launcher is missing and its principal is the old account.

Observed target: task `Rhodium-Germany-Private-Bridge`, root task folder, old interactive principal `opel-`, current owner `rhodium-germany\kaiku`, absent launcher `C:\Rhodium-Germany\OWNER-LAPTOP-AGENT\Rhodium-Bridge-Launcher.ps1`, both battery restrictions true, last result 0xFFFD0000. Do not infer any Mama state from these task errors.

Use a single self-contained Windows PowerShell repair file. Embed SHA-256-pinned versions of the two existing private bridge scripts, stage them only in the current owner's local profile, preserve the original task XML, retain triggers and single-instance policy, use the current owner with interactive limited execution, permit the small status poll on battery, and start only after existing gh authentication confirms the private repository. No installation of tools or reading/exporting secret material.

The restored launcher must obtain only an immutable, hash-checked bridge blob and invoke status-only mode. That mode accepts only issue 22 with the existing exact owner/title/label checks; old pending jobs 21 and 14 must remain unexecuted. Add the requested BRIDGE_ACTIVE status field. No Mama/worker code, box data or keys are changed.

Tests: reproduce wrong-account/missing-file/battery settings with a disposable real Windows scheduled task; repair it without starting it; verify principal, action, trigger, preserved XML and idempotency. Replace only gh with a hermetic function while executing the actual restored bridge, checking that only issue 22 is posted/closed. A changed cached source must block before task modification. Exercise preview without changing task/files. Device transport and actual Windows owner execution remain separate from CI acceptance.

Ruling: preserve the existing `IgnoreNew` and trigger configuration. Use limited interactive execution, not SYSTEM or a password-backed service account. A missing current-user gh authentication is a blocker, not permission to copy credentials from another profile. Keep one original task backup and never overwrite unrecognized source files.
