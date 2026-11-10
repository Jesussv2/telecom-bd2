# Funciones sin arranque automatico. El asistente y las pruebas las cargan por separado.
function Find-SetupApplication([string]$Name, [string[]]$Candidates) {
    $command = Get-Command $Name -CommandType Application -ErrorAction SilentlyContinue | Select-Object -First 1
    $paths = @($(if ($command) { $command.Source })) + @($Candidates)
    foreach ($path in ($paths | Select-Object -Unique)) {
        if ($path -and (Test-Path -LiteralPath $path -PathType Leaf)) { return $path }
    }
    return $null
}

function Get-SetupTools([string]$RuntimePath) {
    # Un lanzador instalado puede informar que falta 3.13 por stderr. Es un requisito faltante, no un fallo del asistente.
    $ErrorActionPreference = 'Continue'
    $configured = $null
    if ($RuntimePath -and (Test-Path -LiteralPath (Join-Path $RuntimePath 'config\runtime.json'))) {
        $configured = Get-Content -LiteralPath (Join-Path $RuntimePath 'config\runtime.json') -Raw | ConvertFrom-Json
    }
    $python = $null
    $launcher = Find-SetupApplication 'py.exe' @("$env:LOCALAPPDATA\Programs\Python\Launcher\py.exe", "$env:SystemRoot\py.exe")
    $pyCandidates = @()
    if ($launcher) {
        $found = & $launcher -3.13 -c 'import sys; print(sys.executable)' 2>$null
        if ($LASTEXITCODE -eq 0) { $pyCandidates += $found }
    }
    $pathPython = Find-SetupApplication 'python.exe' @()
    $pyCandidates += @($pathPython, "$env:LOCALAPPDATA\Programs\Python\Python313\python.exe", "$env:ProgramFiles\Python313\python.exe", "$env:SystemDrive\Python313\python.exe")
    foreach ($candidate in ($pyCandidates | Select-Object -Unique)) {
        if (-not $candidate -or $candidate -like '*\Microsoft\WindowsApps\*' -or -not (Test-Path -LiteralPath $candidate)) { continue }
        $version = & $candidate -c 'import sys,struct; print(sys.version_info.major,sys.version_info.minor,struct.calcsize(chr(80))*8,sep=chr(44))' 2>$null
        if ($LASTEXITCODE -eq 0 -and $version -eq '3,13,64') { $python = $candidate; break }
    }
    $node = $null
    $nodeCandidates = @((Find-SetupApplication 'node.exe' @()), "$env:ProgramFiles\nodejs\node.exe", "$env:LOCALAPPDATA\Programs\nodejs\node.exe")
    foreach ($candidate in ($nodeCandidates | Select-Object -Unique)) {
        if (-not $candidate -or -not (Test-Path -LiteralPath $candidate)) { continue }
        $version = & $candidate --version
        if ($LASTEXITCODE -eq 0 -and $version -match '^v\d+\.\d+\.\d+$' -and [version]$version.TrimStart('v') -ge [version]'22.14.0' -and (Test-Path -LiteralPath (Join-Path (Split-Path $candidate) 'npm.cmd'))) { $node = $candidate; break }
    }
    $docker = Find-SetupApplication 'docker.exe' @($configured.DockerExe, "$env:ProgramFiles\Docker\Docker\resources\bin\docker.exe", "$env:LOCALAPPDATA\Programs\DockerDesktop\resources\bin\docker.exe")
    $desktop = Find-SetupApplication 'Docker Desktop.exe' @($configured.DockerDesktopExe, "$env:ProgramFiles\Docker\Docker\Docker Desktop.exe", "$env:LOCALAPPDATA\Programs\DockerDesktop\Docker Desktop.exe")
    $mongoCandidates = @(Get-ChildItem -Path "$env:ProgramFiles\MongoDB\Server\8.*\bin\mongod.exe" -File -ErrorAction SilentlyContinue | Sort-Object FullName -Descending | Select-Object -ExpandProperty FullName)
    $mongo = $null
    foreach ($candidate in (@($configured.MongoExe, (Find-SetupApplication 'mongod.exe' @())) + $mongoCandidates)) {
        if (-not $candidate -or -not (Test-Path -LiteralPath $candidate)) { continue }
        $version = (& $candidate --version | Select-Object -First 1)
        if ($LASTEXITCODE -eq 0 -and $version -match 'v8\.') { $mongo = $candidate; break }
    }
    $toolsCandidates = @(Get-ChildItem -Path "$env:ProgramFiles\MongoDB\Tools\*\bin\mongorestore.exe" -File -ErrorAction SilentlyContinue | Select-Object -ExpandProperty FullName)
    if ($RuntimePath) { $toolsCandidates += @(Get-ChildItem -Path (Join-Path $RuntimePath 'tools') -Filter mongorestore.exe -Recurse -File -ErrorAction SilentlyContinue | Select-Object -ExpandProperty FullName) }
    $restore = Find-SetupApplication 'mongorestore.exe' $toolsCandidates
    @(
        [pscustomobject]@{ Name='Python 3.13 (64 bits)'; Key='python'; Path=$python; Package='Python.Python.3.13'; Extra=@('--architecture','x64','--scope','user') }
        [pscustomobject]@{ Name='Node.js y npm'; Key='node'; Path=$node; Package='OpenJS.NodeJS.22'; Extra=@() }
        [pscustomobject]@{ Name='Docker CLI'; Key='docker'; Path=$docker; Package='Docker.DockerDesktop'; Extra=@() }
        [pscustomobject]@{ Name='Docker Desktop'; Key='desktop'; Path=$desktop; Package='Docker.DockerDesktop'; Extra=@() }
        [pscustomobject]@{ Name='MongoDB Server 8'; Key='mongo'; Path=$mongo; Package='MongoDB.Server'; Extra=@('--version','8.3.4') }
        [pscustomobject]@{ Name='MongoDB Database Tools'; Key='restore'; Path=$restore; Package='MongoDB.DatabaseTools'; Extra=@() }
    )
}

