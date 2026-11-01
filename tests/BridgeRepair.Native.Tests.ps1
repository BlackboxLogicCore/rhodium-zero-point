param([switch]$ExpectUnrepaired)
$ErrorActionPreference = 'Stop'
$name = 'Rhodium-Germany-Private-Bridge'
if (Get-ScheduledTask -TaskName $name -ErrorAction SilentlyContinue) { throw 'CI_TASK_ALREADY_EXISTS' }
$state = Join-Path $env:LOCALAPPDATA ('RhodiumGermany\BridgeRepairCI\' + [guid]::NewGuid().ToString('N'))
$owner = [Security.Principal.WindowsIdentity]::GetCurrent().Name
$sid = [Security.Principal.WindowsIdentity]::GetCurrent().User.Value
$checks = 0
function Assert-True([bool]$Condition, [string]$Message) {
  if (-not $Condition) { throw $Message }
  $script:checks++
}
try {
  $action = New-ScheduledTaskAction -Execute 'powershell.exe' -Argument '-NoProfile -File Z:\RHODIUM-CI-MISSING\Rhodium-Bridge-Launcher.ps1 -Mode Once'
  $principal = New-ScheduledTaskPrincipal -UserId 'SYSTEM' -LogonType ServiceAccount -RunLevel Highest
  $settings = New-ScheduledTaskSettingsSet -MultipleInstances IgnoreNew
  $settings.DisallowStartIfOnBatteries = $true
  $settings.StopIfGoingOnBatteries = $true
  $trigger = New-ScheduledTaskTrigger -Once -At ([datetime]'2099-01-01T12:00:00')
  $null = Register-ScheduledTask -TaskName $name -Action $action -Principal $principal -Settings $settings -Trigger $trigger
  $before = Get-ScheduledTask -TaskName $name
  $beforeXml = Export-ScheduledTask -TaskName $name
  Assert-True ($before.Principal.UserId -ne $sid) 'Fixture does not reproduce wrong owner'
  Assert-True (-not (Test-Path 'Z:\RHODIUM-CI-MISSING\Rhodium-Bridge-Launcher.ps1')) 'Fixture path unexpectedly exists'
  Assert-True $before.Settings.DisallowStartIfOnBatteries 'Fixture does not reproduce battery restriction'
  Write-Output 'RHODIUM_REPAIR_RED=REPRODUCED_MISSING_SCRIPT_WRONG_OWNER_BATTERY_GATE'
  if ($ExpectUnrepaired) { return }

  $repair = Join-Path $PSScriptRoot '..\bridge\RHODIUM-BRIDGE-REPARATUR-20261101.ps1'
  & $repair -ExpectedOwner $owner -StateDirectory $state -NoStart -WhatIf
  Assert-True ((Export-ScheduledTask -TaskName $name) -eq $beforeXml) 'Preview modified task'
  Assert-True (-not (Test-Path -LiteralPath $state)) 'Preview wrote state directory'
  & $repair -ExpectedOwner $owner -StateDirectory $state -NoStart
  Assert-True ($LASTEXITCODE -eq 0) 'Repair returned failure'
  $after = Get-ScheduledTask -TaskName $name
  $actualSid = $after.Principal.UserId
  if ($actualSid -notlike 'S-1-*') { $actualSid = ([Security.Principal.NTAccount]$actualSid).Translate([Security.Principal.SecurityIdentifier]).Value }
  Assert-True ($actualSid -eq $sid) 'Owner was not repaired'
  Assert-True ($after.Principal.LogonType -eq 'Interactive') 'Interactive logon was not preserved'
  Assert-True ($after.Principal.RunLevel -eq 'Limited') 'Task unexpectedly elevated'
  Assert-True (-not $after.Settings.Enabled) 'NoStart left a recurring task enabled'
  Assert-True (-not $after.Settings.DisallowStartIfOnBatteries) 'Battery start gate not removed'
  Assert-True (-not $after.Settings.StopIfGoingOnBatteries) 'Battery stop gate not removed'
  Assert-True ($after.Settings.MultipleInstances -eq 'IgnoreNew') 'Multiple instance rule changed'
  Assert-True ($after.Triggers.Count -eq $before.Triggers.Count) 'Trigger count changed'
  Assert-True ($after.Triggers[0].StartBoundary -eq $before.Triggers[0].StartBoundary) 'Trigger schedule changed'
  Assert-True ($after.Actions[0].WorkingDirectory -eq $state) 'Working directory not repaired'
  $launcher = Join-Path $state 'Rhodium-Bridge-Launcher.ps1'
  $bridge = Join-Path $state 'Rhodium-Private-Bridge.ps1'
  Assert-True (Test-Path -LiteralPath $launcher) 'Launcher not restored'
  Assert-True (Test-Path -LiteralPath $bridge) 'Bridge not restored'
  Assert-True ($after.Actions[0].Arguments.Contains('"' + $launcher + '"')) 'Launcher path not quoted'
  Assert-True ((Get-Content -LiteralPath (Join-Path $state 'TASK-BEFORE-REPAIR.xml') -Raw) -eq $beforeXml) 'Original task XML not preserved'
  $backupHash = (Get-FileHash -LiteralPath (Join-Path $state 'TASK-BEFORE-REPAIR.xml')).Hash
  & $repair -ExpectedOwner $owner -StateDirectory $state -NoStart
  Assert-True ($LASTEXITCODE -eq 0) 'Idempotent repair failed'
  Assert-True ((Get-FileHash -LiteralPath (Join-Path $state 'TASK-BEFORE-REPAIR.xml')).Hash -eq $backupHash) 'Rerun overwrote original backup'

  # Real bridge routing, with only the external gh process replaced by a
  # hermetic test function. Never sends a machine report to the real repo.
  $global:RHODIUM_CI_BridgeRequests = [System.Collections.Generic.List[string]]::new()
  $global:RHODIUM_CI_GhCalls = [System.Collections.Generic.List[string]]::new()
  $probeJson = '[{"number":22,"title":"RHODIUM: STATUS","user":{"login":"BlackboxLogicCore"}},{"number":21,"title":"RHODIUM: GATEKEEPER","user":{"login":"BlackboxLogicCore"}}]'
  $probe = @(ConvertFrom-Json -InputObject $probeJson)
  Write-Output ('JSON_PROBE: count={0}; firstType={1}' -f $probe.Count,$probe[0].GetType().FullName)
  function global:gh {
    $global:LASTEXITCODE = 0
    $a = @($args)
    $joined = $a -join ' '
    $global:RHODIUM_CI_GhCalls.Add($joined)
    if ($joined -match 'issues\?state=open') {
      return '[{"number":22,"title":"RHODIUM: STATUS","user":{"login":"BlackboxLogicCore"}},{"number":21,"title":"RHODIUM: GATEKEEPER","user":{"login":"BlackboxLogicCore"}},{"number":14,"title":"RHODIUM: FIND-TEST","user":{"login":"BlackboxLogicCore"}}]'
    }
    if ($joined -match 'repos/BlackboxLogicCore/rhodium-zero-point/issues/(\d+)/comments') { $global:RHODIUM_CI_BridgeRequests.Add('POST:' + $Matches[1]); return '{}' }
    if ($joined -match 'repos/BlackboxLogicCore/rhodium-zero-point/issues/(\d+)') { $global:RHODIUM_CI_BridgeRequests.Add('PATCH:' + $Matches[1]); return '{}' }
    throw 'UNEXPECTED_GH_REQUEST'
  }
  & $bridge -Mode Once -StatusOnly
  Write-Output ('GH_CALLS=' + ($global:RHODIUM_CI_GhCalls -join ' || '))
  Write-Output ('BRIDGE_ACTIONS=' + ($global:RHODIUM_CI_BridgeRequests -join ','))
  Assert-True ($LASTEXITCODE -eq 0) 'Status-only bridge failed'
  Assert-True ($global:RHODIUM_CI_BridgeRequests.Count -eq 2) 'Unexpected bridge action count'
  Assert-True ($global:RHODIUM_CI_BridgeRequests[0] -eq 'POST:22' -and $global:RHODIUM_CI_BridgeRequests[1] -eq 'PATCH:22') 'Unrelated issue executed'
  Remove-Item Function:\global:gh

  # Existing modified executable code is preserved and blocks reconfiguration.
  $global:RHODIUM_CI_ApprovedBridgeBase64 = [Convert]::ToBase64String([IO.File]::ReadAllBytes($bridge))
  Add-Content -LiteralPath $bridge -Value '# unexpected local modification'
  $changedHash = (Get-FileHash -LiteralPath $bridge).Hash
  $taskBeforeBad = Export-ScheduledTask -TaskName $name
  & $repair -ExpectedOwner $owner -StateDirectory $state -NoStart
  Assert-True ($LASTEXITCODE -ne 0) 'Changed existing source was silently overwritten'
  Assert-True ((Export-ScheduledTask -TaskName $name) -eq $taskBeforeBad) 'Blocked repair modified task'
  function global:gh {
    $global:LASTEXITCODE = 0
    $joined = $args -join ' '
    if ($joined -match '\.private') { return 'true' }
    if ($joined -match '/git/blobs/') { return $global:RHODIUM_CI_ApprovedBridgeBase64 }
    throw 'UNEXPECTED_LAUNCHER_GH_REQUEST'
  }
  & $launcher -Mode Once
  Assert-True ($LASTEXITCODE -ne 0) 'Launcher overwrote changed cached source'
  Assert-True ((Get-FileHash -LiteralPath $bridge).Hash -eq $changedHash) 'Launcher did not preserve changed source'
  Remove-Item Function:\global:gh
  & $repair -ExpectedOwner ($owner + '.unexpected') -StateDirectory $state -NoStart
  Assert-True ($LASTEXITCODE -ne 0) 'Wrong owner was accepted'
  Assert-True ((Export-ScheduledTask -TaskName $name) -eq $taskBeforeBad) 'Wrong owner modified task'
  Write-Output ('RHODIUM_BRIDGE_NATIVE_REPAIR={0}/{0} PASS' -f $checks)
} finally {
  Unregister-ScheduledTask -TaskName $name -Confirm:$false -ErrorAction SilentlyContinue
  Remove-Item Function:\global:gh -ErrorAction SilentlyContinue
  # Only the unique disposable CI fixture created above is removed.
  if (Test-Path -LiteralPath $state) { Remove-Item -LiteralPath $state -Recurse -Force }
}
# Expected negative child-script exit codes must not become the suite exit code.
exit 0
