param([switch]$Calibrar,[int[]]$Volumenes=@(60,3000),[int[]]$Usuarios=@(1,5,10),[int]$Duracion=300)
$ErrorActionPreference='Stop'
. (Join-Path $PSScriptRoot 'Entorno-Web.ps1')
. (Join-Path $PSScriptRoot 'Entorno.ps1') -Admin
$env:TELECOM_DOCKER_EXE=$DockerExe
$env:TELECOM_ORACLE_CONTAINER=$OracleContainer
Set-Location -LiteralPath (Split-Path $PSScriptRoot)
$lockPath=Join-Path $RuntimeRoot 'server\measurement.lock'
New-Item -ItemType Directory -Force -Path (Split-Path $lockPath) | Out-Null
if(Test-Path -LiteralPath $lockPath){throw 'Ya existe una medición registrada. Comprueba su proceso antes de iniciar otra.'}
$measurementLock=[IO.File]::Open($lockPath,[IO.FileMode]::CreateNew,[IO.FileAccess]::Write,[IO.FileShare]::Read)
$lockBytes=[Text.Encoding]::ASCII.GetBytes([string]$PID);$measurementLock.Write($lockBytes,0,$lockBytes.Length);$measurementLock.Flush()
$wasRunning=$false
try{$health=Invoke-RestMethod -Uri ('http://127.0.0.1:'+$WebPort+'/api/health') -TimeoutSec 2;$wasRunning=$health.application -eq 'telecom-web'}catch{}
try{
    if($wasRunning){& powershell.exe -NoProfile -ExecutionPolicy Bypass -File (Join-Path $PSScriptRoot 'Detener-Web.ps1');if($LASTEXITCODE -ne 0){throw 'No se pudo pausar la web original.'}}
    $arguments=@('-m','tests_support.load_driver','--duration',[string]$Duracion,'--volumes')+@($Volumenes | ForEach-Object {[string]$_})+@('--users')+@($Usuarios | ForEach-Object {[string]$_})
    if($Calibrar){$arguments+='--smoke'}
    & $WebPython @arguments
    $result=$LASTEXITCODE
}finally{
    try{if($wasRunning){& powershell.exe -NoProfile -ExecutionPolicy Bypass -File (Join-Path $PSScriptRoot 'Abrir-Web.ps1') -NoBrowser;if($LASTEXITCODE -ne 0){throw 'Debe revisarse el arranque de la web después de medir.'}}}finally{$measurementLock.Dispose();Remove-Item -LiteralPath $lockPath}
}
exit $result
