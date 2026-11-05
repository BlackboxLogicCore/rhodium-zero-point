"""Start the existing owner restore CLI inside a new, protected Windows folder."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess

ROOT = Path(r"D:\Rhodium-Tests\ANDROID-BUILD-TOOLS-20261102")
RESTORE = ROOT / "OWNER-WINDOWS-RESTORE-17dc82f"
JAR = RESTORE / "owner-archive-restore.jar"
JAVA = ROOT / "jdk.zip.extracted/jdk-17.0.20+8/bin/java.exe"
POWERSHELL = Path(os.environ["SystemRoot"]) / "System32/WindowsPowerShell/v1.0/powershell.exe"
PREPARE = r"""
$ErrorActionPreference = 'Stop'
$sid = [Security.Principal.WindowsIdentity]::GetCurrent().User
$system = [Security.Principal.SecurityIdentifier]::new('S-1-5-18')
$base = [IO.DirectoryInfo]::new([Environment]::GetFolderPath('LocalApplicationData'))
for ($ancestor = $base; $null -ne $ancestor; $ancestor = $ancestor.Parent) {
    if (-not $ancestor.Exists -or ($ancestor.Attributes -band [IO.FileAttributes]::ReparsePoint)) {
        throw 'RESTORE_PARENT_MISSING_OR_REPARSE'
    }
}
$acl = [Security.AccessControl.DirectorySecurity]::new()
$acl.SetOwner($sid)
$acl.SetAccessRuleProtection($true, $false)
$inherit = [Security.AccessControl.InheritanceFlags]'ContainerInherit,ObjectInherit'
foreach ($principal in @($sid, $system)) {
    $acl.AddAccessRule([Security.AccessControl.FileSystemAccessRule]::new(
        $principal, 'FullControl', $inherit, 'None', 'Allow'))
}
$directory = [IO.DirectoryInfo]::new((Join-Path $base.FullName ('Rhodium-Restore-' + [guid]::NewGuid().ToString('N'))))
if ($directory.Exists) { throw 'RESTORE_ROOT_ALREADY_EXISTS' }
$directory.Create($acl)
$actual = Get-Acl -LiteralPath $directory.FullName
$rules = @($actual.GetAccessRules($true, $true, [Security.Principal.SecurityIdentifier]))
if (-not $actual.AreAccessRulesProtected -or $actual.GetOwner([Security.Principal.SecurityIdentifier]).Value -ne $sid.Value -or $rules.Count -ne 2) {
    throw 'RESTORE_ROOT_ACL'
}
foreach ($principal in @($sid, $system)) {
    $matching = @($rules | Where-Object {
        $_.IdentityReference.Value -eq $principal.Value -and $_.FileSystemRights -eq 'FullControl' -and
        $_.AccessControlType -eq 'Allow' -and $_.InheritanceFlags -eq $inherit -and
        $_.PropagationFlags -eq 'None' -and -not $_.IsInherited
    })
    if ($matching.Count -ne 1) { throw 'RESTORE_ROOT_ACCESS_RULE' }
}
[Console]::OutputEncoding = [Text.UTF8Encoding]::new($false)
@{root = $directory.FullName} | ConvertTo-Json -Compress
"""

def pinned_tool(path, expected):
    with path.open("rb") as stream:
        if hashlib.file_digest(stream, "sha256").hexdigest() != expected:
            raise RuntimeError("Tool integrity check failed: " + path.name)

def prepare_private_root():
    result = subprocess.run(
        [str(POWERSHELL), "-NoProfile", "-NonInteractive", "-Command", PREPARE],
        stdin=subprocess.DEVNULL, capture_output=True, encoding="utf-8", timeout=30,
    )
    if result.returncode != 0:
        raise RuntimeError("Windows could not establish the private recovery folder.")
    return Path(json.loads(result.stdout)["root"])

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    args = parser.parse_args()
    if not args.archive.is_file():
        parser.error("Archive file is missing.")
    pinned_tool(JAR, "63c3776ca5e99e733f0e4c405e62579e1aa8e5b64ff40e51c3d7c93cfb66b334")
    pinned_tool(JAVA, "5b463cad4fcd8e4c655cc1c6f45a3b2ebb002adac94ebad2fdaa4f43e2aee211")
    destination = prepare_private_root() / "restored"
    print("Recovery destination: " + str(destination), flush=True)
    java_environment = {key: value for key, value in os.environ.items()
                        if key.upper() not in {"JAVA_TOOL_OPTIONS", "JDK_JAVA_OPTIONS", "_JAVA_OPTIONS", "CLASSPATH"}}
    return subprocess.run([str(JAVA), "-jar", str(JAR), str(args.archive.absolute()), str(destination)],
                          env=java_environment).returncode

if __name__ == "__main__":
    raise SystemExit(main())
