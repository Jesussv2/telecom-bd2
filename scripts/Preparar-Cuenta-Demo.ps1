$ErrorActionPreference='Stop'
. (Join-Path $PSScriptRoot 'Entorno.ps1')
Set-Location -LiteralPath (Split-Path $PSScriptRoot)
$backup=(Get-Content -LiteralPath '.\exportaciones\identidades_privadas\ultimo.txt' -Raw).Trim()
$base=[IO.Path]::GetFullPath((Join-Path (Get-Location) 'exportaciones\identidades_privadas'))+[IO.Path]::DirectorySeparatorChar
$target=[IO.Path]::GetFullPath($backup)
if(-not $target.StartsWith($base,[StringComparison]::OrdinalIgnoreCase)){throw 'Ruta de respaldo privado no permitida.'}
$manifest=Get-Content -LiteralPath (Join-Path $target 'manifiesto.json') -Raw | ConvertFrom-Json
if($manifest.status -ne 'RESTAURACION_VERIFICADA'){throw 'Se necesita un respaldo privado verificado.'}
$path=Join-Path $RuntimeRoot 'config\credentials.xml'
$credentials=Import-Clixml -LiteralPath $path
if(-not $credentials.PSObject.Properties['WebLuciaDemo']){
    $previous=Join-Path $target 'configuracion_previa.dpapi.xml'
    if(Test-Path -LiteralPath $previous){throw 'La copia de configuración previa ya existe; no se reemplaza.'}
    Copy-Item -LiteralPath $path -Destination $previous
    $credentials | Add-Member -NotePropertyName WebLuciaDemo -NotePropertyValue (ConvertTo-SecureString ('Demo'+[Guid]::NewGuid().ToString('N')) -AsPlainText -Force)
    $credentials | Export-Clixml -LiteralPath ($path+'.new')
    $check=Import-Clixml -LiteralPath ($path+'.new')
    if($check.WebLuciaDemo -isnot [Security.SecureString]){throw 'No se guardó la clave cifrada.'}
    Move-Item -LiteralPath ($path+'.new') -Destination $path -Force
}
. (Join-Path $PSScriptRoot 'Entorno-Web.ps1')
& $WebPython -m scripts.preparar_cuenta_demo
if($LASTEXITCODE -ne 0){throw 'No se preparó la cuenta ficticia.'}
Write-Host 'Cuenta ficticia lucia.demo preparada. Consulta su clave inicial localmente con Ver-Accesos-Web.cmd.'
