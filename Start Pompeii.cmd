@echo off
setlocal
cd /d "%~dp0pompeii" || exit /b 1
title Ludus v2 Development - Pompeii AD 70
if exist "%LOCALAPPDATA%\Python\pythoncore-3.14-64\python.exe" (
  "%LOCALAPPDATA%\Python\pythoncore-3.14-64\python.exe" -B -X utf8 serve.py %*
) else (
  py -3 -B -X utf8 serve.py %*
)
if errorlevel 1 (
  echo Read the message above. See the Pompeii guide inside the pompeii folder.
  pause
  exit /b 1
)