function Get-SetupMissing($Tools, [bool]$WithBackup) {
    @($Tools | Where-Object { -not $_.Path -and ($WithBackup -or $_.Key -ne 'restore') })
}

function Assert-NewSetupTarget([string]$Target) {
    if ((Test-Path -LiteralPath $Target) -and @(Get-ChildItem -LiteralPath $Target -Force).Count) {
        throw 'Ya existe un perfil o datos en la carpeta de instalacion. No se reinstala. Usa Abrir-Web.cmd si Telecom ya esta instalado; si hubo un fallo, revisa el estado antes de continuar.'
    }
}

function Invoke-SetupPackages($Missing) {
    $winget = Find-SetupApplication 'winget.exe' @()
    if (-not $winget) { throw 'Falta WinGet. Instala o actualiza App Installer desde Microsoft Store y vuelve a abrir el asistente.' }
    foreach ($tool in ($Missing | Sort-Object Package -Unique)) {
        Write-Host ('Instalando requisito: ' + $tool.Name)
        $arguments = @('install','--id',$tool.Package,'--exact','--source','winget') + @($tool.Extra)
        & $winget @arguments
        if ($LASTEXITCODE -ne 0) { throw ('No termino la instalacion de ' + $tool.Name + '. Revisa el mensaje de WinGet; si solicita reinicio, reinicia y vuelve a abrir el asistente.') }
    }
    # Actualizar solo este proceso; conservar el PATH previo y no modificar el registro.
    $env:PATH = @([Environment]::GetEnvironmentVariable('Path','Machine'), [Environment]::GetEnvironmentVariable('Path','User'), $env:PATH) -join ';'
}

function Get-SetupDockerState([string]$Docker) {
    $previous = $ErrorActionPreference
    try {
        $ErrorActionPreference = 'Continue'
        $type = & $Docker info --format '{{.OSType}}' 2>$null
        if ($LASTEXITCODE -eq 0) { return (($type -join '').Trim()) }
        return 'stopped'
    } finally { $ErrorActionPreference = $previous }
}

function Start-SetupDocker([string]$Docker, [string]$Desktop) {
    $state = Get-SetupDockerState $Docker
    if ($state -eq 'windows') { throw 'Docker esta en modo Windows. Cambia a contenedores Linux en Docker Desktop.' }
    if ($state -eq 'linux') { return }
    Write-Host 'Iniciando Docker Desktop. Completa sus pantallas iniciales si aparecen.'
    Start-Process -FilePath $Desktop -WindowStyle Hidden
    for ($i = 0; $i -lt 60; $i++) {
        Start-Sleep -Seconds 3
        $state = Get-SetupDockerState $Docker
        if ($state -eq 'linux') { return }
        if ($state -eq 'windows') { throw 'Selecciona contenedores Linux en Docker Desktop y vuelve a abrir el asistente.' }
        if ($i % 5 -eq 0) { Write-Host 'Esperando el motor Linux de Docker...' }
    }
    throw 'Docker no esta listo. Revisa WSL/virtualizacion y cualquier reinicio pendiente. No se creo ningun perfil de Telecom. Consulta la preparacion de Windows en la guia detallada.'
}

function Assert-SetupPorts {
    foreach ($port in @(1521,27018,8770)) {
        $listener = [Net.Sockets.TcpListener]::new([Net.IPAddress]::Loopback,$port)
        try { $listener.Start() }
        catch { throw ('El puerto ' + $port + ' esta ocupado. Identifica la instalacion que lo usa antes de continuar.') }
        finally { $listener.Stop() }
    }
}
