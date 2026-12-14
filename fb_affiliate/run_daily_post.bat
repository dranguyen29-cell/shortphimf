@echo off
chcp 65001 >nul
cd /d "%~dp0.."
python fb_affiliate\fb_autoposter.py --post-due --max-posts 1
