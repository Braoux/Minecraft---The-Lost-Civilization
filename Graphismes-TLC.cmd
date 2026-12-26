@echo off
setlocal
cd /d "%~dp0"
where py >nul 2>nul
if errorlevel 1 (
  python -B pack\build_graphics_r2.py
) else (
  py -3 -B pack\build_graphics_r2.py
)
if errorlevel 1 (
  echo Generation refusee. Aucun fichier du serveur ni sauvegarde n'a ete modifie.
  pause
  exit /b 1
)
echo.
echo Importer un NOUVEAU profil Prism depuis le dossier dist.
echo Fluide = repli ; Immersion = GTX 1660 Ti ; Qualite = RTX 4060 ; Panorama = LOD experimental.
echo Candidats sans shader, a tester. Ne pas remplacer une instance existante.
pause
