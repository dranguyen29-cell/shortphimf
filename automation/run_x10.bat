@echo off
title Automation Test Minigame - Muc Cuoc x10
echo ===================================================
echo   CHAY AUTOMATION TEST MINIGAME - MUC CUOC x10
echo ===================================================
echo Dang khoi dong kiem thu tu dong...
cd /d "%~dp0"
python minigame_tester.py --bet 10 --spins 500
echo.
echo ===================================================
echo Da hoan tat! Nhan phim bat ky de thoat...
echo ===================================================
pause >nul

