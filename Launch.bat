@echo off
setlocal EnableExtensions
title Fieldkit LLM - Bootstrapper & Updater
cd /d "%~dp0"
set "PYTHONUTF8=1"
set "PYTHONIOENCODING=utf-8"
set "FIELDKIT_ROOT=%~dp0."

set "PY_CMD="
set "PYW_CMD="
set "TMP_PY=%TEMP%\avs_py_detect_%RANDOM%.txt"

:detect_python
if not exist "%~dp0.venv\Scripts\python.exe" goto :try_py_launcher
"%~dp0.venv\Scripts\python.exe" -c "import sys; assert sys.version_info.major == 3 and sys.version_info.minor in range(10, 99)" >nul 2>&1
if errorlevel 1 goto :try_py_launcher
set "PY_CMD=%~dp0.venv\Scripts\python.exe"
if exist "%~dp0.venv\Scripts\pythonw.exe" set "PYW_CMD=%~dp0.venv\Scripts\pythonw.exe"
goto :resolve_pyw

:try_py_launcher
where py >nul 2>&1
if errorlevel 1 goto :try_python
del /q "%TMP_PY%" >nul 2>&1
py -3.13 -c "import sys; print(sys.executable if sys.version_info.major == 3 and sys.version_info.minor in range(10, 99) else '')" > "%TMP_PY%" 2>nul
if exist "%TMP_PY%" set /p PY_CMD=<"%TMP_PY%"
del /q "%TMP_PY%" >nul 2>&1
if defined PY_CMD goto :resolve_pyw
py -3.12 -c "import sys; print(sys.executable if sys.version_info.major == 3 and sys.version_info.minor in range(10, 99) else '')" > "%TMP_PY%" 2>nul
if exist "%TMP_PY%" set /p PY_CMD=<"%TMP_PY%"
del /q "%TMP_PY%" >nul 2>&1
if defined PY_CMD goto :resolve_pyw
py -3.11 -c "import sys; print(sys.executable if sys.version_info.major == 3 and sys.version_info.minor in range(10, 99) else '')" > "%TMP_PY%" 2>nul
if exist "%TMP_PY%" set /p PY_CMD=<"%TMP_PY%"
del /q "%TMP_PY%" >nul 2>&1
if defined PY_CMD goto :resolve_pyw
py -3.10 -c "import sys; print(sys.executable if sys.version_info.major == 3 and sys.version_info.minor in range(10, 99) else '')" > "%TMP_PY%" 2>nul
if exist "%TMP_PY%" set /p PY_CMD=<"%TMP_PY%"
del /q "%TMP_PY%" >nul 2>&1
if defined PY_CMD goto :resolve_pyw
py -3 -c "import sys; print(sys.executable if sys.version_info.major == 3 and sys.version_info.minor in range(10, 99) else '')" > "%TMP_PY%" 2>nul
if exist "%TMP_PY%" set /p PY_CMD=<"%TMP_PY%"
del /q "%TMP_PY%" >nul 2>&1
if defined PY_CMD goto :resolve_pyw

:try_python
where python >nul 2>&1
if errorlevel 1 goto :try_known_paths
del /q "%TMP_PY%" >nul 2>&1
python -c "import sys; print(sys.executable if sys.version_info.major == 3 and sys.version_info.minor in range(10, 99) else '')" > "%TMP_PY%" 2>nul
if exist "%TMP_PY%" set /p PY_CMD=<"%TMP_PY%"
del /q "%TMP_PY%" >nul 2>&1
if defined PY_CMD goto :resolve_pyw

