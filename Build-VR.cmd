@echo off
setlocal
if "%~1"=="" (
    powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0build-vr.ps1"
) else (
    powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0dev-vr.ps1" -Action Build -Module %*
)
exit /b %errorlevel%
