@echo off
setlocal
cd /d "%~dp0"
py -3 "%~dp0naval294-launch.py" start
if errorlevel 1 echo Demarrage non confirme. Consultez README.md.
pause
