@echo off
setlocal EnableExtensions DisableDelayedExpansion
set "ERRORLEVEL="
cd /d "%~dp0" || goto :missing
if not exist "%~dp0launch\play.py" goto :missing
where.exe py.exe >nul 2>nul
if errorlevel 1 (
  where.exe python.exe >nul 2>nul
  if errorlevel 1 goto :missing
  python.exe -B "%~dp0launch\play.py" prepare
) else (
  py.exe -3 -B "%~dp0launch\play.py" prepare
)
set "TLC_EXIT=%ERRORLEVEL%"
goto :finish
:missing
echo TLC : dossier du clone ou Python introuvable.
set "TLC_EXIT=2"
:finish
if not "%TLC_EXIT%"=="0" echo Preparation non confirmee. Conservez les fichiers et consultez le README.
pause
exit /b %TLC_EXIT%
