@echo off
setlocal DisableDelayedExpansion
set "BMVR_DIR=%~dp0"
if exist "%BMVR_DIR%LaunchVR.exe" goto launch

call :checked_package "%~dp0dist-vr-main"
if not errorlevel 1 goto launch
for /f "delims=" %%D in ('dir /b /ad /o:-d "%~dp0dist-vr-*" 2^>nul') do (
    call :checked_package "%~dp0%%D"
    if not errorlevel 1 goto launch
)

if not "%~1"=="" if /i not "%~1"=="--settings" goto missing
if exist "%LOCALAPPDATA%\BloodMoneyVR\BloodMoneyVR.exe" (
    set "BMVR_DIR=%LOCALAPPDATA%\BloodMoneyVR\"
    goto launch
)

:missing
echo Blood Money VR needs a complete package. Run Setup or build the checkout with Build-VR.cmd.
pause
exit /b 2

:launch
cd /d "%BMVR_DIR%" || exit /b 2
if "%~1"=="" goto desktop
if /i "%~1"=="--settings" goto desktop
"%BMVR_DIR%LaunchVR.exe" %*
set "LAUNCH_RESULT=%errorlevel%"
pause
exit /b %LAUNCH_RESULT%

:desktop
if not exist "%BMVR_DIR%BloodMoneyVR.exe" goto missing
start "" "%BMVR_DIR%BloodMoneyVR.exe" %*
exit /b %errorlevel%

:checked_package
if not exist "%~1\build-manifest.json" exit /b 2
if not exist "%~1\BloodMoneyVR.exe" exit /b 2
if not exist "%~1\LaunchVR.exe" exit /b 2
set "BMVR_DIR=%~1\"
exit /b 0
