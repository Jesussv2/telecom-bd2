param([switch]$Aplicar)
. (Join-Path $PSScriptRoot 'Entorno-Web.ps1')
. (Join-Path $PSScriptRoot 'Entorno.ps1') -Admin
Set-Location -LiteralPath (Split-Path $PSScriptRoot)
$arguments=@('-m','scripts.retencion_operacion')
if($Aplicar){$arguments+='--apply'}
& $WebPython @arguments
exit $LASTEXITCODE
