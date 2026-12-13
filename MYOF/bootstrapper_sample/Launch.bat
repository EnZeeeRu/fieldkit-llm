@echo off
setlocal
cd /d "%~dp0"
if exist ".venv\Scripts\python.exe" (
  ".venv\Scripts\python.exe" bootstrapper.py %*
  exit /b %ERRORLEVEL%
)
set "PY_CMD="
for %%V in (3.12 3.11 3.10 3) do (
  py -%%V -c "import sys" >nul 2>&1 && (set "PY_CMD=py -%%V" & goto :run_bs)
)
where python >nul 2>&1 && set "PY_CMD=python"
if "%PY_CMD%"=="" (
  echo [FORK BOOTSTRAPPER] Python 3.10+ not found. Install from https://python.org
  pause
  exit /b 1
)
:run_bs
%PY_CMD% bootstrapper.py %*
