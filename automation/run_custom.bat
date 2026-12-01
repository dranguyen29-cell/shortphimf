@echo off
title Automation Test Minigame - Tuy Chon
echo ================================================================
echo             CHAY AUTOMATION TEST MINIGAME - TUY CHON
echo ================================================================
set /p COUNT="Nhap so luong user muon test lien tiep [Mac dinh: 1]: "
if "%COUNT%"=="" set COUNT=1
set /p BET="Nhap muc cuoc (1, 5 hoac 10) [Mac dinh: 1]: "
if "%BET%"=="" set BET=1
set /p SPINS="Nhap so luot quay moi user (vd: 100, 200, 500) [Mac dinh: 500]: "
if "%SPINS%"=="" set SPINS=500
echo.
echo Dang khoi dong kiem thu %COUNT% user, cuoc x%BET%, %SPINS% luot quay/user...
cd /d "%~dp0"
python minigame_tester.py --count %COUNT% --bet %BET% --spins %SPINS%
echo.
echo ================================================================
echo Da hoan tat! Nhan phim bat ky de thoat...
echo ================================================================
pause >nul
