@echo off
chcp 65001 >nul
title iPad-Bedienfeld
cd /d "%~dp0"

where py >nul 2>nul
if %errorlevel%==0 (
    py server.py
    goto ende
)

python --version >nul 2>nul
if %errorlevel%==0 (
    python server.py
    goto ende
)

echo Python ist nicht installiert.
echo Installieren mit diesem Befehl in PowerShell:
echo     winget install Python.Python.3.12
echo Danach start.bat nochmal starten.

:ende
pause
