$ErrorActionPreference='Stop'
. (Join-Path (Split-Path $PSScriptRoot) 'Entorno-Web.ps1')
. (Join-Path (Split-Path $PSScriptRoot) 'Entorno.ps1') -Admin
Set-Location -LiteralPath (Split-Path (Split-Path $PSScriptRoot))
$lockPath=Join-Path $RuntimeRoot 'server\recovery.lock'
if(Test-Path -LiteralPath (Join-Path $RuntimeRoot 'server\measurement.lock')){throw 'Hay una medición registrada.'}
$operationLock=[IO.File]::Open($lockPath,[IO.FileMode]::CreateNew,[IO.FileAccess]::Write,[IO.FileShare]::Read)
$wasRunning=$false
try{$health=Invoke-RestMethod -Uri ('http://127.0.0.1:'+$WebPort+'/api/health') -TimeoutSec 2;$wasRunning=$health.application -eq 'telecom-web'}catch{}
$result=1
try{
    if($wasRunning){& powershell.exe -NoProfile -ExecutionPolicy Bypass -File (Join-Path (Split-Path $PSScriptRoot) 'Detener-Web.ps1');if($LASTEXITCODE -ne 0){throw 'No se pudo pausar la web.'}}
    & $WebPython -m scripts.entrega.preparar_corte
    $result=$LASTEXITCODE
}finally{
    try{if($wasRunning){& powershell.exe -NoProfile -ExecutionPolicy Bypass -File (Join-Path (Split-Path $PSScriptRoot) 'Abrir-Web.ps1') -NoBrowser}}finally{$operationLock.Dispose();Remove-Item -LiteralPath $lockPath}
}
exit $result
