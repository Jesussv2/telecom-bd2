@echo off
powershell.exe -NoProfile -STA -ExecutionPolicy Bypass -File "%~dp0scripts\Instalar-Facil.ps1" %*
set "telecomExitCode=%ERRORLEVEL%"
pause
exit /b %telecomExitCode%
