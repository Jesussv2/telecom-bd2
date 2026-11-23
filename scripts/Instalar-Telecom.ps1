param(
    [ValidateSet('Comprobar','Preparar','Instalar')][string]$Modo='Comprobar',
    [string]$Directorio,
    [string]$PythonBase,
    [string]$MongoServidor,
    [string]$UsuarioInicial,
    [string]$NombreInicial,
    [string]$PaqueteRespaldo
)
$ErrorActionPreference='Stop'
if($Directorio){$env:TELECOM_RUNTIME_ROOT=[IO.Path]::GetFullPath($Directorio)}
. (Join-Path $PSScriptRoot 'Rutas.ps1')
$root=Split-Path $PSScriptRoot
Set-Location -LiteralPath $root
$python=Find-TelecomExecutable $PythonBase 'python.exe' @()
if($MongoServidor){$MongoExe=Find-TelecomExecutable $MongoServidor 'mongod.exe' @()}
$node=Get-Command node.exe -ErrorAction SilentlyContinue
$npm=Get-Command npm.cmd -ErrorAction SilentlyContinue
$issues=@()
if(-not $python){$issues+='Python 3.13 no encontrado.'}else{$version=& $python --version;if($version -notmatch '^Python 3\.13\.'){$issues+='Se requiere Python 3.13 para las versiones fijadas.'}}
if(-not $node -or -not $npm){$issues+='Node.js y npm no encontrados.'}
elseif([version]((& $node.Source --version).TrimStart('v')) -lt [version]'22.14.0'){$issues+='Se requiere Node.js 22.14 o posterior.'}
if(-not $DockerExe){$issues+='Docker Desktop CLI no encontrado.'}
if(-not $MongoExe){$issues+='MongoDB Server no encontrado. Indica -MongoServidor.'}
$restoreBins=@(Get-ChildItem -LiteralPath (Join-Path $RuntimeRoot 'tools') -Directory -Recurse -Filter bin -ErrorAction SilentlyContinue | Select-Object -ExpandProperty FullName)
$env:PATH=(@($restoreBins)+@($env:PATH)) -join ';'
$backupReport=$null
if($PaqueteRespaldo){
    if(-not(Get-Command mongorestore.exe -ErrorAction SilentlyContinue)){$issues+='Falta MongoDB Database Tools: mongorestore debe estar en PATH.'}
    if($python){
        $backupJson=& $python -m scripts.install_bundle check --package $PaqueteRespaldo
        if($LASTEXITCODE -ne 0){throw 'El respaldo no es el corte aprobado o esta incompleto/alterado. No se creo ningun perfil ni motor.'}
        $backupReport=$backupJson | ConvertFrom-Json
    }
}
$report=[pscustomobject]@{modo=$Modo;runtime=$RuntimeRoot;python=$python;mongo=$MongoExe;docker=$DockerExe;problemas=$issues;respaldo=$backupReport;configuracion_existente=(Test-Path -LiteralPath (Join-Path $RuntimeRoot 'config\credentials.xml'))}
if($Modo -eq 'Comprobar'){$report | ConvertTo-Json -Depth 3;exit $(if($issues.Count){1}else{0})}
if($issues.Count){throw ($issues -join ' ')}
if($UsuarioInicial -notmatch '^[a-z][a-z0-9._-]{2,59}$' -or $NombreInicial.Length -lt 2 -or $NombreInicial.Length -gt 120){throw 'Indica -UsuarioInicial individual y -NombreInicial completo.'}
$marker=Join-Path $RuntimeRoot 'config\installation.json'
$credentialsPath=Join-Path $RuntimeRoot 'config\credentials.xml'
if(Test-Path -LiteralPath $credentialsPath){
    if(-not(Test-Path -LiteralPath $marker)){throw 'Este perfil ya existe y no pertenece al instalador. No se reemplaza ni se reinstala.'}
    if($Modo -eq 'Preparar'){throw 'El perfil ya esta preparado. No se regeneran sus claves.'}
    $installation=Get-Content -LiteralPath $marker -Raw | ConvertFrom-Json
}else{
    if(Test-Path -LiteralPath $RuntimeRoot){if(@(Get-ChildItem -LiteralPath $RuntimeRoot -Force).Count){throw 'El directorio no esta vacio. Selecciona otro para la instalacion nueva.'}}
    foreach($sub in @('config','logs','mongodb\data','mongodb\log','server','tools')){New-Item -ItemType Directory -Force -Path (Join-Path $RuntimeRoot $sub) | Out-Null}
    $acl=Get-Acl -LiteralPath $RuntimeRoot;$acl.SetAccessRuleProtection($true,$false)
    $account=[Security.Principal.WindowsIdentity]::GetCurrent().Name
    $acl.AddAccessRule([Security.AccessControl.FileSystemAccessRule]::new($account,'FullControl','ContainerInherit,ObjectInherit','None','Allow'))
    Set-Acl -LiteralPath $RuntimeRoot -AclObject $acl
    $credentials=[pscustomobject]@{}
    foreach($name in @('OracleAdmin','OracleOwner','OracleApp','OracleReader','OracleAuth','MongoAdmin','MongoApp','MongoReader','WebOperator','WebReader','WebInitial')){
        $value='Tc9'+[Guid]::NewGuid().ToString('N').Substring(0,25)
        $credentials | Add-Member -NotePropertyName $name -NotePropertyValue (ConvertTo-SecureString $value -AsPlainText -Force)
    }
    $credentials | Export-Clixml -LiteralPath $credentialsPath
    $settings=[ordered]@{DockerExe=$DockerExe;DockerDesktopExe=$DockerDesktopExe;MongoExe=$MongoExe;WebPort=8770;BrowserChannel='bundled';OracleContainer='bd2-oracle';InitialUsername=$UsuarioInicial;InitialDisplay=$NombreInicial;DemoInitialChange=$true}
    $settings | ConvertTo-Json | Set-Content -LiteralPath $settingsPath -Encoding UTF8
    $key=Join-Path $RuntimeRoot 'config\mongodb-replica.key'
    $random=[Security.Cryptography.RandomNumberGenerator]::Create();$keyBytes=New-Object byte[] 512;$random.GetBytes($keyBytes);$random.Dispose()
    [IO.File]::WriteAllText($key,[Convert]::ToBase64String($keyBytes))
    $data=(Join-Path $RuntimeRoot 'mongodb\data').Replace('\','/').Replace("'","''");$log=(Join-Path $RuntimeRoot 'mongodb\log\mongod.log').Replace('\','/').Replace("'","''");$keyPath=$key.Replace('\','/').Replace("'","''")
    $configuration="storage:`n  dbPath: '$data'`n  wiredTiger:`n    engineConfig:`n      cacheSizeGB: 0.25`nsystemLog:`n  destination: file`n  path: '$log'`n  logAppend: true`nnet:`n  bindIp: 127.0.0.1`n  port: 27018`nsecurity:`n  authorization: enabled`n  keyFile: '$keyPath'`nreplication:`n  replSetName: bd2rs`n  oplogSizeMB: 128`n"
    [IO.File]::WriteAllText((Join-Path $RuntimeRoot 'config\mongod.cfg'),$configuration,[Text.UTF8Encoding]::new($false))
    $installation=[pscustomobject]@{id=[Guid]::NewGuid().ToString('N');stage='PREPARADO';created_utc=[DateTime]::UtcNow.ToString('o');initial_username=$UsuarioInicial}
    $installation | ConvertTo-Json | Set-Content -LiteralPath $marker -Encoding UTF8
}
if($installation.stage -ne 'PREPARADO'){throw 'Instalacion iniciada previamente. Revisa su estado antes de continuar; no se reinicializan datos.'}
if($installation.initial_username -ne $UsuarioInicial){throw 'El usuario inicial difiere del perfil preparado; no se modifica.'}
$installLock=[IO.File]::Open((Join-Path $RuntimeRoot 'config\installation.lock'),[IO.FileMode]::OpenOrCreate,[IO.FileAccess]::ReadWrite,[IO.FileShare]::None)
try {
if($PaqueteRespaldo){
    & $python -m scripts.install_bundle stage --package $PaqueteRespaldo --installation-id $installation.id
    if($LASTEXITCODE -ne 0){throw 'No se pudo preparar una copia verificada del respaldo; no se iniciaron motores.'}
    $installation=Get-Content -LiteralPath $marker -Raw | ConvertFrom-Json
}
if($installation.PSObject.Properties['backup'] -and -not(Get-Command mongorestore.exe -ErrorAction SilentlyContinue)){throw 'La instalacion con respaldo requiere mongorestore en PATH.'}
if($Modo -eq 'Preparar'){Write-Host 'Perfil nuevo preparado, con claves propias cifradas. No se iniciaron motores ni se modifico otra instalacion.';exit 0}
$driveName=(Split-Path -Qualifier $RuntimeRoot).TrimEnd(':')
$driveInfo=Get-PSDrive -Name $driveName -ErrorAction SilentlyContinue
if($driveInfo -and $driveInfo.Free -lt 3GB){throw ('Espacio insuficiente en '+$driveName+': ('+[math]::Round($driveInfo.Free/1GB,2)+' GB libres). Libera al menos 3 GB antes de iniciar Oracle y MongoDB.')}
foreach($port in @(1521,27018,8770)){
    $listener=[Net.Sockets.TcpListener]::new([Net.IPAddress]::Loopback,$port)
    try{$listener.Start()}finally{$listener.Stop()}
}
Set-Location -LiteralPath $root
& $python -m venv (Join-Path $RuntimeRoot '.venv');if($LASTEXITCODE -ne 0){throw 'No se creo el entorno Python del proyecto.'}
& $python -m venv (Join-Path $RuntimeRoot 'web-venv');if($LASTEXITCODE -ne 0){throw 'No se creo el entorno web.'}
& $PythonProject -m pip install -r requirements.txt;if($LASTEXITCODE -ne 0){throw 'No se instalaron las dependencias del proyecto.'}
& $WebPython -m pip install -r requirements-dev.txt;if($LASTEXITCODE -ne 0){throw 'No se instalaron las dependencias web y de validacion.'}
& npm.cmd --prefix web ci --ignore-scripts;if($LASTEXITCODE -ne 0){throw 'No se instalaron las dependencias fijadas de interfaz.'}
& node (Join-Path $root 'web\node_modules\playwright\cli.js') install chromium;if($LASTEXITCODE -ne 0){throw 'No se instalo el navegador de pruebas.'}
& npm.cmd --prefix web run build;if($LASTEXITCODE -ne 0){throw 'No se compilo la interfaz.'}
$nativePreference=$ErrorActionPreference
try {
    # Windows PowerShell puede tratar stderr como error antes de leer el codigo nativo.
    $ErrorActionPreference='Continue'
    & $DockerExe info *> $null
    if($LASTEXITCODE -ne 0){throw 'Inicia Docker Desktop y vuelve a ejecutar el instalador.'}
    & $DockerExe container inspect bd2-oracle *> $null
    $containerExists=$LASTEXITCODE -eq 0
    & $DockerExe volume inspect bd2-oracle-data *> $null
    $volumeExists=$LASTEXITCODE -eq 0
} finally {$ErrorActionPreference=$nativePreference}
if($containerExists){throw 'El contenedor bd2-oracle ya existe. No se reemplaza.'}
if($volumeExists){throw 'El volumen bd2-oracle-data ya existe. No se reutiliza para inicializar.'}
$installation.stage='INICIALIZANDO';$installation | ConvertTo-Json | Set-Content -LiteralPath $marker -Encoding UTF8
$credentials=Import-Clixml -LiteralPath $credentialsPath
$env:ORACLE_PASSWORD=[Net.NetworkCredential]::new('',$credentials.OracleAdmin).Password
try{
    & $DockerExe run -d --name bd2-oracle --label ('telecom.installation='+$installation.id) -p '127.0.0.1:1521:1521' --cpus 2 --memory 3g -e ORACLE_PASSWORD -v 'bd2-oracle-data:/opt/oracle/oradata' 'gvenzl/oracle-free@sha256:366fe85702d764d81a0272b72e94e629290c27aa72a47825fcc45701a0633dac' | Out-Null
    if($LASTEXITCODE -ne 0){throw 'No se creo Oracle. Revisa Docker sin eliminar volumenes.'}
}finally{Remove-Item Env:ORACLE_PASSWORD -ErrorAction SilentlyContinue}
. (Join-Path $PSScriptRoot 'Entorno-Web.ps1')
. (Join-Path $PSScriptRoot 'Entorno.ps1') -Admin
Start-Process -FilePath $MongoExe -ArgumentList @('--config',('"'+(Join-Path $RuntimeRoot 'config\mongod.cfg')+'"')) -WindowStyle Hidden
$env:TELECOM_INSTALLATION_ID=$installation.id
& $WebPython -m scripts.bootstrap_nuevo
if($LASTEXITCODE -ne 0){throw 'La inicializacion no termino. Conserva los registros y el perfil para revisar; no se borran datos.'}
$installation.stage='BASES_PREPARADAS';$installation | ConvertTo-Json -Depth 6 | Set-Content -LiteralPath $marker -Encoding UTF8
& powershell.exe -NoProfile -ExecutionPolicy Bypass -File (Join-Path $PSScriptRoot 'Abrir-Web.ps1') -NoBrowser
if($LASTEXITCODE -ne 0){throw 'Las bases estan preparadas, pero la web no paso la comprobacion de disponibilidad. Revisa los registros.'}
$installation.stage='INSTALADO';$installation | ConvertTo-Json -Depth 6 | Set-Content -LiteralPath $marker -Encoding UTF8
if($installation.PSObject.Properties['backup']){Write-Host 'Telecom instalado con 900 registros de negocio y claves propias. La cuenta personal debe cambiar su clave inicial.'}
exit 0
} finally {$installLock.Dispose()}
