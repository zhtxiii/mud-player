# stop-bot.ps1 - ask the bot to stop (it saves and disconnects cleanly), then stop the watchdog.
$ErrorActionPreference = 'Stop'
$botDir = Join-Path (Split-Path -Parent $PSScriptRoot) 'bot'
New-Item -ItemType File -Path (Join-Path $botDir 'STOP') -Force | Out-Null
$deadline = (Get-Date).AddSeconds(40)
while ((Get-Date) -lt $deadline) {
    $procs = Get-CimInstance Win32_Process -Filter "Name='python.exe'" |
        Where-Object { $_.CommandLine -match 'keepbot\.py|bot[0-9]\.py' }
    if (-not $procs) { break }
    Start-Sleep -Seconds 2
}
Get-CimInstance Win32_Process -Filter "Name='python.exe'" |
    Where-Object { $_.CommandLine -match 'keepbot\.py|bot[0-9]\.py' } |
    ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }
Remove-Item (Join-Path $PSScriptRoot 'bot.pid') -Force -ErrorAction SilentlyContinue
Write-Host 'bot stopped'
