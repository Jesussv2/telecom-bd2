$ErrorActionPreference='Stop'
. (Join-Path $PSScriptRoot 'Entorno-Web.ps1')
Set-Location -LiteralPath (Split-Path $PSScriptRoot)
& $WebPython -m scripts.preparar_ubicaciones
exit $LASTEXITCODE
