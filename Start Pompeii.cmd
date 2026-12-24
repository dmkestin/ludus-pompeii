@echo off
setlocal
cd /d "%~dp0" || exit /b 1
title Ludus - Pompeii AD 70
where uv >nul 2>&1
if errorlevel 1 (
  echo uv is required. Install it from https://docs.astral.sh/uv/getting-started/installation/
  pause
  exit /b 1
)
uv run --locked python -B -X utf8 pompeii/serve.py %*
if errorlevel 1 (
  echo Read the message above. See the Pompeii guide inside the pompeii folder.
  pause
  exit /b 1
)
