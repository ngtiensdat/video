@echo off
chcp 65001 >nul
title Threads TikTok Video Studio Pro - Local Server
echo ================================================================
echo   🎬 THREADS TIKTOK VIDEO STUDIO PRO — KHỞI CHẠY MÁY CHỦ LOCAL
echo ================================================================
echo.
echo [1/2] Đang kiểm tra trạng thái máy chủ...
curl -s http://127.0.0.1:8000/api/presets >nul 2>&1
if %errorlevel% equ 0 (
    echo ✅ Máy chủ đang chạy sẵn tại http://127.0.0.1:8000!
    echo [2/2] Đang tự động mở trình duyệt...
    start "" http://127.0.0.1:8000
    exit /b
)

echo [1/2] Đang khởi động máy chủ Web Local tại http://127.0.0.1:8000 ...
timeout /t 2 /nobreak >nul
start "" http://127.0.0.1:8000
cd /d "E:\VIDEO AI\studio-web"
python server.py
pause
