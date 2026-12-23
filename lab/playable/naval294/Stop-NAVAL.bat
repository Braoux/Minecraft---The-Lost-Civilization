@echo off
setlocal
cd /d "%~dp0"
py -3 "%~dp0naval294-launch.py" stop
if errorlevel 1 echo Arret non confirme. Consultez README.md.
pause
