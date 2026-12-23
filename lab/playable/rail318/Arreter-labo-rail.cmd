@echo off
setlocal
cd /d "%~dp0"
where py >nul 2>nul
if errorlevel 1 (
  python "%~dp0rail-launch.py" stop
) else (
  py -3 "%~dp0rail-launch.py" stop
)
if errorlevel 1 echo Operation non confirmee. Consultez le guide du laboratoire rail.
pause
