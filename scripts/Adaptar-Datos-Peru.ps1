param([switch]$Aplicar)
$ErrorActionPreference='Stop'
. (Join-Path $PSScriptRoot 'Entorno.ps1')
Set-Location -LiteralPath (Split-Path $PSScriptRoot)
$arguments=@('-m','scripts.adaptar_datos_peru')
if ($Aplicar) { $arguments+='--apply' }
& $PythonProject @arguments
exit $LASTEXITCODE
