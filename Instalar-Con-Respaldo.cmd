@echo off
powershell.exe -NoProfile -STA -ExecutionPolicy Bypass -File "%~dp0scripts\Instalar-Con-Respaldo.ps1" %*
set "telecomExitCode=%ERRORLEVEL%"
pause
exit /b %telecomExitCode%
