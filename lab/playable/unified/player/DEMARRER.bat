@echo off
setlocal
cd /d "%~dp0" || exit /b 2
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0Demarrer.ps1"
set "TLC_EXIT=%ERRORLEVEL%"
pause
exit /b %TLC_EXIT%
