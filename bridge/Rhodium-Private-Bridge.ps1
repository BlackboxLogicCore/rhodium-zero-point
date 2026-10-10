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


function Get-BossInspection {
  $lines = New-Object 'System.Collections.Generic.List[string]'
  $lines.Add('RHODIUM_BOX_REPORT=BOSS_PREFLIGHT')
  $lines.Add(('DEVICE={0}' -f $env:COMPUTERNAME))
  $lines.Add(('DATE={0}' -f ([DateTime]::Now.ToString('s'))))
  $paths = @(
    'D:\Rhodium-Tests\boss_9bit_catalog_full_green.py',
    'D:\Rhodium-Tests\saa_one_byte_research.py',
    'D:\Rhodium-Tests\benchmark_epic19_multi.py',
    'D:\Rhodium-Tests\audit_roundtrips.py',
    'C:\Rhodium-Germany\BOXEN\03_FORSCHUNGSBOX\INBOX\MAMA\ONE-BYTE-TRIAL-DISPATCH-20261009.py',
    'D:\Rhodium-Germany\BOXEN\03_FORSCHUNGSBOX\INBOX\MAMA\ONE-BYTE-TRIAL-DISPATCH-20261009.py'
  )
  foreach ($p in $paths) {
    if (-not (Test-Path -LiteralPath $p -PathType Leaf)) {
      $lines.Add(('FILE_MISSING={0}' -f $p))
      continue
    }
    $item = Get-Item -LiteralPath $p
    $hash = (Get-FileHash -LiteralPath $p -Algorithm SHA256).Hash
    $raw = [IO.File]::ReadAllText($p)
    $flags = @()
    foreach ($term in @('sha256','restore','decompress','unpack','0xA7','0xa7','wire','receiver','original','simulate','mock','catalog','argparse')) {
      if ($raw.IndexOf($term,[StringComparison]::OrdinalIgnoreCase) -ge 0) { $flags += $term }
    }
    $lines.Add(('FILE={0} | BYTES={1} | SHA256={2} | INDICATORS={3}' -f $p, $item.Length, $hash, ($flags -join ',')))
  }
  if (Test-Path -LiteralPath 'D:\Rhodium-Tests' -PathType Container) {
    $matches = @(Get-ChildItem -LiteralPath 'D:\Rhodium-Tests' -File -ErrorAction SilentlyContinue |
      Where-Object { $_.Name -match '(?i)boss|9bit|saa|restore|epic|roundtrip|hutter' } |
      Select-Object -First 40 -ExpandProperty Name)
    $lines.Add(('ROOT_TEST_FILES={0}' -f ($matches -join ';')))
  }
  $lines.Add('SOURCE_CODE_SENT=false')
  $lines.Add('TEST_RUN=false')
  $lines.Add('CORE_CHANGED=false')
  return ($lines -join [Environment]::NewLine)
}

function Invoke-ExistingBossTest {
  $lines = New-Object 'System.Collections.Generic.List[string]'
  $lines.Add('RHODIUM_BOX_REPORT=BOSS_TEST')
  $lines.Add(('DEVICE={0}' -f $env:COMPUTERNAME))
  $lines.Add(('DATE={0}' -f ([DateTime]::Now.ToString('s'))))
  $target = 'D:\Rhodium-Tests\boss_9bit_catalog_full_green.py'
  if (-not (Test-Path -LiteralPath $target -PathType Leaf)) {
    $lines.Add('TEST_EXECUTED=false')
    $lines.Add(('REASON=APPROVED_SCRIPT_NOT_FOUND {0}' -f $target))
    return ($lines -join [Environment]::NewLine)
  }
  $python = Get-Command python -ErrorAction SilentlyContinue
  if (-not $python) {
    $lines.Add('TEST_EXECUTED=false')
    $lines.Add('REASON=PYTHON_NOT_FOUND')
    return ($lines -join [Environment]::NewLine)
  }
  $lines.Add(('SCRIPT_SHA256={0}' -f (Get-FileHash -LiteralPath $target -Algorithm SHA256).Hash))
  $tmpDir = Join-Path $PSScriptRoot 'boss-bridge-reports'
  New-Item -ItemType Directory -Force -Path $tmpDir | Out-Null
  $nonce = [guid]::NewGuid().ToString('N')
  $outPath = Join-Path $tmpDir ('boss-'+$nonce+'.out.txt')
  $errPath = Join-Path $tmpDir ('boss-'+$nonce+'.err.txt')
  $oldFlag = $env:PYTHONDONTWRITEBYTECODE
  $env:PYTHONDONTWRITEBYTECODE = '1'
  try {
    $proc = Start-Process -FilePath $python.Source -ArgumentList ('"{0}"' -f $target) -WorkingDirectory 'D:\Rhodium-Tests' -PassThru -WindowStyle Hidden -RedirectStandardOutput $outPath -RedirectStandardError $errPath
    $done = $proc.WaitForExit(300000)
    if (-not $done) {
      Stop-Process -Id $proc.Id -Force -ErrorAction SilentlyContinue
      $lines.Add('TEST_EXECUTED=true')
      $lines.Add('TEST_FINISHED=false')
      $lines.Add('REASON=TIMEOUT_300_SECONDS')
    } else {
      $proc.Refresh()
      $lines.Add('TEST_EXECUTED=true')
      $lines.Add('TEST_FINISHED=true')
      $lines.Add(('PROCESS_EXIT_CODE={0}' -f $proc.ExitCode))
    }
  } catch {
    $lines.Add('TEST_EXECUTED=false')
    $lines.Add(('REASON=START_FAILED {0}' -f $_.Exception.GetType().Name))
  } finally {
    $env:PYTHONDONTWRITEBYTECODE = $oldFlag
  }
  foreach ($f in @($outPath,$errPath)) {
    if (Test-Path -LiteralPath $f) {
      $raw = Get-Content -LiteralPath $f -ErrorAction SilentlyContinue
      $selected = @($raw | Where-Object { $_ -match '(?i)PASS|FAIL|ERROR|SHA256|BIT_EQUAL|BITIDENT|WIRE_BITS|WIRE_BYTES|RESTOR|TRANSMITT|ORIGINAL_BYTES|BLOCKED' } | Select-Object -First 45)
      $lines.Add(('LOG_LINES_RELEVANT={0}' -f $selected.Count))
      foreach ($line in $selected) {
        $clean = ([string]$line) -replace '(?i)(token|secret|password|api.key)\s*[=:]\s*\S+','$1=[REDACTED]'
        $lines.Add(('RESULT={0}' -f $clean.Substring(0,[Math]::Min(230,$clean.Length))))
      }
    }
  }
  $lines.Add('NOTE=PROCESS_RESULT_ONLY; NOT_AN_INDEPENDENT_9BIT_END_TO_END_PROOF')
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
    if ($title -notin @('RHODIUM: FIND-TEST','RHODIUM: STATUS','RHODIUM: BOSS-PREFLIGHT','RHODIUM: BOSS-TEST')) { continue }
    $number = [int]$issue.number
    $report = switch ($title) {
      'RHODIUM: FIND-TEST' { Get-Inventory }
      'RHODIUM: STATUS' { Get-StatusReport }
      'RHODIUM: BOSS-PREFLIGHT' { Get-BossInspection }
      'RHODIUM: BOSS-TEST' { Invoke-ExistingBossTest }
    }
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
