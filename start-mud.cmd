@echo off
rem Start the local MUD server if it is not running yet, then wait until it accepts logins.
rem Double-click this file (or run it from any directory).  To play, run play.cmd afterwards.
rem (Windows forbids running .ps1 files directly under the default execution policy,
rem  so both steps go through PowerShell with the policy bypassed for this process only.)
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0run\start-mud.ps1"
powershell -NoProfile -ExecutionPolicy Bypass -Command "$t=0; while(-not (Get-NetTCPConnection -LocalPort 4000 -State Listen -ErrorAction SilentlyContinue) -and $t -lt 120){ Start-Sleep -Milliseconds 500; $t++ }; if(Get-NetTCPConnection -LocalPort 4000 -State Listen -ErrorAction SilentlyContinue){ 'MUD server is ready on 127.0.0.1:4000 (about {0:n0} seconds).' -f ($t/2) } else { 'The MUD server did not open port 4000 in time. See run\driver.err.log and run\driver.out.log.' }"
pause
