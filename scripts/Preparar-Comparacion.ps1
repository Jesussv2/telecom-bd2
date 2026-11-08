param([switch]$NuevaCopia)
$ErrorActionPreference='Stop'
. (Join-Path $PSScriptRoot 'Entorno-Web.ps1')
. (Join-Path $PSScriptRoot 'Entorno.ps1') -Admin
Set-Location -LiteralPath (Split-Path $PSScriptRoot)
$wasRunning=$false
try {$health=Invoke-RestMethod -Uri 'http://127.0.0.1:8770/api/health' -TimeoutSec 2;$wasRunning=($health.application -eq 'telecom-web')}catch{}
$result=1
try {
    if($wasRunning){
        & powershell.exe -NoProfile -ExecutionPolicy Bypass -File (Join-Path $PSScriptRoot 'Detener-Web.ps1')
        if($LASTEXITCODE -ne 0){throw 'No se pudo pausar la web para verificar el origen.'}
    }
    $arguments=@('-m','scripts.preparar_comparacion')
    if($NuevaCopia){$arguments+='--new'}
    & $WebPython @arguments
    $result=$LASTEXITCODE
} finally {
    if($wasRunning){
        & powershell.exe -NoProfile -ExecutionPolicy Bypass -File (Join-Path $PSScriptRoot 'Abrir-Web.ps1') -NoBrowser
        if($LASTEXITCODE -ne 0){throw 'Debe reiniciarse la web después de preparar la comparación.'}
    }
}
exit $result
