$ErrorActionPreference='Stop'
. (Join-Path $PSScriptRoot 'Entorno-Web.ps1')
. (Join-Path $PSScriptRoot 'Entorno.ps1') -Admin
Set-Location -LiteralPath (Split-Path $PSScriptRoot)
$stamp=(Get-Date).ToUniversalTime().ToString('yyyyMMddTHHmmssZ')
$destination=Join-Path (Get-Location) ('exportaciones\entrega_'+$stamp+'_'+[Guid]::NewGuid().ToString('N').Substring(0,6))
$wasRunning=$false
try {
    $health=Invoke-RestMethod -Uri 'http://127.0.0.1:8770/api/health' -TimeoutSec 2
    $wasRunning=($health.application -eq 'telecom-web')
} catch {}
try {
    if ($wasRunning) {
        & powershell.exe -NoProfile -ExecutionPolicy Bypass -File (Join-Path $PSScriptRoot 'Detener-Web.ps1')
        if ($LASTEXITCODE -ne 0) { throw 'No se pudo detener la web para capturar el respaldo.' }
    }
    & $WebPython -m scripts.respaldos export --package $destination
    if ($LASTEXITCODE -ne 0) { throw 'No se completó la exportación. Revisar el paquete parcial.' }
} finally {
    if ($wasRunning) {
        & powershell.exe -NoProfile -ExecutionPolicy Bypass -File (Join-Path $PSScriptRoot 'Abrir-Web.ps1') -NoBrowser
        if ($LASTEXITCODE -ne 0) { Write-Warning 'No se pudo reiniciar la web. Abrir Abrir-Web.cmd.' }
    }
}
& $WebPython -m scripts.respaldos restore --package $destination
if ($LASTEXITCODE -ne 0) { throw 'No se verificó la restauración. El respaldo se conserva para revisar.' }
& $WebPython -m scripts.respaldos package --package $destination
if ($LASTEXITCODE -ne 0) { throw 'No se pudo empaquetar el respaldo verificado.' }
Write-Output ('Paquete final verificado: '+$destination)
