param([Parameter(Mandatory=$true)][string]$Paquete)
$ErrorActionPreference='Stop'
. (Join-Path $PSScriptRoot 'Entorno-Web.ps1')
. (Join-Path $PSScriptRoot 'Entorno.ps1') -Admin
Set-Location -LiteralPath (Split-Path $PSScriptRoot)
& $WebPython -m scripts.respaldos restore --package $Paquete
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
& $WebPython -m scripts.respaldos package --package $Paquete
exit $LASTEXITCODE
