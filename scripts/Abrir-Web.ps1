param([switch]$NoBrowser)
$ErrorActionPreference='Stop'
$root=Split-Path $PSScriptRoot
. (Join-Path $PSScriptRoot 'Rutas.ps1')
$runtime=$RuntimeRoot
$serverFolder=Join-Path $RuntimeRoot 'server'
New-Item -ItemType Directory -Force -Path $serverFolder | Out-Null
$startLock=Join-Path $serverFolder 'start.lock'
if(Test-Path -LiteralPath $startLock){
    $previousId=[int](Get-Content -LiteralPath $startLock -Raw)
    if(Get-Process -Id $previousId -ErrorAction SilentlyContinue){throw 'Ya hay un arranque en curso. Espera a que termine.'}
    Remove-Item -LiteralPath $startLock
}
$startStream=[IO.File]::Open($startLock,[IO.FileMode]::CreateNew,[IO.FileAccess]::Write,[IO.FileShare]::Read)
$bytes=[Text.Encoding]::ASCII.GetBytes([string]$PID);$startStream.Write($bytes,0,$bytes.Length);$startStream.Flush()
try {
if (-not (Test-Path -LiteralPath (Join-Path $root 'web\dist\index.html'))) { throw 'Compila primero la interfaz: npm run build en web.' }
$url='http://127.0.0.1:'+$WebPort
$ready=$false
try { $health=Invoke-RestMethod -Uri ($url+'/api/ready') -TimeoutSec 2; $ready=($health.application -eq 'telecom-web' -and $health.status -eq 'ready') } catch {}
if (-not $ready) {
    $live=$false
    try{$health=Invoke-RestMethod -Uri ($url+'/api/health') -TimeoutSec 2;$live=$health.application -eq 'telecom-web'}catch{}
    if(-not $live){
    $probe=[Net.Sockets.TcpListener]::new([Net.IPAddress]::Loopback,$WebPort)
    try { $probe.Start() } finally { $probe.Stop() }
    & powershell.exe -NoProfile -ExecutionPolicy Bypass -File (Join-Path $PSScriptRoot 'Iniciar-Bases-Web.ps1')
    if ($LASTEXITCODE -ne 0) { throw 'No se pudieron iniciar las bases.' }
    $supervisorLock=Join-Path $serverFolder 'supervisor.lock'
    if(Test-Path -LiteralPath $supervisorLock){
        $previous=Get-Content -LiteralPath (Join-Path $serverFolder 'supervisor.json') -Raw | ConvertFrom-Json
        if($previous.project_root -ne $root){throw 'El supervisor pertenece a otro proyecto.'}
        if(Get-Process -Id ([int]$previous.supervisor_pid) -ErrorAction SilentlyContinue){throw 'El supervisor sigue activo; revisa Estado-Web.cmd.'}
        if($previous.child_pid -and (Get-Process -Id ([int]$previous.child_pid) -ErrorAction SilentlyContinue)){throw 'El servidor hijo sigue activo; revisa Estado-Web.cmd.'}
        if((Get-Content -LiteralPath $supervisorLock -Raw) -ne $previous.instance){throw 'El bloqueo no coincide con el supervisor registrado.'}
        Remove-Item -LiteralPath $supervisorLock
    }
    $logs=Join-Path $runtime 'logs'
    New-Item -ItemType Directory -Force -Path $logs | Out-Null
    $arguments=@('-NoProfile','-ExecutionPolicy','Bypass','-File',('"'+(Join-Path $PSScriptRoot 'Servidor-Web.ps1')+'"'))
    $process=Start-Process -FilePath 'powershell.exe' -ArgumentList $arguments -WindowStyle Hidden -PassThru -RedirectStandardOutput (Join-Path $logs 'web.stdout.log') -RedirectStandardError (Join-Path $logs 'web.stderr.log')
    $process.Id | Set-Content -LiteralPath (Join-Path $runtime 'web-server.pid')
    }
    for ($i=0;$i -lt 45;$i++) {
        Start-Sleep -Seconds 1
        try { $health=Invoke-RestMethod -Uri ($url+'/api/ready') -TimeoutSec 2; if ($health.application -eq 'telecom-web' -and $health.status -eq 'ready') { $ready=$true; break } } catch {}
    }
}
if (-not $ready) { throw ('El servidor no inicio. Revisa '+(Join-Path $runtime 'logs\web.stderr.log')) }
Write-Output ('Aplicacion web lista y dependencias verificadas: '+$url)
if (-not $NoBrowser) { Start-Process $url }

} finally {$startStream.Dispose();Remove-Item -LiteralPath $startLock -ErrorAction SilentlyContinue}
