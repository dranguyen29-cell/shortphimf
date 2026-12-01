@echo off
title Automation Test Minigame - Combo 3 User (x1, x5, x10)
echo ================================================================
echo   CHAY AUTOMATION TEST COMBO 3 USER (x1, x5, x10)
echo   Tu dong tao 3 user moi, test lan luot 3 muc cuoc va tong hop
echo   so tien thang/thua trong ngay vao Google Sheet va Excel!
echo ================================================================
echo.
set /p SPINS="Nhap so luot quay moi user (vd: 500, 200, 100) [Mac dinh: 500]: "
if "%SPINS%"=="" set SPINS=500
echo.
echo Dang khoi dong kiem thu combo 3 user (x1, x5, x10), moi user %SPINS% luot quay...
cd /d "%~dp0"
python minigame_tester.py --bets 1,5,10 --spins %SPINS%
echo.
echo ================================================================
echo Da hoan tat! Nhan phim bat ky de thoat...
echo ================================================================
pause >nul

