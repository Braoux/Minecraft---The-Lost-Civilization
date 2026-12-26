@echo off
setlocal
cd /d "%~dp0"
where py >nul 2>nul
if errorlevel 1 (
  python -B pack\build_graphics.py
) else (
  py -3 -B pack\build_graphics.py
)
if errorlevel 1 (
  echo Generation refusee. Aucun fichier du serveur ni sauvegarde n'a ete modifie.
  pause
  exit /b 1
)
echo.
echo Importer un NOUVEAU profil Prism depuis le dossier dist.
echo Fluide = optimisation ; Immersion = nature et animations ; Horizon = nuages enrichis.
echo Les trois profils sont des candidats sans shader. Ne pas remplacer une instance existante.
pause
