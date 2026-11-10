@echo off
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0scripts\Instalar-Telecom.ps1" %*
set "telecomExitCode=%ERRORLEVEL%"
pause
exit /b %telecomExitCode%
