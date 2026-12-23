@echo off
cd /d "%~dp0"
.venv\Scripts\python.exe fog.py --status
pause