:try_known_paths
if exist "%LOCALAPPDATA%\Programs\Python\Python313\python.exe" set "PY_CMD=%LOCALAPPDATA%\Programs\Python\Python313\python.exe"
if defined PY_CMD goto :resolve_pyw
if exist "%LOCALAPPDATA%\Programs\Python\Python312\python.exe" set "PY_CMD=%LOCALAPPDATA%\Programs\Python\Python312\python.exe"
if defined PY_CMD goto :resolve_pyw
if exist "%LOCALAPPDATA%\Programs\Python\Python311\python.exe" set "PY_CMD=%LOCALAPPDATA%\Programs\Python\Python311\python.exe"
if defined PY_CMD goto :resolve_pyw
if exist "%LOCALAPPDATA%\Programs\Python\Python310\python.exe" set "PY_CMD=%LOCALAPPDATA%\Programs\Python\Python310\python.exe"
if defined PY_CMD goto :resolve_pyw
if exist "%ProgramFiles%\Python313\python.exe" set "PY_CMD=%ProgramFiles%\Python313\python.exe"
if defined PY_CMD goto :resolve_pyw
if exist "%ProgramFiles%\Python312\python.exe" set "PY_CMD=%ProgramFiles%\Python312\python.exe"
if defined PY_CMD goto :resolve_pyw
if exist "%ProgramFiles%\Python311\python.exe" set "PY_CMD=%ProgramFiles%\Python311\python.exe"
if defined PY_CMD goto :resolve_pyw

:no_python
where powershell >nul 2>&1
if errorlevel 1 goto :console_install

