# Windows PowerShell driver (Podman Desktop / podman machine on WSL2). Verified on a real Windows 11 PC on 2026-11-15.
# Labels are read via JSON: Windows PowerShell 5.1 strips the double quotes in a Go-template --format argument.
# Usage: .\deploy\riskscope.ps1 build|up|smoke|demo|restart-test|creds|down|purge|srchash
param([Parameter(Mandatory=$true)][string]$Action)
$ErrorActionPreference = 'Stop'
Set-Location (Join-Path $PSScriptRoot '..')
function Pod { podman @args; if ($LASTEXITCODE -ne 0) { throw "podman $($args -join ' ') failed (exit $LASTEXITCODE)" } }
function PodQuiet { podman @args 2>$null; return $LASTEXITCODE }
$Name  = if ($env:RS_NAME) { $env:RS_NAME } else { 'riskscope-portable' }
$Vol   = if ($env:RS_VOLUME) { $env:RS_VOLUME } else { 'riskscope_portable_data' }
$Port  = if ($env:RS_PORT) { $env:RS_PORT } else { '8100' }
$Image = if ($env:RS_IMAGE) { $env:RS_IMAGE } else { 'localhost/riskscope-portable:1.0' }
$Url   = if ($env:OLLAMA_URL) { $env:OLLAMA_URL } else { 'http://host.containers.internal:11434' }
$Model = if ($env:OLLAMA_MODEL) { $env:OLLAMA_MODEL } else { 'qwen3:8b' }
$To    = if ($env:OLLAMA_REPLY_TIMEOUT_SECONDS) { $env:OLLAMA_REPLY_TIMEOUT_SECONDS } else { '120' }
# package A35: these four default to on (matching every real-machine evaluation
# this build was validated with, see ai_progress/FINAL/U1_SERIES_CANDIDATE.md) --
# set e.g. $env:RS_ADVICE_VERIFY = '0' before calling this script to turn one back off.
$AdviceVerify  = if ($env:RS_ADVICE_VERIFY)  { $env:RS_ADVICE_VERIFY }  else { '1' }
$UnitReference = if ($env:RS_UNIT_REFERENCE) { $env:RS_UNIT_REFERENCE } else { '1' }
$SingleVerdict = if ($env:RS_SINGLE_VERDICT) { $env:RS_SINGLE_VERDICT } else { '1' }
$VerdictCheck  = if ($env:RS_VERDICT_CHECK)  { $env:RS_VERDICT_CHECK }  else { '1' }
$VerdictVote   = if ($env:RS_VERDICT_VOTE)   { $env:RS_VERDICT_VOTE }   else { '1' }
$ArithCheck    = if ($env:RS_ARITH_CHECK)    { $env:RS_ARITH_CHECK }    else { '1' }
$AdviceNote    = if ($env:RS_ADVICE_NOTE)    { $env:RS_ADVICE_NOTE }    else { '0' }
if ($Name -notmatch '^riskscope-portable[a-z0-9_.-]*$') { throw 'REFUSED: container name must match riskscope-portable*' }
if ($Vol -notmatch '^riskscope_portable[a-z0-9_.-]*$') { throw 'REFUSED: volume name must match riskscope_portable*' }
if ($Image -notmatch '^localhost/riskscope-portable:[A-Za-z0-9_.-]+$') { throw 'REFUSED: image must be localhost/riskscope-portable:<tag>' }
if ($Port -notmatch '^\d+$' -or [int]$Port -lt 1024 -or [int]$Port -gt 65535 -or $Port -eq '8000') { throw 'REFUSED: port must be 1024-65535 and not 8000' }
$Label = 'io.riskscope.portable=1'
function Owned($kind, $n) {
  if ($kind -eq 'container') { if ((PodQuiet container exists $n) -ne 0) { return $true }; $v = (podman container inspect $n | ConvertFrom-Json)[0].Config.Labels.'io.riskscope.portable' }
  else { if ((PodQuiet volume exists $n) -ne 0) { return $true }; $v = (podman volume inspect $n | ConvertFrom-Json)[0].Labels.'io.riskscope.portable' }
  return ($v -eq '1')
}
function RequireOwned { if (-not (Owned 'container' $Name)) { throw "REFUSED: container $Name not owned by this kit" }
                        if (-not (Owned 'volume' $Vol)) { throw "REFUSED: volume $Vol not owned by this kit" } }
