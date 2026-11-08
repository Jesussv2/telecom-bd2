param([switch]$NoBrowser)
$ErrorActionPreference='Stop'
$root=Split-Path $PSScriptRoot
$runtime=Join-Path $env:USERPROFILE 'BD2-Tools'
if (-not (Test-Path -LiteralPath (Join-Path $root 'web\dist\index.html'))) { throw 'Compila primero la interfaz: npm run build en web.' }
$url='http://127.0.0.1:8770'
$ready=$false
try { $health=Invoke-RestMethod -Uri ($url+'/api/health') -TimeoutSec 2; $ready=($health.application -eq 'telecom-web') } catch {}
if (-not $ready) {
    $probe=[Net.Sockets.TcpListener]::new([Net.IPAddress]::Loopback,8770)
    try { $probe.Start() } finally { $probe.Stop() }
    & powershell.exe -NoProfile -ExecutionPolicy Bypass -File (Join-Path $PSScriptRoot 'Iniciar-Bases-Web.ps1')
    if ($LASTEXITCODE -ne 0) { throw 'No se pudieron iniciar las bases.' }
    $logs=Join-Path $runtime 'logs'
    New-Item -ItemType Directory -Force -Path $logs | Out-Null
    $arguments=@('-NoProfile','-ExecutionPolicy','Bypass','-File',('"'+(Join-Path $PSScriptRoot 'Servidor-Web.ps1')+'"'))
    $process=Start-Process -FilePath 'powershell.exe' -ArgumentList $arguments -WindowStyle Hidden -PassThru -RedirectStandardOutput (Join-Path $logs 'web.stdout.log') -RedirectStandardError (Join-Path $logs 'web.stderr.log')
    $process.Id | Set-Content -LiteralPath (Join-Path $runtime 'web-server.pid')
    for ($i=0;$i -lt 30;$i++) {
        Start-Sleep -Seconds 1
        try { $health=Invoke-RestMethod -Uri ($url+'/api/health') -TimeoutSec 2; if ($health.application -eq 'telecom-web') { $ready=$true; break } } catch {}
    }
}
if (-not $ready) { throw ('El servidor no inicio. Revisa '+(Join-Path $runtime 'logs\web.stderr.log')) }
Write-Output ('Aplicacion web lista: '+$url)
if (-not $NoBrowser) { Start-Process $url }
