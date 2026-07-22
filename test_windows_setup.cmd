@echo off
REM NOTE: no setlocal/endlocal around activation,
REM otherwise venv activation gets rolled back.

REM ---- config ----
set "VENV_DIR=.venv"
set "PYTHON_BIN=python"
set "REQUIRED_PIP_PKGS=hidapi"
set "TEST_SCRIPT=test_print_fnirsiusb.py"
set "MODULE_FILE=fnirsiusb.py"
REM --------------

echo == FNIRSI FNB48 Windows test setup ==
echo Directory: %CD%
echo.

REM 1) sanity checks
where %PYTHON_BIN% >nul 2>&1
if errorlevel 1 (
    echo ERROR: "%PYTHON_BIN%" not found in PATH. Install Python 3 first.
    exit /b 1
)

if not exist "%MODULE_FILE%" (
    echo ERROR: "%MODULE_FILE%" not found in this directory.
    echo Make sure fnirsiusb.py is here.
    exit /b 1
)

if not exist "%TEST_SCRIPT%" (
    echo WARNING: "%TEST_SCRIPT%" not found in this directory.
    echo You can still run your own script after setup.
)

REM 2) create venv if missing
if not exist "%VENV_DIR%\Scripts\python.exe" (
    echo Creating virtual environment in "%VENV_DIR%"...
    %PYTHON_BIN% -m venv "%VENV_DIR%"
    if errorlevel 1 (
        echo ERROR: Failed to create venv.
        exit /b 1
    )
) else (
    echo Virtual environment "%VENV_DIR%" already exists.
)

REM 3) activate venv (persist in THIS cmd session)
call "%VENV_DIR%\Scripts\activate.bat"
if errorlevel 1 (
    echo ERROR: Failed to activate venv.
    exit /b 1
)

echo Activated venv:
python -c "import sys; print(sys.executable)"
echo.

REM 4) upgrade pip tooling
echo Upgrading pip/setuptools/wheel...
python -m pip install --upgrade pip setuptools wheel >nul
if errorlevel 1 (
    echo ERROR: Failed to upgrade pip/setuptools/wheel.
    exit /b 1
)
python -m pip --version
echo.

REM 5) install/check required pip packages
echo Checking Python dependencies...
for %%P in (%REQUIRED_PIP_PKGS%) do (
    call :check_pkg %%P
    if errorlevel 1 exit /b 1
)

echo.
echo == Python side looks ready. ==
echo.

echo --- IMPORTANT WINDOWS NOTES (not auto-applied) ---
echo 1^) Driver:
echo    The FNB48 PC port must use the default HID driver.
echo    If you used Zadig, switch it back to HID in Device Manager/Zadig.
echo.
echo --- HOW TO RUN THE TEST ---
echo Your venv is ACTIVE in this CMD window now.
echo Run:
echo.
echo   python %TEST_SCRIPT%
echo.
echo If you close this window, reactivate later with:
echo.
echo   call %VENV_DIR%\Scripts\activate.bat
echo   python %TEST_SCRIPT%
echo.

exit /b 0

REM ---- subroutines ----

:check_pkg
REM %1 = pip package name. Import name can differ from the pip package
REM name (e.g. the "hidapi" package is imported as "hid"), so map it here.
set "PKG_NAME=%~1"
set "IMPORT_NAME=%~1"
if /I "%~1"=="hidapi" set "IMPORT_NAME=hid"

python -c "import %IMPORT_NAME%" >nul 2>&1
if errorlevel 1 (
    echo   Installing %PKG_NAME% ...
    python -m pip install %PKG_NAME%
    if errorlevel 1 (
        echo ERROR: Failed to install %PKG_NAME%
        exit /b 1
    )
) else (
    echo   OK: %PKG_NAME% already installed
)
exit /b 0
