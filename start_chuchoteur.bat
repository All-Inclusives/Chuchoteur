@echo off
cd /d "%~dp0"
echo Demarrage du Chuchoteur (mode console, pour diagnostic)...
".venv\Scripts\python.exe" run.py
echo.
echo Le Chuchoteur s'est arrete.
pause
