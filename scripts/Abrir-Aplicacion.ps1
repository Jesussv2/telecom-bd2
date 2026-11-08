param([switch]$Lectura)
. (Join-Path $PSScriptRoot 'Entorno.ps1')
$credentials = Import-Clixml -LiteralPath (Join-Path $RuntimeRoot 'config\credentials.xml')
if (-not $credentials.PSObject.Properties['OracleApp']) { throw 'Ejecuta scripts\Preparar-Aplicacion.ps1 primero.' }
$env:ORACLE_USER = 'TELECOM_APP'
$env:ORACLE_PASSWORD = Get-PlainSecret $credentials.OracleApp
$env:TELECOM_READONLY = '0'
if ($Lectura) {
    $env:ORACLE_USER = 'TELECOM_LECTOR'
    $env:ORACLE_PASSWORD = Get-PlainSecret $credentials.OracleReader
    $env:MONGO_USER = 'telecom_lector'
    $env:MONGO_PASSWORD = Get-PlainSecret $credentials.MongoReader
    $env:TELECOM_READONLY = '1'
}
Set-Location -LiteralPath (Split-Path $PSScriptRoot)
& $PythonProject -m app
exit $LASTEXITCODE
