param([switch]$Admin)
$ErrorActionPreference = 'Stop'
$RuntimeRoot = Join-Path $env:USERPROFILE 'BD2-Tools'
$PythonProject = Join-Path $RuntimeRoot '.venv\Scripts\python.exe'
$DockerExe = Join-Path $env:USERPROFILE 'AppData\Local\Programs\DockerDesktop\resources\bin\docker.exe'
$secretPath = Join-Path $RuntimeRoot 'config\credentials.xml'
if (-not (Test-Path -LiteralPath $secretPath)) { throw 'Falta completar la preparacion del entorno.' }
$secrets = Import-Clixml -LiteralPath $secretPath
function Get-PlainSecret([Security.SecureString]$Value) {
    return [Net.NetworkCredential]::new('', $Value).Password
}
$env:ORACLE_DSN = '127.0.0.1:1521/FREEPDB1'
$env:ORACLE_USER = 'TELECOM_OWNER'
$env:ORACLE_PASSWORD = Get-PlainSecret $secrets.OracleOwner
$env:MONGO_HOST = '127.0.0.1'
$env:MONGO_PORT = '27018'
$env:MONGO_DB = 'telecom_operaciones'
$env:MONGO_USER = 'telecom_app'
$env:MONGO_PASSWORD = Get-PlainSecret $secrets.MongoApp
$env:MONGO_AUTH_SOURCE = 'telecom_operaciones'
if ($Admin) {
    $env:BD2_ORACLE_ADMIN_PASSWORD = Get-PlainSecret $secrets.OracleAdmin
    $env:BD2_MONGO_ADMIN_PASSWORD = Get-PlainSecret $secrets.MongoAdmin
    $env:BD2_MONGO_READER_PASSWORD = Get-PlainSecret $secrets.MongoReader
}
$toolBins = @(Get-ChildItem -LiteralPath (Join-Path $RuntimeRoot 'tools') -Recurse -Directory -Filter bin -ErrorAction SilentlyContinue | Select-Object -ExpandProperty FullName)
$toolBins += @(Get-ChildItem -LiteralPath (Join-Path $RuntimeRoot 'tools\oracle') -Directory -Filter 'instantclient_*' -ErrorAction SilentlyContinue | Select-Object -ExpandProperty FullName)
$env:PATH = (@((Join-Path $RuntimeRoot '.venv\Scripts'), (Split-Path $DockerExe)) + $toolBins + @($env:PATH)) -join ';'
