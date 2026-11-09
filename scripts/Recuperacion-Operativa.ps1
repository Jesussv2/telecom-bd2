param([string]$Restaurar,[string]$Clave,[switch]$ProbarFallo)
$ErrorActionPreference='Stop'
if($Clave -and -not $Restaurar){throw 'La clave solo se usa junto con un paquete para restaurar.'}
if($ProbarFallo -and ($Restaurar -or $Clave)){throw 'El ensayo de fallo no acepta un paquete existente.'}
. (Join-Path $PSScriptRoot 'Entorno-Web.ps1')
. (Join-Path $PSScriptRoot 'Entorno.ps1') -Admin
Set-Location -LiteralPath (Split-Path $PSScriptRoot)
$lockPath=Join-Path $RuntimeRoot 'server\recovery.lock'
New-Item -ItemType Directory -Force -Path (Split-Path $lockPath) | Out-Null
if(Test-Path -LiteralPath (Join-Path $RuntimeRoot 'server\measurement.lock')){throw 'Hay una medición registrada. Termínala antes de recuperar.'}
$operationLock=[IO.File]::Open($lockPath,[IO.FileMode]::CreateNew,[IO.FileAccess]::Write,[IO.FileShare]::Read)
$lockBytes=[Text.Encoding]::ASCII.GetBytes([string]$PID);$operationLock.Write($lockBytes,0,$lockBytes.Length);$operationLock.Flush()
$wasRunning=$false
try{$health=Invoke-RestMethod -Uri ('http://127.0.0.1:'+$WebPort+'/api/health') -TimeoutSec 2;$wasRunning=$health.application -eq 'telecom-web'}catch{}
$result=1
try{
    if($wasRunning){& powershell.exe -NoProfile -ExecutionPolicy Bypass -File (Join-Path $PSScriptRoot 'Detener-Web.ps1');if($LASTEXITCODE -ne 0){throw 'No se pudo pausar la web original.'}}
    $arguments=@('-m','scripts.recuperacion_operativa')
    if($Restaurar){$arguments+=@('--restore',$Restaurar)}
    if($Clave){$arguments+=@('--key-file',$Clave)}
    if($ProbarFallo){$arguments+='--check-failure'}
    & $WebPython @arguments
    $result=$LASTEXITCODE
}finally{
    try{if($wasRunning){& powershell.exe -NoProfile -ExecutionPolicy Bypass -File (Join-Path $PSScriptRoot 'Abrir-Web.ps1') -NoBrowser;if($LASTEXITCODE -ne 0){throw 'Debe revisarse el arranque web después de recuperar.'}}}finally{$operationLock.Dispose();Remove-Item -LiteralPath $lockPath}
}
exit $result
