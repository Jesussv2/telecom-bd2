# Ampliación única de la carga inicial de 30 a 60 por módulo.
$ErrorActionPreference='Stop'
. (Join-Path $PSScriptRoot 'Entorno-Web.ps1')
. (Join-Path $PSScriptRoot 'Entorno.ps1') -Admin
Set-Location -LiteralPath (Split-Path $PSScriptRoot)
$running=$false
try { $health=Invoke-RestMethod 'http://127.0.0.1:8770/api/health' -TimeoutSec 2; $running=$health.application -eq 'telecom-web' } catch {}
try {
    if ($running) {
        & powershell.exe -NoProfile -ExecutionPolicy Bypass -File (Join-Path $PSScriptRoot 'Detener-Web.ps1')
        if ($LASTEXITCODE -ne 0) { throw 'No se pudo pausar la web.' }
    }
    $destination=Join-Path (Get-Location) ('exportaciones\antes_duplicacion_'+(Get-Date).ToUniversalTime().ToString('yyyyMMddTHHmmssZ'))
    & $WebPython -m scripts.respaldos export --package $destination
    if ($LASTEXITCODE -ne 0) { throw 'No se completó el respaldo; no se duplicaron registros.' }
    & $WebPython -m scripts.respaldos verify-files --package $destination
    if ($LASTEXITCODE -ne 0) { throw 'Respaldo no verificado; no se duplicaron registros.' }
    & $WebPython -m scripts.duplicar_muestras
    if ($LASTEXITCODE -ne 0) { throw 'La ampliación no terminó. Revisar evidencias/duplicacion antes de reintentar.' }
} finally {
    if ($running) { & powershell.exe -NoProfile -ExecutionPolicy Bypass -File (Join-Path $PSScriptRoot 'Abrir-Web.ps1') -NoBrowser }
}
