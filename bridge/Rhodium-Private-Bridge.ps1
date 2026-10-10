# Rhodium Germany: private GitHub-to-Windows task bridge
# No external AI, no inbound port, no arbitrary remote shell commands.
param([ValidateSet('Once','Install')][string]$Mode = 'Once')
$ErrorActionPreference = 'Stop'
$Repo = 'BlackboxLogicCore/rhodium-zero-point'
$TaskName = 'Rhodium-Germany-Private-Bridge'
$LogPath = Join-Path $PSScriptRoot 'Rhodium-Private-Bridge.log'
$env:GH_PROMPT_DISABLED = '1'

function Write-LocalLog([string]$Message) {
  $line = ('{0} | {1}' -f ([DateTime]::Now.ToString('s')), $Message)
  Add-Content -LiteralPath $LogPath -Value $line -Encoding UTF8
  Write-Output $line
}

function Run-Gh([string[]]$CliArgs) {
  $output = & gh @CliArgs 2>&1
  if ($LASTEXITCODE -ne 0) {
    throw ('GitHub CLI failed (exit {0}): {1}' -f $LASTEXITCODE, (($output | Out-String).Trim()))
  }
  return ($output | Out-String)
}

function Get-Inventory {
  $lines = New-Object 'System.Collections.Generic.List[string]'
  $lines.Add('RHODIUM_BOX_REPORT=TEST_INVENTORY')
  $lines.Add(('DEVICE={0}' -f $env:COMPUTERNAME))
  $lines.Add(('DATE={0}' -f ([DateTime]::Now.ToString('s'))))
  $lines.Add(('OWNER_AGENT_PRESENT={0}' -f (Test-Path -LiteralPath 'C:\Rhodium-Germany\OWNER-LAPTOP-AGENT\RHODIUM-OWNER-AGENT-V1\Rhodium-Owner-Agent.ps1')))
  $lines.Add(('PYTHON_PRESENT={0}' -f [bool](Get-Command python -ErrorAction SilentlyContinue)))
  $locations = @('C:\Rhodium-Germany\BOXEN','C:\Rhodium-Germany\OWNER-LAPTOP-AGENT','C:\Rhodium-Germany\Fox','D:\Rhodium-Tests','D:\Rhodium-Germany')
  $files = @()
  foreach ($loc in $locations) {
    if (-not (Test-Path -LiteralPath $loc -PathType Container)) { continue }
    $lines.Add(('SEARCH_ROOT={0}' -f $loc))
    $found = @(Get-ChildItem -LiteralPath $loc -Recurse -File -ErrorAction SilentlyContinue | Where-Object {
      $_.Extension -in @('.py','.ps1','.cmd','.bat') -and
      $_.Name -match '(?i)boss|matrix|hutter|restore|owner|epic|saa|one.byte|roundtrip|real.500k' -and
      $_.FullName -notmatch '(?i)node_modules|npm-cache|\\.git\\|\\secret|\\token|\\password|\\downloads'
    })
    $files += $found
  }
  $files = @($files | Sort-Object -Property FullName -Unique | Select-Object -First 60)
  $lines.Add(('MATCH_COUNT_REPORTED={0}' -f $files.Count))
  foreach ($f in $files) {
    $lines.Add(('SCRIPT={0} | BYTES={1}' -f $f.FullName, $f.Length))
  }
  $lines.Add('NO_SOURCE_CODE_OR_CREDENTIALS_TRANSMITTED=true')
  return ($lines -join [Environment]::NewLine)
}

function Get-StatusReport {
  return (@(
    'RHODIUM_BOX_REPORT=STATUS',
    ('DEVICE={0}' -f $env:COMPUTERNAME),
    ('DATE={0}' -f ([DateTime]::Now.ToString('s'))),
    ('PRIVATE_REPOSITORY={0}' -f $Repo),
    ('OWNER_AGENT_PRESENT={0}' -f (Test-Path -LiteralPath 'C:\Rhodium-Germany\OWNER-LAPTOP-AGENT\RHODIUM-OWNER-AGENT-V1\Rhodium-Owner-Agent.ps1')),
    'CHANNEL=GITHUB_PRIVATE_ISSUES',
    'REMOTE_SHELL=DISABLED',
    'BOSS_CORE_MODIFIED=false'
  ) -join [Environment]::NewLine)
}

if ($Mode -eq 'Install') {
  if (-not (Get-Command gh -ErrorAction SilentlyContinue)) {
    throw 'GitHub CLI (gh) is not installed or not in PATH. No task installed.'
  }
  $private = (Run-Gh @('api',('repos/{0}' -f $Repo),'--jq','.private')).Trim()
  if ($private -ne 'true') { throw 'Bridge repository must remain private.' }
  $action = 'powershell.exe -NoProfile -NonInteractive -WindowStyle Hidden -ExecutionPolicy Bypass -File "' + $PSCommandPath + '" -Mode Once'
  $result = & schtasks.exe /Create /F /SC MINUTE /MO 1 /TN $TaskName /TR $action 2>&1
  if ($LASTEXITCODE -ne 0) {
    throw ('Cannot register scheduled task: ' + ($result | Out-String))
  }
  Write-LocalLog 'INSTALL=PASS; RETRY_EVERY_MINUTE=true; NO_DESKTOP_COMMANDER=true'
}

if (-not (Get-Command gh -ErrorAction SilentlyContinue)) {
  Write-LocalLog 'ERROR=GitHub CLI missing'
  exit 2
}

$mutex = [System.Threading.Mutex]::new($false, 'Local\RhodiumGermanyPrivateBridge')
$locked = $false
try {
  $locked = $mutex.WaitOne(0)
  if (-not $locked) { exit 0 }
  $json = Run-Gh @('api',("repos/{0}/issues?state=open&labels=rhodium-bridge&per_page=10" -f $Repo))
  $issues = @(ConvertFrom-Json -InputObject $json)
  foreach ($issue in $issues) {
    if ($null -ne $issue.pull_request) { continue }
    if ([string]$issue.user.login -ine 'BlackboxLogicCore') { continue }
    $title = [string]$issue.title
    if ($title -notin @('RHODIUM: FIND-TEST','RHODIUM: STATUS')) { continue }
    $number = [int]$issue.number
    $report = if ($title -eq 'RHODIUM: FIND-TEST') { Get-Inventory } else { Get-StatusReport }
    $null = Run-Gh @('api','-X','POST',("repos/{0}/issues/{1}/comments" -f $Repo,$number),'-f',('body=' + $report))
    $null = Run-Gh @('api','-X','PATCH',("repos/{0}/issues/{1}" -f $Repo,$number),'-f','state=closed')
    Write-LocalLog ('ISSUE_COMPLETED={0}; TYPE={1}' -f $number, $title)
  }
} catch {
  Write-LocalLog ('ERROR=' + $_.Exception.Message)
  exit 1
} finally {
  if ($locked) { $mutex.ReleaseMutex() }
  $mutex.Dispose()
}
