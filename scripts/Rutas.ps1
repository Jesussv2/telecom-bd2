$ErrorActionPreference='Stop'
$RuntimeRoot=if($env:TELECOM_RUNTIME_ROOT){[IO.Path]::GetFullPath($env:TELECOM_RUNTIME_ROOT)}else{Join-Path $env:USERPROFILE 'BD2-Tools'}
$settingsPath=Join-Path $RuntimeRoot 'config\runtime.json'
$settings=if(Test-Path -LiteralPath $settingsPath){Get-Content -LiteralPath $settingsPath -Raw | ConvertFrom-Json}else{[pscustomobject]@{}}
function Find-TelecomExecutable([string]$Configured,[string]$Name,[string[]]$Candidates){
    if($Configured){if(-not(Test-Path -LiteralPath $Configured -PathType Leaf)){throw ('Ejecutable configurado no encontrado: '+$Name)};return [IO.Path]::GetFullPath($Configured)}
    $command=Get-Command $Name -ErrorAction SilentlyContinue
    if($command){return $command.Source}
    foreach($candidate in $Candidates){if($candidate -and (Test-Path -LiteralPath $candidate -PathType Leaf)){return $candidate}}
    return $null
}
$dockerCandidates=@((Join-Path $env:USERPROFILE 'AppData\Local\Programs\DockerDesktop\resources\bin\docker.exe'),(Join-Path $env:ProgramFiles 'Docker\Docker\resources\bin\docker.exe'))
$DockerExe=Find-TelecomExecutable $settings.DockerExe 'docker.exe' $dockerCandidates
$desktopCandidates=@((Join-Path $env:USERPROFILE 'AppData\Local\Programs\DockerDesktop\Docker Desktop.exe'),(Join-Path $env:ProgramFiles 'Docker\Docker\Docker Desktop.exe'))
$DockerDesktopExe=Find-TelecomExecutable $settings.DockerDesktopExe 'Docker Desktop.exe' $desktopCandidates
$mongoCandidates=@(Get-ChildItem -Path (Join-Path $env:ProgramFiles 'MongoDB\Server\*\bin\mongod.exe') -File -ErrorAction SilentlyContinue | Sort-Object {try{[version]$_.Directory.Parent.Name}catch{[version]'0.0'}} -Descending | Select-Object -ExpandProperty FullName)
$MongoExe=Find-TelecomExecutable $settings.MongoExe 'mongod.exe' $mongoCandidates
$PythonProject=Join-Path $RuntimeRoot '.venv\Scripts\python.exe'
$WebPython=Join-Path $RuntimeRoot 'web-venv\Scripts\python.exe'
$OracleContainer=if($settings.OracleContainer){$settings.OracleContainer}else{'bd2-oracle'}
if($OracleContainer -notmatch '^[a-zA-Z0-9][a-zA-Z0-9_.-]{0,80}$'){throw 'Nombre de contenedor invalido.'}
$WebPort=if($settings.WebPort){[int]$settings.WebPort}else{8770}
if($WebPort -lt 1024 -or $WebPort -gt 65535){throw 'Puerto web invalido.'}
$env:TELECOM_RUNTIME_ROOT=$RuntimeRoot
$env:TELECOM_WEB_PORT=[string]$WebPort
$env:TELECOM_LOG_DIR=Join-Path $RuntimeRoot 'logs'
$env:TELECOM_FONT_DIR=if($settings.FontDirectory){$settings.FontDirectory}else{Join-Path $env:SystemRoot 'Fonts'}
$env:PYTHONIOENCODING='utf-8'

if(-not $env:BD2_BROWSER_CHANNEL){$env:BD2_BROWSER_CHANNEL=$settings.BrowserChannel}
