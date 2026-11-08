$ErrorActionPreference='Stop'
$runtime=Join-Path $env:USERPROFILE 'BD2-Tools'
$pidFile=Join-Path $runtime 'web-server.pid'
if (-not (Test-Path -LiteralPath $pidFile)) { Write-Output 'No hay un servidor web registrado por el proyecto.'; exit 0 }
$serverId=[int](Get-Content -LiteralPath $pidFile)
$launcher=Get-CimInstance Win32_Process -Filter "ProcessId=$serverId"
$script=Join-Path $PSScriptRoot 'Servidor-Web.ps1'
if ($launcher) {
    if ($launcher.Name -ne 'powershell.exe' -or -not $launcher.CommandLine.Contains($script)) { throw 'El PID pertenece a otro proceso. No se detuvo.' }
    $snapshot=@(Get-CimInstance Win32_Process)
    $parents=@($serverId)
    $workers=@()
    for ($level=0;$level -lt 5;$level++) {
        $children=@($snapshot | Where-Object { $_.ParentProcessId -in $parents -and $_.Name -eq 'python.exe' -and $_.CommandLine -like '*-m uvicorn web_api.server:create_app*' })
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
