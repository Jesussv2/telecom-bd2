. (Join-Path $PSScriptRoot 'Entorno.ps1')
$path = Join-Path $RuntimeRoot 'config\credentials.xml'
$credentials = Import-Clixml -LiteralPath $path
foreach ($name in @('WebOperator','WebReader')) {
    if (-not $credentials.PSObject.Properties[$name]) {
        $value = ConvertTo-SecureString ('Web' + [Guid]::NewGuid().ToString('N')) -AsPlainText -Force
        $credentials | Add-Member -NotePropertyName $name -NotePropertyValue $value
    }
}
$credentials | Export-Clixml -LiteralPath $path
Write-Output 'Accesos web creados y cifrados para el usuario actual de Windows.'
