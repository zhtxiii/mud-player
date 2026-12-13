# stop-long.ps1 - ask the long training to stop (its STOP file lets the scheduler finish
# cleanly and stops the supervisor), then wait for the processes to end.
$ErrorActionPreference = 'Stop'
$botDir = Join-Path (Split-Path -Parent $PSScriptRoot) 'bot'
$pidFile = Join-Path $PSScriptRoot 'long.pid'
New-Item -ItemType File -Path (Join-Path $botDir 'logs\xingchen\STOP') -Force | Out-Null
$deadline = (Get-Date).AddSeconds(90)
while ((Get-Date) -lt $deadline) {
    $procs = Get-CimInstance Win32_Process -Filter "Name='python.exe'" | Where-Object { $_.CommandLine -match 'tx_keep\.py|tx_sched\.py' }
    if (-not $procs) { break }
    Start-Sleep -Seconds 3
}
Remove-Item $pidFile -Force -ErrorAction SilentlyContinue
Write-Host 'long training stopped'
