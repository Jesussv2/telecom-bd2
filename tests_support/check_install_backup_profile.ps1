param([Parameter(Mandatory=$true)][string]$Paquete)
$ErrorActionPreference='Stop'
$root=Split-Path $PSScriptRoot
. (Join-Path $root 'scripts\Rutas.ps1')
$sourceToolBins=@(Get-ChildItem -LiteralPath (Join-Path $RuntimeRoot 'tools') -Directory -Recurse -Filter bin -ErrorAction SilentlyContinue | Select-Object -ExpandProperty FullName)
$env:PATH=(@($sourceToolBins)+@($env:PATH)) -join ';'
$sourceCredentials=Join-Path $RuntimeRoot 'config\credentials.xml'
$sourceHash=(Get-FileHash -LiteralPath $sourceCredentials -Algorithm SHA256).Hash
$packagePath=(Resolve-Path -LiteralPath $Paquete).Path
$packageHash=(Get-FileHash -LiteralPath $packagePath -Algorithm SHA256).Hash
$target=Join-Path $root ('tmp\install_backup_profile_'+[Guid]::NewGuid().ToString('N'))
$good=Join-Path $target 'runtime'
$bad=Join-Path $target 'rejected'
New-Item -ItemType Directory -Path $target | Out-Null
try {
    & powershell.exe -NoProfile -ExecutionPolicy Bypass -File (Join-Path $root 'scripts\Instalar-Telecom.ps1') -Modo Preparar -Directorio $good -UsuarioInicial persona.prueba -NombreInicial 'Persona de prueba' -PaqueteRespaldo $packagePath
    if($LASTEXITCODE -ne 0){throw 'No se preparo el perfil con respaldo.'}
    $marker=Get-Content -LiteralPath (Join-Path $good 'config\installation.json') -Raw | ConvertFrom-Json
    if($marker.stage -ne 'PREPARADO' -or $marker.backup.oracle_business_rows -ne 540 -or $marker.backup.mongo_business_documents -ne 360){throw 'Marca de instalacion inesperada.'}
    # La lectura del entorno privado se mantiene dentro del proceso; solo salen los nombres.
    $previousRuntime=$env:TELECOM_RUNTIME_ROOT
    try {
        $env:TELECOM_RUNTIME_ROOT=$good
        . (Join-Path $root 'scripts\Entorno-Web.ps1')
        $accountNames=@(($env:WEB_LOGIN_CONFIG | ConvertFrom-Json).PSObject.Properties.Name)
        if($accountNames.Count -ne 1 -or $accountNames[0] -ne 'persona.prueba'){throw 'La instalacion nueva no tiene exclusivamente su cuenta personal.'}
    } finally {$env:TELECOM_RUNTIME_ROOT=$previousRuntime}
    $corrupt=Join-Path $target 'invalido.zip'
    [IO.File]::WriteAllText($corrupt,'No es un respaldo')
    $oldPreference=$ErrorActionPreference
    try {
        $ErrorActionPreference='Continue'
        $ignored=& powershell.exe -NoProfile -ExecutionPolicy Bypass -File (Join-Path $root 'scripts\Instalar-Telecom.ps1') -Modo Preparar -Directorio $bad -UsuarioInicial persona.prueba -NombreInicial 'Persona de prueba' -PaqueteRespaldo $corrupt 2>&1
        $rejected=$LASTEXITCODE -ne 0
    } finally {$ErrorActionPreference=$oldPreference}
    $result=[ordered]@{status='VERIFICADO';profile_prepared=$marker.stage;business_records=900;personal_account_only=$true;corrupt_package_rejected_before_profile=($rejected -and -not(Test-Path -LiteralPath $bad));source_credentials_unchanged=((Get-FileHash -LiteralPath $sourceCredentials -Algorithm SHA256).Hash -eq $sourceHash);source_package_unchanged=((Get-FileHash -LiteralPath $packagePath -Algorithm SHA256).Hash -eq $packageHash);engines_created=$false;second_machine_tested=$false}
    if(-not $result.source_credentials_unchanged -or -not $result.source_package_unchanged -or -not $result.corrupt_package_rejected_before_profile){throw 'No se cumplieron las garantias del perfil con respaldo.'}
    $result | ConvertTo-Json | Set-Content -LiteralPath (Join-Path $root 'docs\validacion_perfil_respaldo.json') -Encoding UTF8
    $result | ConvertTo-Json
} finally {
    $resolved=[IO.Path]::GetFullPath($target)
    $allowed=[IO.Path]::GetFullPath((Join-Path $root 'tmp'))+[IO.Path]::DirectorySeparatorChar
    if(-not $resolved.StartsWith($allowed,[StringComparison]::OrdinalIgnoreCase)){throw 'Limpieza fuera del destino de ensayo rechazada.'}
    Remove-Item -LiteralPath $resolved -Recurse -Force
}
