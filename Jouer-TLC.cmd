@echo off
setlocal
cd /d "%~dp0"
where py >nul 2>nul
if errorlevel 1 (
  python launch\play.py start
) else (
  py -3 launch\play.py start
)
set "TLC_EXIT=%errorlevel%"
if not "%TLC_EXIT%"=="0" echo TLC non confirme. Conservez les fichiers et consultez le README.
pause
exit /b %TLC_EXIT%
