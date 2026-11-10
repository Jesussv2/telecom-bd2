# Pruebas sin instalar programas, abrir Docker ni acceder a bases de negocio.
$ErrorActionPreference = 'Stop'
$root = Split-Path $PSScriptRoot
. (Join-Path $root 'scripts\instalacion_asistida.ps1')
$sandbox = Join-Path $root ('tmp\asistente_' + [Guid]::NewGuid().ToString('N'))
New-Item -ItemType Directory -Path $sandbox | Out-Null
$passed = 0
function Assert-SetupTest([bool]$Condition, [string]$Message) {
    if (-not $Condition) { throw $Message }
    $script:passed++
}
try {
    $tools = @(
        [pscustomobject]@{Key='python';Path='disponible'},
        [pscustomobject]@{Key='restore';Path=$null}
    )
    Assert-SetupTest (@(Get-SetupMissing $tools $true).Count -eq 1) 'El respaldo debe exigir mongorestore.'
    Assert-SetupTest (@(Get-SetupMissing $tools $false).Count -eq 0) 'La muestra sin respaldo no debe exigir mongorestore.'
    $profile = Join-Path $sandbox 'perfil'
    New-Item -ItemType Directory -Path $profile | Out-Null
    $sentinel = Join-Path $profile 'conservar.txt'
    Set-Content -LiteralPath $sentinel -Value 'Datos de prueba que deben conservarse'
    $hash = (Get-FileHash -LiteralPath $sentinel).Hash
    $rejected = $false
    try { Assert-NewSetupTarget $profile } catch { $rejected = $true }
    Assert-SetupTest $rejected 'Un destino ocupado debe rechazarse.'
    Assert-SetupTest ((Get-FileHash -LiteralPath $sentinel).Hash -eq $hash) 'El rechazo no debe alterar archivos.'
    Assert-NewSetupTarget (Join-Path $sandbox 'nuevo')
    Assert-SetupTest (-not (Test-Path -LiteralPath (Join-Path $sandbox 'nuevo'))) 'La comprobacion no debe crear el destino.'

    $script:fakeWinget = Join-Path $sandbox 'winget.ps1'
    $script:trace = Join-Path $sandbox 'winget.jsonl'
    @'
Add-Content -LiteralPath $env:TELECOM_SETUP_TEST_TRACE -Value (ConvertTo-Json -InputObject @($args) -Compress)
$global:LASTEXITCODE = if ($env:TELECOM_SETUP_TEST_FAIL -eq '1') { 17 } else { 0 }
'@ | Set-Content -LiteralPath $script:fakeWinget
    $env:TELECOM_SETUP_TEST_TRACE = $script:trace
    # Sustituye solo la busqueda del ejecutable; las decisiones reales siguen ejecutandose.
    function Find-SetupApplication { param($Name,$Candidates) return $script:fakeWinget }
    $missing = @(
        [pscustomobject]@{Name='CLI';Package='Docker.DockerDesktop';Extra=@()},
        [pscustomobject]@{Name='Desktop';Package='Docker.DockerDesktop';Extra=@()}
    )
    Invoke-SetupPackages $missing
    $calls = @(Get-Content -LiteralPath $script:trace)
    Assert-SetupTest ($calls.Count -eq 1) 'Docker debe instalarse una sola vez aunque falten CLI y Desktop.'
    $arguments = $calls[0] | ConvertFrom-Json
    Assert-SetupTest (($arguments -join ' ') -eq 'install --id Docker.DockerDesktop --exact --source winget') 'Solo se debe invocar el paquete autorizado con coincidencia exacta.'
    $env:TELECOM_SETUP_TEST_FAIL = '1'
    $rejected = $false
    try { Invoke-SetupPackages $missing } catch { $rejected = $true }
    Assert-SetupTest $rejected 'Un fallo de WinGet debe detener el asistente.'

    # Diagnostico y perfil existente a traves del punto de entrada real, con requisitos simulados.
    $entry = Join-Path $sandbox 'Instalar-Facil.ps1'
    Copy-Item -LiteralPath (Join-Path $root 'scripts\Instalar-Facil.ps1') -Destination $entry
    @'
function Get-SetupTools { @([pscustomobject]@{Name='Python simulado';Key='python';Path='listo'}) }
function Get-SetupMissing { @() }
function Assert-NewSetupTarget { throw 'DESTINO_EXISTENTE_RECHAZADO' }
function Invoke-SetupPackages { throw 'NO_DEBE_INSTALAR_PROGRAMAS' }
function Start-SetupDocker { throw 'NO_DEBE_INICIAR_DOCKER' }
'@ | Set-Content -LiteralPath (Join-Path $sandbox 'instalacion_asistida.ps1')
    $diagnostic = & powershell.exe -NoProfile -ExecutionPolicy Bypass -File $entry -Comprobar -Directorio $profile
    Assert-SetupTest ($LASTEXITCODE -eq 0) 'El diagnostico debe terminar sin iniciar instalaciones.'
    Assert-SetupTest (-not (Test-Path -LiteralPath (Join-Path $profile 'config'))) 'El diagnostico no debe crear perfiles.'
    $blocked = & powershell.exe -NoProfile -ExecutionPolicy Bypass -File $entry -Directorio $profile -UsuarioInicial prueba.personal -NombreInicial 'Persona de prueba'
    Assert-SetupTest ($LASTEXITCODE -eq 1 -and ($blocked -join ' ') -like '*DESTINO_EXISTENTE_RECHAZADO*') 'El asistente debe detenerse antes de pedir respaldo o iniciar programas sobre un perfil existente.'
    @'
function Get-SetupTools {
    foreach ($key in @('python','node','docker','desktop','mongo','restore')) {
        [pscustomobject]@{Name=$key;Key=$key;Path=(Join-Path $PSScriptRoot 'simulado.exe')}
    }
}
function Get-SetupMissing { @() }
function Assert-NewSetupTarget { }
function Start-SetupDocker { throw 'DOCKER_NO_DEBE_ARRANCAR_CON_RESPALDO_RECHAZADO' }
'@ | Set-Content -LiteralPath (Join-Path $sandbox 'instalacion_asistida.ps1')
    'exit 9' | Set-Content -LiteralPath (Join-Path $sandbox 'Instalar-Telecom.ps1')
    $rejectedBackup = & powershell.exe -NoProfile -ExecutionPolicy Bypass -File $entry -Directorio (Join-Path $sandbox 'sin_crear') -PaqueteRespaldo 'respaldo-rechazado.zip' -UsuarioInicial prueba.personal -NombreInicial 'Persona de prueba'
    Assert-SetupTest ($LASTEXITCODE -eq 1 -and ($rejectedBackup -join ' ') -like '*La comprobacion previa fallo*') 'Un respaldo rechazado debe detener el flujo antes de arrancar Docker.'
    Assert-SetupTest (-not (Test-Path -LiteralPath (Join-Path $sandbox 'sin_crear'))) 'Un respaldo rechazado no debe crear un perfil.'
    Write-Output ('Pruebas de instalacion asistida aprobadas: ' + $passed)
} finally {
    Remove-Item Env:TELECOM_SETUP_TEST_TRACE -ErrorAction SilentlyContinue
    Remove-Item Env:TELECOM_SETUP_TEST_FAIL -ErrorAction SilentlyContinue
    $resolved = [IO.Path]::GetFullPath($sandbox)
    $allowed = [IO.Path]::GetFullPath((Join-Path $root 'tmp')) + [IO.Path]::DirectorySeparatorChar
    if (-not $resolved.StartsWith($allowed,[StringComparison]::OrdinalIgnoreCase)) { throw 'Limpieza fuera del directorio de ensayo.' }
    Remove-Item -LiteralPath $resolved -Recurse -Force
}
