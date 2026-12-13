# start-bot.ps1 - launch the player bot under its watchdog as a detached process.
# The bot is an ordinary telnet client of the local MUD (127.0.0.1:4000).
$ErrorActionPreference = 'Stop'
$botDir = Join-Path (Split-Path -Parent $PSScriptRoot) 'bot'
$pidFile = Join-Path $PSScriptRoot 'bot.pid'
if (Test-Path $pidFile) {
    $old = Get-Content $pidFile -ErrorAction SilentlyContinue
    if ($old -and (Get-Process -Id $old -ErrorAction SilentlyContinue)) { Write-Host "bot already running (pid $old)"; exit 0 }
    Remove-Item $pidFile -Force
}
Remove-Item (Join-Path $botDir 'STOP') -Force -ErrorAction SilentlyContinue
$py = (Get-Command python).Source
$p = Start-Process -FilePath $py -ArgumentList '-I', 'keepbot.py' `
    -WorkingDirectory $botDir -WindowStyle Hidden -PassThru `
    -RedirectStandardOutput (Join-Path $botDir 'logs\keepbot.out.log') `
    -RedirectStandardError (Join-Path $botDir 'logs\keepbot.err.log')
Set-Content -Path $pidFile -Value $p.Id
Write-Host "bot watchdog started (pid $($p.Id))"
