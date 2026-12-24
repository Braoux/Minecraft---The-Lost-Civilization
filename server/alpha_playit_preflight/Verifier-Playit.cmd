@echo off
setlocal
cd /d "%~dp0"
where py >nul 2>nul
if errorlevel 1 (
  python "%~dp0Verifier-Playit.py"
) else (
  py -3 "%~dp0Verifier-Playit.py"
)
set "TLC_RC=%ERRORLEVEL%"
if not "%TLC_RC%"=="0" echo Preflight non confirme. Ne configurez pas le tunnel.
pause
exit /b %TLC_RC%
