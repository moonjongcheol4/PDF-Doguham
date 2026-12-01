@echo off
chcp 65001 > nul
cd /d "%~dp0"
echo ==========================================
echo   PDF 도구함 - 실행 파일(.exe) 만들기
echo ==========================================
echo.
where py > nul 2>&1
if %errorlevel%==0 (set PY=py -3) else (set PY=python)
%PY% --version > nul 2>&1
if errorlevel 1 (
  echo [!] 파이썬이 설치되어 있지 않아요.
  echo     https://www.python.org/downloads/ 에서 설치한 뒤 다시 실행해 주세요.
  echo     설치할 때 "Add python.exe to PATH"에 꼭 체크하세요.
  pause
  exit /b 1
)
tasklist /fi "imagename eq PDF-Doguham.exe" 2>nul | find /i "PDF-Doguham.exe" > nul
if not errorlevel 1 (
  echo [!] PDF 도구함이 켜져 있어요. 프로그램을 끈 뒤 다시 실행해 주세요.
  pause
  exit /b 1
)
rem 작업용 공간(.venv)이 없거나, 폴더를 옮겨서 고장 났으면 새로 만듦
set VPY=.venv\Scripts\python.exe
if exist "%VPY%" (
  "%VPY%" -c "import sys" > nul 2>&1
  if errorlevel 1 rmdir /s /q .venv
)
if not exist "%VPY%" (
  echo [1/3] 작업용 공간 만드는 중...
  %PY% -m venv .venv
)
echo [2/3] 필요한 부품 확인 중... (처음에는 몇 분 걸려요)
"%VPY%" -m pip install --upgrade pip > nul
"%VPY%" -m pip install -r requirements.txt > nul
if errorlevel 1 (
  echo [!] 부품 설치에 실패했어요. 인터넷 연결을 확인해 주세요.
  pause
  exit /b 1
)
echo [3/3] exe 만드는 중... (1~2분)
rem 임시 작업 파일은 OneDrive 밖(내 컴퓨터 임시 폴더)에 만들어 동기화 충돌을 피함
set WORK=%LOCALAPPDATA%\PDF-Doguham-build
if exist "%WORK%" rmdir /s /q "%WORK%" > nul 2>&1
if exist build rmdir /s /q build > nul 2>&1
"%VPY%" -m PyInstaller --noconfirm --workpath "%WORK%" --distpath dist PDF-Doguham.spec
if errorlevel 1 (
  echo.
  echo [!] exe 만들기에 실패했어요. 위 메시지를 캡처해서 보여 주세요.
  pause
  exit /b 1
)
echo.
echo 완료! dist 폴더에 PDF-Doguham.exe 가 만들어졌어요.
explorer dist
pause
