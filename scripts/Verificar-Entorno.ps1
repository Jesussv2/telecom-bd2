. (Join-Path $PSScriptRoot 'Entorno.ps1')
& $PythonProject (Join-Path $PSScriptRoot 'verificar_entorno.py')
exit $LASTEXITCODE
