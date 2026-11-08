param(
    [ValidateSet('30','60','ambos')][string]$Muestra='ambos',
    [switch]$SinNavegador,
    [switch]$SoloNavegador
)
$ErrorActionPreference='Stop'
if($SinNavegador -and $SoloNavegador){throw 'Elige SinNavegador o SoloNavegador, no ambos.'}
. (Join-Path $PSScriptRoot 'Entorno-Web.ps1')
. (Join-Path $PSScriptRoot 'Entorno.ps1') -Admin
Set-Location -LiteralPath (Split-Path $PSScriptRoot)
& $WebPython -m ruff check
if($LASTEXITCODE -ne 0){exit $LASTEXITCODE}
& $WebPython -m ruff format --check
if($LASTEXITCODE -ne 0){exit $LASTEXITCODE}
& npm --prefix web run lint
if($LASTEXITCODE -ne 0){exit $LASTEXITCODE}
& npm --prefix web test
if($LASTEXITCODE -ne 0){exit $LASTEXITCODE}
& npm --prefix web run build
if($LASTEXITCODE -ne 0){exit $LASTEXITCODE}
& $WebPython -m pip check
if($LASTEXITCODE -ne 0){exit $LASTEXITCODE}
$wasRunning=$false
try {
    $health=Invoke-RestMethod -Uri ('http://127.0.0.1:'+$WebPort+'/api/health') -TimeoutSec 2
    $wasRunning=($health.application -eq 'telecom-web')
} catch {}
$result=1
try {
    # La pausa permite verificar también sesiones, auditoría y secuencias del origen.
    if($wasRunning){
        & powershell.exe -NoProfile -ExecutionPolicy Bypass -File (Join-Path $PSScriptRoot 'Detener-Web.ps1')
        if($LASTEXITCODE -ne 0){throw 'No se pudo pausar la demostración.'}
    }
    $copies=if($Muestra -eq 'ambos'){@(1,2)}elseif($Muestra -eq '60'){@(2)}else{@(1)}
    $result=0
    foreach($copy in $copies){
        $arguments=@('-m','tests_support.runner','--copies',[string]$copy)
        if(-not $SinNavegador){$arguments+='--browser'}
        if($SoloNavegador){$arguments+='--browser-only'}
        & $WebPython @arguments
        if($LASTEXITCODE -ne 0){$result=$LASTEXITCODE;break}
    }
} finally {
    if($wasRunning){
        & powershell.exe -NoProfile -ExecutionPolicy Bypass -File (Join-Path $PSScriptRoot 'Abrir-Web.ps1') -NoBrowser
        if($LASTEXITCODE -ne 0){throw 'La validación terminó, pero debe reiniciarse la web.'}
    }
}
exit $result
