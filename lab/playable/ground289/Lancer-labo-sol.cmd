@echo off
setlocal
cd /d "%~dp0"
where py >nul 2>nul
if errorlevel 1 (
  echo Python 3.12+ requis.
  pause
  exit /b 2
)
py -3 -B "%~dp0ground-launch.py" start
set "rc=%ERRORLEVEL%"
pause
exit /b %rc%
