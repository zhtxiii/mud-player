# start-long.ps1 - launch the supervisor of the long training (bot\tx_keep.py) as a detached
# process, so that it survives the end of the agent session.  The training bot is an
# ordinary telnet client of the local MUD (127.0.0.1:4000).  Stop it with a STOP file
# (bot\logs\xingchen\STOP) or run\stop-long.ps1.  Starting it removes the STOP file - so
# a supervisor that is still shutting down because of that file is waited for first.
$ErrorActionPreference = 'Stop'
$botDir = Join-Path (Split-Path -Parent $PSScriptRoot) 'bot'
$pidFile = Join-Path $PSScriptRoot 'long.pid'
$stopFile = Join-Path $botDir 'logs\xingchen\STOP'
$deadline = (Get-Date).AddSeconds(60)
while ((Get-Date) -lt $deadline) {
    $keep = Get-CimInstance Win32_Process -Filter "Name='python.exe'" | Where-Object { $_.CommandLine -match 'tx_keep\.py' }
    if (-not $keep) { break }
    if (-not (Test-Path $stopFile)) { Write-Host "long run already running (pid $($keep.ProcessId -join ','))"; exit 0 }
    Start-Sleep -Seconds 2            # it is shutting down because of the STOP file
}
$keep = Get-CimInstance Win32_Process -Filter "Name='python.exe'" | Where-Object { $_.CommandLine -match 'tx_keep\.py' }
if ($keep) { Write-Host "long run still shutting down (pid $($keep.ProcessId -join ',')); try again"; exit 1 }
Remove-Item $pidFile -Force -ErrorAction SilentlyContinue
Remove-Item $stopFile -Force -ErrorAction SilentlyContinue
$py = (Get-Command python).Source
$p = Start-Process -FilePath $py -ArgumentList '-X', 'utf8', 'tx_keep.py' `
    -WorkingDirectory $botDir -WindowStyle Hidden -PassThru `
    -RedirectStandardOutput (Join-Path $botDir 'logs\xingchen\keep.out.log') `
    -RedirectStandardError (Join-Path $botDir 'logs\xingchen\keep.err.log')
Set-Content -Path $pidFile -Value $p.Id
Write-Host "long training supervisor started (pid $($p.Id))"
