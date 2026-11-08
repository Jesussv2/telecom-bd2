$ErrorActionPreference='Stop'
. (Join-Path $PSScriptRoot 'Entorno-Web.ps1')
. (Join-Path $PSScriptRoot 'Entorno.ps1') -Admin
Set-Location -LiteralPath (Split-Path $PSScriptRoot)
$config=Join-Path $RuntimeRoot 'config\mongod.cfg'
$existing=@(Get-CimInstance Win32_Process -Filter "Name='mongod.exe'" | Where-Object { $_.CommandLine -like "*$config*" })
if ($existing.Count -ne 1) { throw 'Se esperaba una única instancia MongoDB del proyecto; no se modificó ningún proceso.' }
foreach ($step in @('snapshot','configure','shutdown')) {
    & $WebPython -m scripts.preparar_auditoria $step
    if ($LASTEXITCODE -ne 0) { throw "Falló la preparación: $step" }
}
for ($i=0;$i -lt 20;$i++) {
    if (-not (Get-Process -Id $existing[0].ProcessId -ErrorAction SilentlyContinue)) { break }
    Start-Sleep -Milliseconds 250
}
$running=@(Get-CimInstance Win32_Process -Filter "Name='mongod.exe'" | Where-Object { $_.CommandLine -like "*$config*" })
if (-not $running.Count) {
    Start-Process -FilePath 'C:\Program Files\MongoDB\Server\8.3\bin\mongod.exe' -ArgumentList @('--config',$config) -WindowStyle Hidden
}
Start-Sleep -Seconds 3
& $WebPython -m scripts.preparar_auditoria apply
if ($LASTEXITCODE -ne 0) { throw 'No se completó la preparación de auditoría.' }
