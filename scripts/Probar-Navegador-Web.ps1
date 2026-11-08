# Entrada compatible: toda integración se ejecuta fuera de la demostración.
& powershell.exe -NoProfile -ExecutionPolicy Bypass -File (Join-Path $PSScriptRoot 'Validar-Proyecto.ps1') @args
exit $LASTEXITCODE
