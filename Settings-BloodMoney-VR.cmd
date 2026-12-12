@echo off
cd /d "%~dp0" || exit /b 2
if exist "%~dp0BloodMoneyVR.exe" goto desktop
if not exist "%~dp0Launch-BloodMoney-VR.cmd" goto missing
call "%~dp0Launch-BloodMoney-VR.cmd" --settings
exit /b %errorlevel%

:desktop
start "" "%~dp0BloodMoneyVR.exe" --settings
exit /b %errorlevel%

:missing
echo BloodMoneyVR.exe is missing. Run Blood Money VR Setup to repair the installation.
pause
exit /b 2
