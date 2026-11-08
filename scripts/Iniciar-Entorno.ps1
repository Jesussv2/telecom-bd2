. (Join-Path $PSScriptRoot 'Entorno.ps1')
function Test-DockerReady {
    $previousPreference = $ErrorActionPreference
    try {
        $ErrorActionPreference = 'Continue'
        & $DockerExe info --format '{{.ServerVersion}}' *> $null
        return ($LASTEXITCODE -eq 0)
    } finally { $ErrorActionPreference = $previousPreference }
}
if (-not (Test-DockerReady)) {
    $dockerDesktop = Join-Path $env:USERPROFILE 'AppData\Local\Programs\DockerDesktop\Docker Desktop.exe'
    Start-Process -FilePath $dockerDesktop -WindowStyle Hidden
    $ready = $false
    for ($i=0; $i -lt 60; $i++) {
        Start-Sleep -Seconds 2
        if (Test-DockerReady) { $ready = $true; break }
    }
    if (-not $ready) { throw 'Docker no termino de iniciar. Abre Docker Desktop y revisa su estado.' }
}
& $DockerExe start bd2-oracle | Out-Null
if ($LASTEXITCODE -ne 0) { throw 'No se pudo iniciar bd2-oracle.' }
$mongoConfig = Join-Path $RuntimeRoot 'config\mongod.cfg'
$mongoProcess = Get-CimInstance Win32_Process -Filter "Name='mongod.exe'" | Where-Object { $_.CommandLine -like "*$mongoConfig*" }
if (-not $mongoProcess) {
    $probe = [Net.Sockets.TcpListener]::new([Net.IPAddress]::Loopback,27018)
    try { $probe.Start() } finally { $probe.Stop() }
    Start-Process -FilePath 'C:\Program Files\MongoDB\Server\8.3\bin\mongod.exe' -ArgumentList @('--config',$mongoConfig) -WindowStyle Hidden
}
Write-Host 'Esperando a que las dos bases acepten conexiones...'
for ($i=0; $i -lt 60; $i++) {
    $status = & $PythonProject (Join-Path $PSScriptRoot 'verificar_entorno.py')
    if ($LASTEXITCODE -eq 0) { $status; exit 0 }
    Start-Sleep -Seconds 2
}
$status
throw 'Alguna base no termino de iniciar. Revisa los registros indicados en ENTORNO_INSTALADO.md.'
