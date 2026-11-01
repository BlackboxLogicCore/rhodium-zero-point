# Rhodium Germany - private bridge launcher
# Periodic poll of one private repository; validated update, no inbound listener.
param([ValidateSet('Install','Once')][string]$Mode='Once')
$ErrorActionPreference = 'Stop'
$Repo = 'BlackboxLogicCore/rhodium-zero-point'
$TaskName = 'Rhodium-Germany-Private-Bridge'
$ExpectedBridgeSha256 = '23AF848244EBDD221916585DF71CA949CCE2D69488A607CF0AD6873B575380DA'
$BridgePath = Join-Path $PSScriptRoot 'Rhodium-Private-Bridge.ps1'
$LogPath = Join-Path $PSScriptRoot 'Rhodium-Bridge-Launcher.log'
$env:GH_PROMPT_DISABLED = '1'

function Log-Line([string]$Message) {
  $line = ('{0} | {1}' -f ([DateTime]::Now.ToString('s')), $Message)
  Add-Content -LiteralPath $LogPath -Value $line -Encoding UTF8
  Write-Output $line
}
function GitHub-Content {
  if (-not (Get-Command gh -ErrorAction SilentlyContinue)) {
    throw 'GitHub CLI not found in scheduled task context'
  }
  $isPrivate = & gh api ('repos/{0}' -f $Repo) --jq '.private'
  if ($LASTEXITCODE -ne 0 -or (($isPrivate | Out-String).Trim()) -ne 'true') {
    throw 'GitHub auth failed or repository is not private'
  }
  $b64 = & gh api ('repos/{0}/git/blobs/f6830e358726fc43718eced8af60f7e79dadfdef' -f $Repo) --jq '.content'
  if ($LASTEXITCODE -ne 0) { throw 'Cannot retrieve approved bridge version' }
  $encoded = ($b64 | Out-String) -replace '\s',''
  if ([string]::IsNullOrWhiteSpace($encoded)) { throw 'Remote bridge is empty' }
  return [Text.Encoding]::UTF8.GetString([Convert]::FromBase64String($encoded))
}
function Assert-ValidPowerShell([string]$Source) {
  $hasher = [Security.Cryptography.SHA256]::Create()
  try { $actual = [BitConverter]::ToString($hasher.ComputeHash([Text.Encoding]::UTF8.GetBytes($Source))).Replace('-','') }
  finally { $hasher.Dispose() }
  if ($actual -cne $ExpectedBridgeSha256) { throw 'Approved bridge SHA256 mismatch' }
  $tokens = $null
  $errors = $null
  [System.Management.Automation.Language.Parser]::ParseInput($Source,[ref]$tokens,[ref]$errors) | Out-Null
  if (@($errors).Count -ne 0) {
    throw ('New bridge has syntax errors: {0}' -f (($errors | Select-Object -First 2 | ForEach-Object Message) -join '; '))
  }
  if ($Source -notmatch [regex]::Escape("RHODIUM: BOSS-PREFLIGHT") -or $Source -notmatch [regex]::Escape("RHODIUM: STATUS")) {
    throw 'Unrecognized bridge version'
  }
}
function Update-Bridge {
  $source = GitHub-Content
  Assert-ValidPowerShell $source
  if (Test-Path -LiteralPath $BridgePath -PathType Leaf) {
    $old = [IO.File]::ReadAllText($BridgePath)
    if ($source -ceq $old) { return }
    throw 'Existing bridge differs from approved source; file preserved'
  }
  $temp = $BridgePath + '.new'
  $backup = $BridgePath + '.previous'
  [IO.File]::WriteAllText($temp,$source,[Text.UTF8Encoding]::new($false))
  if (Test-Path -LiteralPath $BridgePath -PathType Leaf) {
    [IO.File]::Replace($temp,$BridgePath,$backup)
  } else {
    Move-Item -LiteralPath $temp -Destination $BridgePath
  }
  Log-Line 'BRIDGE_UPDATE=PASS; SYNTAX=PASS; BACKUP_PRESERVED=true'
}
function Install-Task {
  $taskCommand = 'powershell.exe -NoProfile -NonInteractive -WindowStyle Hidden -ExecutionPolicy Bypass -File "' + $PSCommandPath + '" -Mode Once'
  $null = & schtasks.exe /Create /F /SC MINUTE /MO 1 /TN $TaskName /TR $taskCommand 2>&1
  if ($LASTEXITCODE -ne 0) { throw 'Unable to install recurring scheduled task' }
  Log-Line 'AUTO_CONNECT=INSTALLED; EVERY_MINUTE=true; NO_DESKTOP_COMMANDER=true'
}
$mutex = [System.Threading.Mutex]::new($false,'Local\RhodiumGermanyBridgeLauncher')
$locked = $false
try {
  $locked = $mutex.WaitOne(0)
  if (-not $locked) { return }
  if ($Mode -eq 'Install') { Install-Task }
  Update-Bridge
  & powershell.exe -NoProfile -NonInteractive -ExecutionPolicy Bypass -File $BridgePath -Mode Once -StatusOnly
  if ($LASTEXITCODE -ne 0) { throw ('Bridge task exited with {0}' -f $LASTEXITCODE) }
  if ($Mode -eq 'Install') { Log-Line 'BRIDGE_FIRST_RUN=PASS' }
} catch {
  Log-Line ('BRIDGE_ERROR=' + $_.Exception.Message)
  exit 1
} finally {
  if ($locked) { $mutex.ReleaseMutex() }
  $mutex.Dispose()
}
