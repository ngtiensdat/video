@echo off
chcp 65001 >nul
echo ======================================================
echo    THREADS TIKTOK VIDEO STUDIO LOCAL WEB APP
echo    Dang khoi dong server tai http://localhost:8000 ...
echo ======================================================
start http://localhost:8000
python server.py
pause
