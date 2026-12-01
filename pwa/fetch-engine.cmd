@echo off
REM Lance le telechargement du moteur sans dependre de la politique d'execution
REM du poste (le script n'est pas signe numeriquement).
cd /d "%~dp0"
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0fetch-engine.ps1"
echo.
pause
