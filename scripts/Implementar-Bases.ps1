param([switch]$Verificar)
. (Join-Path $PSScriptRoot 'Entorno.ps1') -Admin
$mode = '--apply'
if ($Verificar) { $mode = '--verify-only' }
& $PythonProject (Join-Path $PSScriptRoot 'implementar_bases.py') $mode
exit $LASTEXITCODE
