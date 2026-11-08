$ErrorActionPreference='Stop'
$root=Split-Path $PSScriptRoot
. (Join-Path $root 'scripts\Rutas.ps1')
$original=Join-Path $RuntimeRoot 'config\credentials.xml'
$before=(Get-FileHash -LiteralPath $original -Algorithm SHA256).Hash
$target=Join-Path $root ('tmp\installation_'+[Guid]::NewGuid().ToString('N'))
$results=Join-Path $root 'evidencias\correcciones_operacion'
New-Item -ItemType Directory -Path $results -Force | Out-Null
foreach($suffix in @('a','b')){
    & powershell.exe -NoProfile -ExecutionPolicy Bypass -File (Join-Path $root 'scripts\Instalar-Telecom.ps1') -Modo Preparar -Directorio (Join-Path $target $suffix) -UsuarioInicial persona.prueba -NombreInicial 'Persona de prueba'
    if($LASTEXITCODE -ne 0){throw 'No se preparó el perfil de prueba.'}
}
$a=Import-Clixml -LiteralPath (Join-Path $target 'a\config\credentials.xml')
$b=Import-Clixml -LiteralPath (Join-Path $target 'b\config\credentials.xml')
$independent=$true
foreach($field in $a.PSObject.Properties.Name){
    if([Net.NetworkCredential]::new('',$a.$field).Password -eq [Net.NetworkCredential]::new('',$b.$field).Password){$independent=$false}
}
$settings=Get-Content -LiteralPath (Join-Path $target 'a\config\runtime.json') -Raw | ConvertFrom-Json
$marker=Get-Content -LiteralPath (Join-Path $target 'a\config\installation.json') -Raw | ConvertFrom-Json
$same=(Get-FileHash -LiteralPath $original -Algorithm SHA256).Hash -eq $before
$report=[ordered]@{status='VERIFICADO';profiles_prepared=2;unique_credentials=$independent;source_credentials_unchanged=$same;initial_user=$settings.InitialUsername;demo_first_change=$settings.DemoInitialChange;stage=$marker.stage;engines_created=$false;second_machine_tested=$false}
if(-not $same -or -not $independent -or $marker.stage -ne 'PREPARADO'){throw 'La preparación de perfiles no pasó la comprobación.'}
$report | ConvertTo-Json | Set-Content -LiteralPath (Join-Path $results 'instalacion_perfiles.json') -Encoding UTF8
# Solo se eliminan los dos perfiles efímeros creados por esta comprobación.
$resolved=[IO.Path]::GetFullPath($target)
$expected=[IO.Path]::GetFullPath((Join-Path $root 'tmp'))+[IO.Path]::DirectorySeparatorChar
if(-not $resolved.StartsWith($expected,[StringComparison]::OrdinalIgnoreCase)){throw 'Limpieza fuera de la carpeta de pruebas rechazada.'}
Remove-Item -LiteralPath $resolved -Recurse -Force
$report | ConvertTo-Json
