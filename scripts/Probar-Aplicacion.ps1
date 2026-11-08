. (Join-Path $PSScriptRoot 'Entorno.ps1') -Admin
$credentials = Import-Clixml -LiteralPath (Join-Path $RuntimeRoot 'config\credentials.xml')
$env:BD2_ORACLE_READER_PASSWORD = Get-PlainSecret $credentials.OracleReader
$env:ORACLE_USER = 'TELECOM_APP'
$env:ORACLE_PASSWORD = Get-PlainSecret $credentials.OracleApp
Set-Location -LiteralPath (Split-Path $PSScriptRoot)
& $PythonProject -m unittest discover -s tests -v
exit $LASTEXITCODE
