@echo off
setlocal
cd /d "%~dp0"
where py >nul 2>nul
if errorlevel 1 (
  python -B "%~dp0alpha_backup_check.py"
) else (
  py -3 -B "%~dp0alpha_backup_check.py"
)
set "TLC_RC=%ERRORLEVEL%"
if not "%TLC_RC%"=="0" echo Sauvegarde non confirmee. Conservez tous les fichiers.
pause
exit /b %TLC_RC%
