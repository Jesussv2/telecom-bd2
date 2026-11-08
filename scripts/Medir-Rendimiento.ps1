param([int]$Registros=10000,[int]$Iteraciones=20)
$ErrorActionPreference='Stop'
. (Join-Path $PSScriptRoot 'Entorno-Web.ps1')
. (Join-Path $PSScriptRoot 'Entorno.ps1') -Admin
Set-Location -LiteralPath (Split-Path $PSScriptRoot)
& $WebPython -m scripts.medir_rendimiento --registros $Registros --iteraciones $Iteraciones
exit $LASTEXITCODE
