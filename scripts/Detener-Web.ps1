$ErrorActionPreference='Stop'
. (Join-Path $PSScriptRoot 'Rutas.ps1')
$runtime=$RuntimeRoot
$pidFile=Join-Path $runtime 'web-server.pid'
if (-not (Test-Path -LiteralPath $pidFile)) { Write-Output 'No hay un servidor web registrado por el proyecto.'; exit 0 }
$serverId=[int](Get-Content -LiteralPath $pidFile)
$launcher=Get-CimInstance Win32_Process -Filter "ProcessId=$serverId"
$script=Join-Path $PSScriptRoot 'Servidor-Web.ps1'
if ($launcher) {
    if ($launcher.Name -ne 'powershell.exe' -or -not $launcher.CommandLine.Contains($script)) { throw 'El PID pertenece a otro proceso. No se detuvo.' }
    $statePath=Join-Path $runtime 'server\supervisor.json'
    if(Test-Path -LiteralPath $statePath){
        $state=Get-Content -LiteralPath $statePath -Raw | ConvertFrom-Json
        if($state.project_root -ne (Split-Path $PSScriptRoot)){throw 'El supervisor pertenece a otro proyecto.'}
        $supervisor=Get-CimInstance Win32_Process -Filter ('ProcessId='+[int]$state.supervisor_pid)
        $owned=$supervisor -and $supervisor.ParentProcessId -eq $serverId
        if($supervisor -and -not $owned){
            $pythonLauncher=Get-CimInstance Win32_Process -Filter ('ProcessId='+[int]$supervisor.ParentProcessId)
            $owned=$pythonLauncher -and $pythonLauncher.ParentProcessId -eq $serverId -and $pythonLauncher.Name -eq 'python.exe' -and $pythonLauncher.CommandLine -like '*-m scripts.supervisor*'
        }
        if($supervisor -and $owned -and $supervisor.CommandLine -like '*-m scripts.supervisor*'){
            if($state.instance -notmatch '^[a-f0-9]{32}$'){throw 'Identificador de supervisor invalido.'}
            New-Item -ItemType File -Force -Path (Join-Path (Split-Path $statePath) ('stop_'+$state.instance+'.request')) | Out-Null
            for($i=0;$i -lt 160;$i++){
                if(-not(Get-Process -Id $supervisor.ProcessId -ErrorAction SilentlyContinue)){break}
                Start-Sleep -Milliseconds 250
            }
        }
    }
    $snapshot=@(Get-CimInstance Win32_Process)
    $parents=@($serverId)
    $workers=@()
    for ($level=0;$level -lt 5;$level++) {
        $children=@($snapshot | Where-Object { $_.ParentProcessId -in $parents -and $_.Name -eq 'python.exe' -and ($_.CommandLine -like '*-m uvicorn web_api.server:create_app*' -or $_.CommandLine -like '*-m scripts.supervisor*' -or $_.CommandLine -like '*-m scripts.web_process*') })
        if (-not $children.Count) { break }
        $workers += $children
        $parents=@($children.ProcessId)
    }
    [array]::Reverse($workers)
    foreach ($worker in $workers) { Stop-Process -Id $worker.ProcessId -Force -ErrorAction SilentlyContinue }
    $launcher=Get-CimInstance Win32_Process -Filter "ProcessId=$serverId"
    if ($launcher -and $launcher.CommandLine.Contains($script)) { Stop-Process -Id $serverId -Force }
}
Remove-Item -LiteralPath $pidFile
Write-Output 'Servidor web detenido. Las bases y la aplicacion de escritorio siguen disponibles.'
