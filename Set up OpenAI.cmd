@echo off
setlocal
cd /d "%~dp0pompeii" || exit /b 1
title Ludus v3 - Set up OpenAI
if exist "%LOCALAPPDATA%\Python\pythoncore-3.14-64\python.exe" (
  "%LOCALAPPDATA%\Python\pythoncore-3.14-64\python.exe" -B -X utf8 cloud_key.py
) else (
  py -3 -B -X utf8 cloud_key.py
)
pause