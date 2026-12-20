@echo off
chcp 65001 >nul
title iPad-Bedienfeld einrichten
cd /d "%~dp0"
py einrichten.py
echo.
pause
