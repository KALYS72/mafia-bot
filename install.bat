@echo off
cd /d "%~dp0"
echo === Mafia bot: install ===
set "PY="
where py >nul 2>nul && set "PY=py -3"
if not defined PY where python >nul 2>nul && set "PY=python"
if not defined PY (
  echo Python not found. Install it from https://www.python.org/downloads/
  echo and tick "Add python.exe to PATH", then run install.bat again.
  pause
  exit /b 1
)
%PY% --version
if not exist ".venv\Scripts\python.exe" %PY% -m venv .venv
".venv\Scripts\python.exe" -m pip install --upgrade pip >nul
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 (
  echo.
  echo ERROR: see the text above.
  pause
  exit /b 1
)
if not exist ".env" copy ".env.example" ".env" >nul
echo.
echo === DONE ===
echo 1. Open .env and paste your token from @BotFather after BOT_TOKEN=
echo 2. Run start_bot.bat
pause