$SnapPy = "import hashlib,sqlite3;c=open('/app/runtime/demo_credentials.json','rb').read();db=sqlite3.connect('/app/runtime/agent.sqlite3');ids=','.join(sorted(r[0] for r in db.execute('select id from analyses')));print(hashlib.sha256(c).hexdigest(),hashlib.sha256(ids.encode()).hexdigest())"
# Fingerprint of what is baked into the image; start_riskscope_windows.ps1 compares it with the
# container's image label so an updated checkout is rebuilt instead of reusing an older container.
function SrcHash {
  $root = (Get-Location).Path
  $files = @()
  foreach ($d in 'app','scripts','data') { if (Test-Path $d) { $files += @(Get-ChildItem $d -Recurse -File | Where-Object { $_.FullName -notmatch '__pycache__' -and $_.Extension -ne '.pyc' -and $_.Name -ne '.DS_Store' }) } }
  foreach ($f in 'Containerfile','requirements.txt') { if (Test-Path $f) { $files += @(Get-Item $f) } }
  $lines = @($files | ForEach-Object { $_.FullName.Substring($root.Length + 1).Replace('\','/') + ' ' + (Get-FileHash -LiteralPath $_.FullName -Algorithm SHA256).Hash } | Sort-Object)
  $sha = [System.Security.Cryptography.SHA256]::Create()
  $digest = $sha.ComputeHash([System.Text.Encoding]::UTF8.GetBytes(($lines -join "`n")))
  return ([BitConverter]::ToString($digest) -replace '-','').Substring(0,16).ToLower()
}
switch ($Action) {
 'srchash' { SrcHash }
 'build' { $src = "io.riskscope.source=$(SrcHash)"; if ($env:RS_PLATFORM) { Pod build --platform $env:RS_PLATFORM --label $src -t $Image -f Containerfile . } else { Pod build --label $src -t $Image -f Containerfile . } }
 'up' { RequireOwned
   if ((PodQuiet volume exists $Vol) -ne 0) { Pod volume create --label $Label $Vol | Out-Null }
   if ((PodQuiet container exists $Name) -eq 0) { Pod rm -f $Name | Out-Null }
   # On podman machine (WSL2) 'host-gateway' resolves to the VM itself, not Windows; use the VM's default gateway (= the Windows host).
   $HostGw = 'host-gateway'
   $route = try { podman machine ssh 'ip route show default' 2>$null } catch { '' }
   $m = [regex]::Match("$route", 'via (\d+\.\d+\.\d+\.\d+)')
   if ($m.Success) { $HostGw = $m.Groups[1].Value }
   Pod run -d --name $Name --label $Label --restart=unless-stopped -p "127.0.0.1:${Port}:8000" "--add-host=host.containers.internal:$HostGw" -v "${Vol}:/app/runtime" -e "OLLAMA_URL=$Url" -e "OLLAMA_MODEL=$Model" -e "OLLAMA_REPLY_TIMEOUT_SECONDS=$To" -e "RS_ADVICE_VERIFY=$AdviceVerify" -e "RS_UNIT_REFERENCE=$UnitReference" -e "RS_SINGLE_VERDICT=$SingleVerdict" -e "RS_VERDICT_CHECK=$VerdictCheck" -e "RS_VERDICT_VOTE=$VerdictVote" -e "RS_ARITH_CHECK=$ArithCheck" -e "RS_ADVICE_NOTE=$AdviceNote" $Image | Out-Null
   $ok = $false
   for ($i=0; $i -lt 30; $i++) { try { (Invoke-WebRequest "http://127.0.0.1:$Port/health" -UseBasicParsing).Content; $ok = $true; break } catch { Start-Sleep 2 } }
   if (-not $ok) { podman logs $Name; throw 'health check failed' } }
 'demo' { RequireOwned; Pod exec $Name python scripts/demo_scenarios.py }
 'smoke' { RequireOwned; Pod exec $Name python scripts/portable_smoke.py }
 'restart-test' { RequireOwned
   # smoke's own non-zero exit (e.g. M7 legitimately rejecting one non-deterministic LLM
   # reply) must not abort this check before persistence is verified -- capture rc, don't throw.
   podman exec $Name python scripts/portable_smoke.py; $rc1 = $LASTEXITCODE
   $before = podman exec $Name python -c $SnapPy; if ($LASTEXITCODE -ne 0) { throw 'snapshot failed' }
   Pod restart $Name | Out-Null; Start-Sleep 8
   $after = podman exec $Name python -c $SnapPy; if ($LASTEXITCODE -ne 0) { throw 'snapshot failed' }
   if ($before -ne $after) { throw 'PERSISTENCE FAIL: credentials/analysis records changed across restart' }
   'PERSISTENCE OK: credentials hash and saved analysis records identical after restart'
   podman exec $Name python scripts/portable_smoke.py; $rc2 = $LASTEXITCODE
   if ($rc1 -ne 0 -or $rc2 -ne 0) { throw "restart-test: persistence ok but smoke rc=$rc1/$rc2 (see RESULT lines above)" } }
 'creds' { RequireOwned; Pod exec $Name cat /app/runtime/demo_credentials.json }
 'down' { RequireOwned; if ((PodQuiet container exists $Name) -eq 0) { Pod rm -f $Name } }
 'purge' { RequireOwned
   if ((PodQuiet container exists $Name) -eq 0) { Pod rm -f $Name | Out-Null }
   if ((PodQuiet volume exists $Vol) -eq 0) { Pod volume rm $Vol } }
 default { throw 'usage: riskscope.ps1 build|up|smoke|demo|restart-test|creds|down|purge|srchash' }
}
