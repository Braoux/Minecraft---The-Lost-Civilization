@echo off
setlocal
cd /d "%~dp0"
where py >nul 2>nul
if errorlevel 1 (
  where python >nul 2>nul
  if errorlevel 1 (echo Python 3 est requis. & pause & exit /b 2)
  python ground-launch.py start
  if errorlevel 1 (pause & exit /b 2)
  python ground-reset-watch.py --watch-one-reset
) else (
  py -3 ground-launch.py start
  if errorlevel 1 (pause & exit /b 2)
  py -3 ground-reset-watch.py --watch-one-reset
)
set RESULT=%ERRORLEVEL%
pause
exit /b %RESULT%