if not exist "%~dp0.temp_cache" mkdir "%~dp0.temp_cache"
set "PS_BOOT=%~dp0.temp_cache\avs_py_bootstrap_%RANDOM%.ps1"
> "%PS_BOOT%" echo Add-Type -AssemblyName System.Windows.Forms
>> "%PS_BOOT%" echo Add-Type -AssemblyName System.Drawing
>> "%PS_BOOT%" echo [System.Windows.Forms.Application]::EnableVisualStyles()
>> "%PS_BOOT%" echo $f = New-Object System.Windows.Forms.Form
>> "%PS_BOOT%" echo $f.Text = 'Fieldkit LLM - First-Time Setup'
>> "%PS_BOOT%" echo $f.Size = New-Object System.Drawing.Size(490, 225)
>> "%PS_BOOT%" echo $f.StartPosition = 'CenterScreen'
>> "%PS_BOOT%" echo $f.FormBorderStyle = 'FixedDialog'
>> "%PS_BOOT%" echo $f.MaximizeBox = $false
>> "%PS_BOOT%" echo $f.BackColor = [System.Drawing.Color]::FromArgb(13, 14, 18)
>> "%PS_BOOT%" echo $f.ForeColor = [System.Drawing.Color]::FromArgb(229, 231, 235)
>> "%PS_BOOT%" echo $t = New-Object System.Windows.Forms.Label
>> "%PS_BOOT%" echo $t.Text = 'FIELDKIT LLM  -  INSTALLING PYTHON 3.11'
>> "%PS_BOOT%" echo $t.Font = New-Object System.Drawing.Font('Segoe UI', 11, [System.Drawing.FontStyle]::Bold)
>> "%PS_BOOT%" echo $t.ForeColor = [System.Drawing.Color]::FromArgb(167, 139, 250)
>> "%PS_BOOT%" echo $t.Location = New-Object System.Drawing.Point(20, 18)
>> "%PS_BOOT%" echo $t.Size = New-Object System.Drawing.Size(440, 26)
>> "%PS_BOOT%" echo $f.Controls.Add($t)
>> "%PS_BOOT%" echo $s = New-Object System.Windows.Forms.Label
>> "%PS_BOOT%" echo $s.Text = 'Python 3.10+ was not found. Setting up Python 3.11 so the Studio bootstrapper can launch...'
>> "%PS_BOOT%" echo $s.Font = New-Object System.Drawing.Font('Segoe UI', 9)
>> "%PS_BOOT%" echo $s.Location = New-Object System.Drawing.Point(20, 50)
>> "%PS_BOOT%" echo $s.Size = New-Object System.Drawing.Size(440, 42)
>> "%PS_BOOT%" echo $f.Controls.Add($s)
>> "%PS_BOOT%" echo $p = New-Object System.Windows.Forms.ProgressBar
>> "%PS_BOOT%" echo $p.Style = 'Marquee'
>> "%PS_BOOT%" echo $p.MarqueeAnimationSpeed = 28
>> "%PS_BOOT%" echo $p.Location = New-Object System.Drawing.Point(20, 102)
>> "%PS_BOOT%" echo $p.Size = New-Object System.Drawing.Size(435, 22)
>> "%PS_BOOT%" echo $f.Controls.Add($p)
>> "%PS_BOOT%" echo $st = New-Object System.Windows.Forms.Label
>> "%PS_BOOT%" echo $st.Text = 'Starting installer...'
>> "%PS_BOOT%" echo $st.Font = New-Object System.Drawing.Font('Consolas', 8.5)
>> "%PS_BOOT%" echo $st.ForeColor = [System.Drawing.Color]::FromArgb(56, 189, 248)
>> "%PS_BOOT%" echo $st.Location = New-Object System.Drawing.Point(20, 134)
>> "%PS_BOOT%" echo $st.Size = New-Object System.Drawing.Size(435, 36)
>> "%PS_BOOT%" echo $f.Controls.Add($st)
>> "%PS_BOOT%" echo $ans = [System.Windows.Forms.MessageBox]::Show('Python 3.10+ is required to run Fieldkit LLM. Install Python 3.11 automatically now?', 'Fieldkit LLM Setup', [System.Windows.Forms.MessageBoxButtons]::YesNo, [System.Windows.Forms.MessageBoxIcon]::Information)
>> "%PS_BOOT%" echo if ($ans -ne [System.Windows.Forms.DialogResult]::Yes) { exit 2 }
>> "%PS_BOOT%" echo $f.Show()
>> "%PS_BOOT%" echo $f.Refresh()
>> "%PS_BOOT%" echo [System.Windows.Forms.Application]::DoEvents()
>> "%PS_BOOT%" echo $ok = $false
>> "%PS_BOOT%" echo if (Get-Command winget -ErrorAction SilentlyContinue) {
>> "%PS_BOOT%" echo   $st.Text = 'Installing Python 3.11 via Windows Package Manager (winget)...'
>> "%PS_BOOT%" echo   [System.Windows.Forms.Application]::DoEvents()
>> "%PS_BOOT%" echo   $pr = Start-Process -FilePath 'winget' -ArgumentList 'install -e --id Python.Python.3.11 --silent --accept-package-agreements --accept-source-agreements' -PassThru -WindowStyle Hidden
>> "%PS_BOOT%" echo   while (-not $pr.HasExited) { [System.Windows.Forms.Application]::DoEvents(); Start-Sleep -Milliseconds 120 }
>> "%PS_BOOT%" echo   if ($pr.ExitCode -eq 0) { $ok = $true }
>> "%PS_BOOT%" echo }
>> "%PS_BOOT%" echo if (-not $ok) {
>> "%PS_BOOT%" echo   try {
>> "%PS_BOOT%" echo     $st.Text = 'Downloading official Python 3.11.9 installer from python.org...'
>> "%PS_BOOT%" echo     [System.Windows.Forms.Application]::DoEvents()
>> "%PS_BOOT%" echo     $exe = Join-Path $env:AVS_TMP_CACHE 'python-3.11.9-amd64.exe'
>> "%PS_BOOT%" echo     [Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
>> "%PS_BOOT%" echo     Invoke-WebRequest -Uri 'https://www.python.org/ftp/python/3.11.9/python-3.11.9-amd64.exe' -OutFile $exe -UseBasicParsing
>> "%PS_BOOT%" echo     $st.Text = 'Running Python 3.11 silent setup (this takes ~30 seconds)...'
>> "%PS_BOOT%" echo     [System.Windows.Forms.Application]::DoEvents()
>> "%PS_BOOT%" echo     $pr2 = Start-Process -FilePath $exe -ArgumentList '/quiet InstallAllUsers=0 PrependPath=1 Include_test=0 Include_tcltk=1' -PassThru
>> "%PS_BOOT%" echo     while (-not $pr2.HasExited) { [System.Windows.Forms.Application]::DoEvents(); Start-Sleep -Milliseconds 150 }
>> "%PS_BOOT%" echo     if ($pr2.ExitCode -eq 0) { $ok = $true }
>> "%PS_BOOT%" echo   } catch { $ok = $false }
>> "%PS_BOOT%" echo }
>> "%PS_BOOT%" echo $f.Close()
>> "%PS_BOOT%" echo if ($ok) { exit 0 } else { exit 1 }

set "AVS_TMP_CACHE=%~dp0.temp_cache"
powershell -NoProfile -ExecutionPolicy Bypass -File "%PS_BOOT%"
set "PS_RC=%errorlevel%"
del /q "%PS_BOOT%" >nul 2>&1
if "%PS_RC%"=="0" goto :redetect_after_install
if "%PS_RC%"=="2" exit /b 0
goto :manual_python

:redetect_after_install
set "PY_CMD="
if exist "%LOCALAPPDATA%\Programs\Python\Python311\python.exe" set "PY_CMD=%LOCALAPPDATA%\Programs\Python\Python311\python.exe"
if defined PY_CMD goto :resolve_pyw
if exist "%ProgramFiles%\Python311\python.exe" set "PY_CMD=%ProgramFiles%\Python311\python.exe"
if defined PY_CMD goto :resolve_pyw
del /q "%TMP_PY%" >nul 2>&1
py -3 -c "import sys; print(sys.executable)" > "%TMP_PY%" 2>nul
if exist "%TMP_PY%" set /p PY_CMD=<"%TMP_PY%"
del /q "%TMP_PY%" >nul 2>&1
if defined PY_CMD goto :resolve_pyw
goto :manual_python

:console_install
echo =======================================================================
echo  [FIELDKIT LLM] Python 3.10+ was not found on this PC.
echo =======================================================================
where winget >nul 2>&1
if errorlevel 1 goto :manual_python
choice /C YN /M "Install Python 3.11 automatically via winget now?"
if errorlevel 2 goto :manual_python
winget install -e --id Python.Python.3.11 --accept-package-agreements --accept-source-agreements
goto :redetect_after_install

:manual_python
echo Download Python 3.11+ from https://www.python.org/downloads/ and check Add to PATH.
pause
exit /b 1

:resolve_pyw
if exist "%~dp0manager.py" goto :check_launch_mode

echo =======================================================================
echo  [FIELDKIT LLM] manager.py not found in this folder.
echo  Downloading latest full Fieldkit LLM release from GitHub...
echo =======================================================================
set "HYD_PY=%TEMP%\avs_hydrate_%RANDOM%.py"
> "%HYD_PY%" echo import io, os, pathlib, sys, urllib.request, zipfile
>> "%HYD_PY%" echo root = pathlib.Path(sys.argv[1]).resolve()
>> "%HYD_PY%" echo repo = os.environ.get("AVS_GITHUB_REPO", "EnZeeeRu/fieldkit-llm").strip().strip("/")
>> "%HYD_PY%" echo urls = [f"https://api.github.com/repos/{repo}/zipball/main", f"https://codeload.github.com/{repo}/zip/refs/heads/main"]
>> "%HYD_PY%" echo hdrs = {"User-Agent": "FieldkitLLMBootstrapper/1.0"}
>> "%HYD_PY%" echo raw = b""
>> "%HYD_PY%" echo for u in urls:
>> "%HYD_PY%" echo     try:
>> "%HYD_PY%" echo         req = urllib.request.Request(u, headers=hdrs)
>> "%HYD_PY%" echo         with urllib.request.urlopen(req, timeout=45) as r:
>> "%HYD_PY%" echo             raw = r.read()
>> "%HYD_PY%" echo         if raw:
>> "%HYD_PY%" echo             break
>> "%HYD_PY%" echo     except Exception as exc:
>> "%HYD_PY%" echo         print("[BOOTSTRAP WARN]", u, exc)
>> "%HYD_PY%" echo if not raw:
>> "%HYD_PY%" echo     print("[BOOTSTRAP ERROR] Could not download release archive from GitHub.")
>> "%HYD_PY%" echo     sys.exit(1)
>> "%HYD_PY%" echo keep_user = {"memory_core.db", "workspace_config.json", "api_keys_vault.json", "user_profile_card.json", "error_audit.log", "strongbox.vault"}
>> "%HYD_PY%" echo preserve_prefixes = ("custom_tools/", "custom_themes/", "custom_modes/", "custom_locales/", "custom_ui/", "custom_wiki/", "tag_lists/", "presets/")
>> "%HYD_PY%" echo count = 0
>> "%HYD_PY%" echo with zipfile.ZipFile(io.BytesIO(raw), "r") as zf:
>> "%HYD_PY%" echo     for info in zf.infolist():
>> "%HYD_PY%" echo         if info.is_dir():
>> "%HYD_PY%" echo             continue
>> "%HYD_PY%" echo         parts = info.filename.replace("\\", "/").split("/", 1)
>> "%HYD_PY%" echo         if len(parts) != 2 or not parts[1]:
>> "%HYD_PY%" echo             continue
>> "%HYD_PY%" echo         rel = parts[1].strip("/")
>> "%HYD_PY%" echo         segs = rel.split("/")
>> "%HYD_PY%" echo         if ".." in segs or any(s.startswith(".") for s in segs) or rel.startswith("MYOF/") or rel in keep_user:
>> "%HYD_PY%" echo             continue
>> "%HYD_PY%" echo         dest = (root / rel).resolve()
>> "%HYD_PY%" echo         if root not in dest.parents and dest != root:
>> "%HYD_PY%" echo             continue
>> "%HYD_PY%" echo         if dest.exists() and rel.startswith(preserve_prefixes):
>> "%HYD_PY%" echo             continue
>> "%HYD_PY%" echo         dest.parent.mkdir(parents=True, exist_ok=True)
>> "%HYD_PY%" echo         data = zf.read(info.filename)
>> "%HYD_PY%" echo         if rel == "Launch.bat":
>> "%HYD_PY%" echo             data = data.replace(b"\r\n", b"\n").replace(b"\n", b"\r\n")
>> "%HYD_PY%" echo         tmp = dest.parent / (".hyd_" + dest.name + ".tmp")
>> "%HYD_PY%" echo         tmp.write_bytes(data)
>> "%HYD_PY%" echo         os.replace(str(tmp), str(dest))
>> "%HYD_PY%" echo         count += 1
>> "%HYD_PY%" echo print(f"[BOOTSTRAP OK] Downloaded and installed {count} release files from {repo}!")
"%PY_CMD%" "%HYD_PY%" "%~dp0."
set "HYD_RC=%errorlevel%"
del /q "%HYD_PY%" >nul 2>&1
if not "%HYD_RC%"=="0" goto :hydrate_failed
if not exist "%~dp0manager.py" goto :hydrate_failed
goto :check_launch_mode

:hydrate_failed
echo.
echo [FIELDKIT LLM] Could not download manager.py from GitHub.
echo Check your internet connection or download the latest release manually.
pause
exit /b 1

:check_launch_mode
if not defined PYW_CMD for %%F in ("%PY_CMD%") do if exist "%%~dpFpythonw.exe" set "PYW_CMD=%%~dpFpythonw.exe"

set "USE_CONSOLE=0"
for %%A in (%*) do if /I "%%~A"=="--cli" set "USE_CONSOLE=1"
for %%A in (%*) do if /I "%%~A"=="--debug" set "USE_CONSOLE=1"
for %%A in (%*) do if /I "%%~A"=="--headless" set "USE_CONSOLE=1"
for %%A in (%*) do if /I "%%~A"=="--boot-check-only" set "USE_CONSOLE=1"
for %%A in (%*) do if /I "%%~A"=="--help" set "USE_CONSOLE=1"
for %%A in (%*) do if /I "%%~A"=="-h" set "USE_CONSOLE=1"
for %%A in (%*) do if /I "%%~A"=="--version" set "USE_CONSOLE=1"
for %%A in (%*) do if /I "%%~A"=="--verify" set "USE_CONSOLE=1"
for %%A in (%*) do if /I "%%~A"=="--safe" set "FIELDKIT_SAFE_MODE=1"
for %%A in (%*) do if /I "%%~A"=="--safe" set "USE_CONSOLE=1"
if "%USE_CONSOLE%"=="1" goto :run_console
if defined PYW_CMD goto :run_windowless

:run_console
"%PY_CMD%" "%~dp0manager.py" %*
set "AVS_RC=%errorlevel%"
if not "%AVS_RC%"=="0" echo.
if not "%AVS_RC%"=="0" echo [FIELDKIT LLM] Launcher exited with code %AVS_RC%.
if not "%AVS_RC%"=="0" pause
exit /b %AVS_RC%

:run_windowless
start "" "%PYW_CMD%" "%~dp0manager.py" %*
exit /b 0
