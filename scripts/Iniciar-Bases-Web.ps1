$ErrorActionPreference='Stop'
. (Join-Path $PSScriptRoot 'Entorno-Web.ps1')
function Test-LocalPort([int]$Port) {
    $client=[Net.Sockets.TcpClient]::new()
    try {
        $task=$client.ConnectAsync('127.0.0.1',$Port)
        if (-not $task.Wait(1200)) { return $false }
        return $client.Connected
    } catch { return $false } finally { $client.Dispose() }
}
if (-not (Test-LocalPort 1521)) {
    & powershell.exe -NoProfile -ExecutionPolicy Bypass -File (Join-Path $PSScriptRoot 'Iniciar-Entorno.ps1')
    exit $LASTEXITCODE
}
if (-not (Test-LocalPort 27018)) {
    $config=Join-Path $RuntimeRoot 'config\mongod.cfg'
    $existing=Get-CimInstance Win32_Process -Filter "Name='mongod.exe'" | Where-Object { $_.CommandLine -like "*$config*" }
    if (-not $existing) {
        Start-Process -FilePath 'C:\Program Files\MongoDB\Server\8.3\bin\mongod.exe' -ArgumentList @('--config',$config) -WindowStyle Hidden
    }
}
for ($i=0;$i -lt 15;$i++) {
    & $WebPython (Join-Path $PSScriptRoot 'verificar_entorno.py') *> $null
    if ($LASTEXITCODE -eq 0) { Write-Output 'Oracle y MongoDB del proyecto disponibles.'; exit 0 }
    Start-Sleep -Seconds 1
}
throw 'No se pudieron verificar las bases locales. Revisa ENTORNO_INSTALADO.md.'
