. (Join-Path $PSScriptRoot 'Entorno.ps1') -Admin
$secretPath = Join-Path $RuntimeRoot 'config\credentials.xml'
$credentials = Import-Clixml -LiteralPath $secretPath
foreach ($name in @('OracleApp','OracleReader')) {
    if (-not $credentials.PSObject.Properties[$name]) {
        $value = ConvertTo-SecureString ('Bd2Aa9' + [Guid]::NewGuid().ToString('N')) -AsPlainText -Force
        $credentials | Add-Member -NotePropertyName $name -NotePropertyValue $value
    }
}
$credentials | Export-Clixml -LiteralPath $secretPath
$env:BD2_ORACLE_APP_PASSWORD = Get-PlainSecret $credentials.OracleApp
$env:BD2_ORACLE_READER_PASSWORD = Get-PlainSecret $credentials.OracleReader
& $PythonProject (Join-Path $PSScriptRoot 'seguridad_aplicacion.py')
exit $LASTEXITCODE
