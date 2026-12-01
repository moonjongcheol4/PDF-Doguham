@echo off
chcp 65001 > nul
cd /d "%~dp0"
if exist .venv\Scripts\python.exe (
  .venv\Scripts\python.exe app.py
) else (
  echo 먼저 build.bat 을 한 번 실행해 주세요.
  pause
)
