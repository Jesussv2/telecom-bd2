param(
    [switch]$Comprobar,
    [switch]$SinRespaldo,
    [string]$PaqueteRespaldo,
    [string]$UsuarioInicial,
    [string]$NombreInicial,
    [string]$Directorio
)
$ErrorActionPreference = 'Stop'
$root = Split-Path $PSScriptRoot
. (Join-Path $PSScriptRoot 'instalacion_asistida.ps1')
try {
    Set-Location -LiteralPath $root
    if ($SinRespaldo -and $PaqueteRespaldo) { throw 'Selecciona respaldo de 900 registros o muestra de 450; no ambos.' }
    $target = if ($Directorio) { [IO.Path]::GetFullPath($Directorio) } elseif ($env:TELECOM_RUNTIME_ROOT) { [IO.Path]::GetFullPath($env:TELECOM_RUNTIME_ROOT) } else { Join-Path $env:USERPROFILE 'BD2-Tools' }
    Write-Host 'TELECOM - INSTALACION ASISTIDA'
    Write-Host ('Destino privado: ' + $target)
    Write-Host '[1/5] Revisando programas necesarios...'
    $tools = @(Get-SetupTools $target)
    $missing = @(Get-SetupMissing $tools (-not $SinRespaldo))
    foreach ($tool in $tools) {
        if ($SinRespaldo -and $tool.Key -eq 'restore') { continue }
        Write-Host ($(if ($tool.Path) { '[OK] ' } else { '[FALTA] ' }) + $tool.Name)
    }
    if ($Comprobar) {
        Write-Host 'Solo diagnostico: no se instalan programas, no se inicia Docker y no se crean perfiles.'
        if ((Test-Path -LiteralPath $target) -and @(Get-ChildItem -LiteralPath $target -Force).Count) { Write-Host '[AVISO] Hay una instalacion o datos previos en el destino.' }
        exit $(if ($missing.Count) { 1 } else { 0 })
    }
    Assert-NewSetupTarget $target
    if ($missing.Count) {
        Write-Host 'El asistente puede instalar los requisitos faltantes con WinGet. Windows puede pedir permisos o reinicio; WinGet muestra los acuerdos aplicables.'
        if ((Read-Host 'Instalar los programas faltantes? Escribe SI para continuar') -cne 'SI') { Write-Host 'Cancelado antes de instalar requisitos.'; exit 0 }
        Invoke-SetupPackages $missing
        $tools = @(Get-SetupTools $target)
        $missing = @(Get-SetupMissing $tools (-not $SinRespaldo))
        if ($missing.Count) { throw ('Aun faltan requisitos: ' + (($missing | ForEach-Object Name) -join ', ') + '. Cierra la terminal, completa cualquier reinicio y vuelve a abrir el asistente.') }
    }
    $paths = @{}
    foreach ($tool in $tools) { $paths[$tool.Key] = $tool.Path }
    $bins = @($paths['node'], $paths['docker'], $paths['restore']) | Where-Object { $_ } | ForEach-Object { Split-Path $_ }
    $env:PATH = (@($bins) + @($env:PATH)) -join ';'
    if (-not $SinRespaldo -and -not $PaqueteRespaldo) {
        Write-Host '[2/5] Selecciona el ZIP academico recibido de Jesus.'
        Add-Type -AssemblyName System.Windows.Forms
        $picker = New-Object System.Windows.Forms.OpenFileDialog
        $picker.Title = 'Selecciona el respaldo academico de Telecom (900 registros)'
        $picker.Filter = 'Paquete ZIP (*.zip)|*.zip'
        try {
            if ($picker.ShowDialog() -ne [System.Windows.Forms.DialogResult]::OK) { Write-Host 'Cancelado. No se creo el perfil ni se iniciaron bases.'; exit 0 }
            $PaqueteRespaldo = $picker.FileName
        } finally { $picker.Dispose() }
    }
    if (-not $UsuarioInicial) { $UsuarioInicial = Read-Host 'Tu usuario personal (ejemplo: fabrizio.castillo)' }
    if (-not $NombreInicial) { $NombreInicial = Read-Host 'Tu nombre completo' }
    if ($UsuarioInicial -notmatch '^[a-z][a-z0-9._-]{2,59}$' -or $NombreInicial.Length -lt 2 -or $NombreInicial.Length -gt 120) { throw 'Usuario: 3 a 60 caracteres, empieza con letra minuscula y usa letras, numeros, punto, guion o guion bajo. Nombre: 2 a 120 caracteres.' }
    $arguments = @('-NoProfile','-ExecutionPolicy','Bypass','-File',(Join-Path $PSScriptRoot 'Instalar-Telecom.ps1'),'-Directorio',$target,'-PythonBase',$paths['python'],'-MongoServidor',$paths['mongo'])
    if (-not $SinRespaldo) { $arguments += @('-PaqueteRespaldo',$PaqueteRespaldo) }
    Write-Host '[3/5] Comprobando herramientas y validez del respaldo antes de preparar el perfil...'
    & powershell.exe @arguments -Modo Comprobar
    if ($LASTEXITCODE -ne 0) { throw 'La comprobacion previa fallo. No se inicia la instalacion.' }
    Start-SetupDocker $paths['docker'] $paths['desktop']
    Assert-SetupPorts
    # Comprobar recursos existentes antes de que el instalador genere el perfil.
    $docker = $paths['docker']
    foreach ($resource in @(@('container','bd2-oracle'), @('volume','bd2-oracle-data'))) {
        $previous = $ErrorActionPreference
        try {
            $ErrorActionPreference = 'Continue'
            & $docker $resource[0] inspect $resource[1] *> $null
            if ($LASTEXITCODE -eq 0) { throw ('Ya existe ' + $resource[1] + '. No se reemplaza. Revisa la instalacion previa.') }
        } finally { $ErrorActionPreference = $previous }
    }
    Write-Host '[4/5] Instalando dependencias, bases y aplicacion. Espera sin cerrar esta ventana...'
    & powershell.exe @arguments -Modo Instalar -UsuarioInicial $UsuarioInicial -NombreInicial $NombreInicial
    if ($LASTEXITCODE -ne 0) { throw 'La instalacion no termino. Conserva el perfil y revisa el mensaje anterior; no borres datos para repetirla.' }
    Write-Host '[5/5] Instalacion terminada. Abriendo Telecom...'
    Start-Process 'http://127.0.0.1:8770/'
    Write-Host 'Consulta tu clave inicial con Ver-Accesos-Web.cmd y cambiala al ingresar.'
    if ($Directorio) { Write-Host ('Elegiste un destino personalizado. Configura TELECOM_RUNTIME_ROOT=' + $target + ' antes de usar los accesos diarios.') }
    exit 0
} catch {
    Write-Host ('No se completo: ' + $_.Exception.Message)
    Write-Host 'Consulta docs/INSTALAR_DESDE_GITHUB.md. Conserva los datos de una instalacion anterior.'
    exit 1
}
