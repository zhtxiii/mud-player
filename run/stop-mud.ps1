# stop-mud.ps1 - Windows equivalent of MUD-ES2/bin/stopmud

$ErrorActionPreference = 'Stop'
$pidFile = Join-Path $PSScriptRoot 'mudos.pid'

if (-not (Test-Path $pidFile)) {
    Write-Host 'mudos.pid not found; MUD does not appear to be running.'
    exit 0
}
$procId = Get-Content $pidFile
$proc = Get-Process -Id $procId -ErrorAction SilentlyContinue
if ($proc -and $proc.ProcessName -like 'driver*') {
    Stop-Process -Id $procId -Force
    Write-Host "MUD stopped (pid $procId)."
} else {
    Write-Host "pid $procId is not a running driver."
}
Remove-Item $pidFile -Force
