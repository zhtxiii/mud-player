# start-mud.ps1 - Windows equivalent of MUD-ES2/bin/startmud
#
# Generates a FluffOS runtime config from the repo's bin/config.ES2.in
# (same substitution startmud does) and launches the Windows driver as a
# detached process listening on 127.0.0.1:4000.
#
# Nothing inside the MUD-ES2 repository is modified by this script.

param(
    [string]$Repo = (Split-Path -Parent $PSScriptRoot | Join-Path -ChildPath 'MUD-ES2'),
    [string]$Driver = (Split-Path -Parent $PSScriptRoot | Join-Path -ChildPath '_downloads\fluffos-2026.1101\extracted\driver.exe')
)

$ErrorActionPreference = 'Stop'

$repoPath = (Resolve-Path $Repo).Path -replace '\\', '/'
$driverPath = (Resolve-Path $Driver).Path
$pidFile = Join-Path $PSScriptRoot 'mudos.pid'
$outLog = Join-Path $PSScriptRoot 'driver.out.log'
$errLog = Join-Path $PSScriptRoot 'driver.err.log'
New-Item -ItemType Directory -Force -Path (Join-Path $PSScriptRoot 'log') | Out-Null

if (Test-Path $pidFile) {
    $old = Get-Content $pidFile -ErrorAction SilentlyContinue
    if ($old -and (Get-Process -Id $old -ErrorAction SilentlyContinue)) {
        Write-Host "MUD already running (pid $old)."
        exit 0
    }
    Remove-Item $pidFile -Force
}

$template = Join-Path $repoPath 'bin\config.ES2.in'
$config = Join-Path $PSScriptRoot 'config.win'
# Same substitution as bin/startmud: __ROOT__ -> repository root
$cfg = Get-Content -Raw -Encoding UTF8 $template
$cfg = $cfg -replace '__ROOT__', $repoPath
[IO.File]::WriteAllText($config, $cfg, (New-Object Text.UTF8Encoding($false)))

$p = Start-Process -FilePath $driverPath `
    -ArgumentList "`"$config`"" `
    -WorkingDirectory $PSScriptRoot `
    -RedirectStandardOutput $outLog -RedirectStandardError $errLog `
    -WindowStyle Hidden -PassThru
Set-Content -Path $pidFile -Value $p.Id
Write-Host "MUD started (pid $($p.Id)), telnet port 4000. Log: $outLog"
