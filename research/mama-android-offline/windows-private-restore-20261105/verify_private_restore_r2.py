"""Exercise the private root and existing restore fixture with public data only."""
import hashlib
import json
from pathlib import Path
import struct
import sys
import subprocess
import time

from owner_private_restore import JAVA, JAR, POWERSHELL, RESTORE, prepare_private_root

FIXTURE = RESTORE.parent.parent / "RHODIUM-PORTABLE-STATE-20261102/verified-fixture/fixture"
start = time.perf_counter()
root = prepare_private_root()
destination = root / "restored"
result = subprocess.run([
    str(JAVA), "-cp", str(JAR) + ";" + str(RESTORE / "fixture-classes"),
    "de.rhodiumgermany.mamamobile.OwnerArchiveRestoreFixture", str(FIXTURE), str(destination)
], capture_output=True, text=True, timeout=30, check=True)
if not result.stdout.strip().startswith("PASS "):
    raise RuntimeError("Missing fixture PASS")
chat = (FIXTURE / "chat.bin").read_bytes()
knowledge = (FIXTURE / "knowledge.bin").read_bytes()
payload = b"RHPAIR01" + struct.pack(">I", len(chat)) + chat + struct.pack(">I", len(knowledge)) + knowledge
expected = payload + hashlib.sha256(payload).digest()
roots = [Path(sys.argv[1]), root]
for folder in roots:
    for name in ("active-state.bin", "previous-state.bin"):
        if (folder / "restored" / name).read_bytes() != expected:
            raise RuntimeError("Restore byte mismatch")
command = r"""
$ErrorActionPreference = 'Stop'
$sid = [Security.Principal.WindowsIdentity]::GetCurrent().User.Value
foreach ($item in @((Get-Item -LiteralPath $root)) + @(Get-ChildItem -LiteralPath $root -Recurse -Force)) {
    $acl = Get-Acl -LiteralPath $item.FullName
    $rules = @($acl.GetAccessRules($true, $true, [Security.Principal.SecurityIdentifier]))
    $owner = $acl.GetOwner([Security.Principal.SecurityIdentifier]).Value
    $isRoot = $item.FullName -eq $root
    if ($rules.Count -ne 2 -or ($isRoot -and $owner -ne $sid) -or
        (-not $isRoot -and $owner -notin @($sid, 'S-1-5-32-544'))) {
        throw 'ACL_READBACK'
    }
    foreach ($principal in @($sid, 'S-1-5-18')) {
        if (@($rules | Where-Object {$_.IdentityReference.Value -eq $principal -and
            $_.FileSystemRights -eq 'FullControl' -and $_.AccessControlType -eq 'Allow' -and
            $_.IsInherited -eq (-not $isRoot)}).Count -ne 1) {
            throw 'ACL_PRINCIPAL'
        }
    }
    if ($item.FullName -eq $root -and -not $acl.AreAccessRulesProtected) { throw 'ACL_INHERITANCE' }
}
'PASS_ACL_TREE'
"""
for folder in roots:
    quoted = "'" + str(folder).replace("'", "''") + "'"
    acl = subprocess.run([str(POWERSHELL), "-NoProfile", "-NonInteractive", "-Command",
                          "$root = " + quoted + "\n" + command],
                         capture_output=True, text=True, timeout=30, check=True)
    if acl.stdout.strip() != "PASS_ACL_TREE":
        raise RuntimeError("Missing ACL readback")
report = dict(scope="WINDOWS_PUBLIC_FIXTURE_ONLY", restored_files=4, audited_restore_roots=2,
              state_sha256=hashlib.sha256(expected).hexdigest(), byte_equal=True,
              acl_tree_verified=True, allowed_principals=["current Windows user", "SYSTEM"],
              interactive_prompt_tested=False, owner_data_tested=False,
              elapsed_seconds=time.perf_counter()-start)
with Path(__file__).with_name("PRIVATE-RESTORE-VERIFICATION.json").open("x", encoding="utf-8") as output:
    json.dump(report, output, indent=2, sort_keys=True)
print(json.dumps(report))
