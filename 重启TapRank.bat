@echo off
title TapRank Restart
cd /d "%~dp0"
echo Stopping old process...
taskkill /F /IM python.exe /T >nul 2>&1
timeout /t 2 /nobreak >nul
echo Starting TapRank...
"C:\Users\jzq20\AppData\Local\Programs\Python\Python313\python.exe" serve.py
pause