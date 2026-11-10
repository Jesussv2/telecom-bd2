@echo off
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0scripts\Iniciar-Entorno.ps1"
if errorlevel 1 goto error
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0scripts\Abrir-Aplicacion.ps1" -Lectura
if errorlevel 1 goto error
exit /b 0
:error
pause
