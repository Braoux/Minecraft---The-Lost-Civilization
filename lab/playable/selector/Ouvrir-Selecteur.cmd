@echo off
setlocal
cd /d "%~dp0"
py -3 -I -B "%~dp0selector.py"
if errorlevel 1 echo Consultez README.md si le selecteur ne s ouvre pas.
pause
