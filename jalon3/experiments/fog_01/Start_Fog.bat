@echo off
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe python -m venv .venv
if not exist .venv\Scripts\python.exe goto end
.venv\Scripts\python.exe -m pip install -r requirements.txt || goto end
.venv\Scripts\python.exe test_fog.py || goto end
.venv\Scripts\python.exe fog.py
:end
pause
