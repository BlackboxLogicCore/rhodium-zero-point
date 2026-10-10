# Rhodium Germany: read-only C/D fullscan; protects credentials; NO deletion.
param([string]$OutputRoot='C:\Rhodium-Germany\BEST-EVIDENCE-REGISTER\INVENTUR-20261010',
      [int64]$MaxHashBytes=268435456)
$ErrorActionPreference='Stop'
$OutputRoot=[IO.Path]::GetFullPath($OutputRoot)
[IO.Directory]::CreateDirectory($OutputRoot)|Out-Null
$inventory=Join-Path $OutputRoot 'DATEI_INVENTUR.csv'
$duplicates=Join-Path $OutputRoot 'SHA256_DUBLETTEN_NUR_PRUEFUNG.csv'
$summaryPath=Join-Path $OutputRoot 'STATUS.json'
$encoding=New-Object Text.UTF8Encoding($true)
$writer=New-Object IO.StreamWriter($inventory,$false,$encoding)
$writer.WriteLine('"Pfad","Bytes","GeaendertUTC","Kategorie","SHA256","Pruefstatus"')
function Csv([object]$v){if($null -eq $v){return '""'};return ('"'+([string]$v).Replace('"','""')+'"')}
function ExcludedDir([string]$p){
  if($p.StartsWith($OutputRoot,[StringComparison]::OrdinalIgnoreCase)){return $true}
  return ($p -match '(?i)\\(Windows|Program Files|Program Files \(x86\)|ProgramData|AppData|\$Recycle\.Bin|System Volume Information|\.git|node_modules|\.venv|venv|\.cache|npm-cache|__pycache__|\.ssh|\.aws|\.kube|\.config|\.gnupg|\.gradle|\.m2|\.npm|\.nuget|Temporary Internet Files)(\\|$)')
}
function Sensitive([string]$name){
 return ($name -match '(?i)(token|api[-_ ]?key|credential|secret|password|passwort|private[-_ ]?key|recovery[-_ ]?key|seed[-_ ]?phrase|oauth|\.pem$|\.pfx$|\.key$|\.kdbx$|\.env($|\.)|id_rsa|id_ed25519|kaggle\.json|cable[-_ ]?token|kabel[-_ ]?token)')
}
function Classify([string]$p,[string]$name){
 if($p -match '(?i)(Leilania|Leilani)'){return 'TOCHTER_PRIVAT'}
 if($name -match '(?i)(benchmark|evidence|proof|beweis|ergebnis|results?|roundtrip|restore|sha256|cold|warm|WAN|Hutter|P0|matrix|testlauf|test[-_ ]?report|telemetr|compress|kompress|verifiz|Metrica|EarthScope|Juno|sporttest)' -or $p -match '(?i)\\(BEST.EVIDENCE|BENCHMARKS?|EVIDENCE|PROOFS?|TESTS?|ERGEBNISSE|BEWEISE)(\\|-)'){return 'BEWEIS_KANDIDAT'}
 if($p -match '(?i)(Rhodium|Blackbox|BOXEN|Competition)'){return 'RHODIUM_INTERN_PRUEFEN'}
 if($p -match '(?i)\\Users\\[^\\]+\\(Desktop|Documents|Downloads|Bilder|Pictures|Videos)(\\|$)'){return 'PRIVAT_UNSORTIERT'}
 return 'SONSTIGES_PRUEFEN'
}
$stats=[ordered]@{start_utc=[DateTime]::UtcNow.ToString('o');roots=@();directories=0;files=0;sensitive_excluded=0;dirs_excluded=0;candidates=0;hashed=0;large_not_hashed=0;hash_errors=0;access_errors=0}
$groups=@{}
$todo=New-Object 'System.Collections.Generic.Stack[string]'
foreach($root in @('C:\','D:\')){if(Test-Path -LiteralPath $root -PathType Container){$todo.Push($root);$stats.roots+= $root}}
try{
 while($todo.Count -gt 0){
  $dir=$todo.Pop()
  if(ExcludedDir $dir){$stats.dirs_excluded++;continue}
  $stats.directories++
  try{$items=@(Get-ChildItem -LiteralPath $dir -Force -ErrorAction Stop)}catch{$stats.access_errors++;continue}
  foreach($f in $items){
   if($f.PSIsContainer){
    if(($f.Attributes -band [IO.FileAttributes]::ReparsePoint) -ne 0){continue}
    if(ExcludedDir $f.FullName){$stats.dirs_excluded++;continue}
    $todo.Push($f.FullName);continue
   }
   $stats.files++
   if(Sensitive $f.Name){$stats.sensitive_excluded++;continue}
   $class=Classify $f.FullName $f.Name
   if($class -eq 'BEWEIS_KANDIDAT'){$stats.candidates++}
   $hash='';$state='NUR_METADATEN'
   if(($f.Attributes -band [IO.FileAttributes]::ReparsePoint) -ne 0){$state='REPARSEPOINT_UNBERUEHRT'}
   elseif([int64]$f.Length -gt $MaxHashBytes){$stats.large_not_hashed++;$state='ZU_GROSS_FUER_HASH_BUDGET'}
   else{
    try{
     $hash=(Get-FileHash -LiteralPath $f.FullName -Algorithm SHA256 -ErrorAction Stop).Hash
     $stats.hashed++;$state='SHA256_ERMITTELT_KEINE_LOESCHUNG'
     if(-not $groups.ContainsKey($hash)){$groups[$hash]=New-Object 'System.Collections.Generic.List[string]'}
     $groups[$hash].Add($f.FullName)
    }catch{$stats.hash_errors++;$state='HASH_NICHT_LESBAR'}
   }
   $writer.WriteLine(((Csv $f.FullName),(Csv $f.Length),(Csv $f.LastWriteTimeUtc.ToString('o')),(Csv $class),(Csv $hash),(Csv $state)) -join ',')
  }
 }
}finally{$writer.Flush();$writer.Dispose()}
$d=New-Object IO.StreamWriter($duplicates,$false,$encoding)
$d.WriteLine('"SHA256","Anzahl","Pfad","Vorschlag"')
$dupGroups=0;$third=0
try{
 foreach($hash in ($groups.Keys|Sort-Object)){
  $paths=@($groups[$hash]|Sort-Object)
  if($paths.Count -lt 2){continue}
  $dupGroups++
  for($i=0;$i -lt $paths.Count;$i++){
   $keep=if($i -lt 2){'BEHALTEN_BIS_EVIDENCE_GEKLAERT'}else{'AB_DRITTER_KOPIE_NUR_LOESCHVORSCHLAG'}
   if($i -ge 2){$third++}
   $d.WriteLine(((Csv $hash),(Csv $paths.Count),(Csv $paths[$i]),(Csv $keep)) -join ',')
  }
 }
}finally{$d.Flush();$d.Dispose()}
$stats['duplicate_hash_groups']=$dupGroups
$stats['third_copy_proposals_NOT_DELETED']=$third
$stats['end_utc']=[DateTime]::UtcNow.ToString('o')
$stats['status']='INVENTUR_NUR_LOKAL_KEINE_LOESCHUNG'
$stats['limitations']=@('System/cache/credential paths intentionally excluded','Unreadable files not analyzed',('Files over '+$MaxHashBytes+' bytes not hashed'),'No verified customer release')
$stats|ConvertTo-Json -Depth 4|Set-Content -LiteralPath $summaryPath -Encoding UTF8
Write-Output ('STATUS='+$summaryPath)
Write-Output ('INVENTUR='+$inventory)
Write-Output ('DUBLETTEN='+$duplicates)
Write-Output ('DRITTE_KOPIEN_NUR_VORSCHLAG='+$third)
