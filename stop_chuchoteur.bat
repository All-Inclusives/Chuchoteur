@echo off
echo Arret du Chuchoteur...
powershell -NoProfile -Command "Get-CimInstance Win32_Process -Filter \"Name='python.exe' or Name='pythonw.exe'\" | Where-Object { $_.CommandLine -like '*run.py*' } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force }"
taskkill /IM pocket-tts.exe /F >nul 2>&1
echo Termine.
timeout /t 2 >nul
