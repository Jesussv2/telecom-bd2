$ErrorActionPreference='Stop'
. (Join-Path $PSScriptRoot 'Entorno.ps1')
$path=Join-Path $RuntimeRoot 'config\credentials.xml'
$credentials=Import-Clixml -LiteralPath $path
$requiredSecrets=if($settings.InitialUsername){@('OracleAuth')}else{@('OracleAuth','WebJesus')}
foreach ($name in $requiredSecrets) {
    if (-not $credentials.PSObject.Properties[$name]) {
        $value=ConvertTo-SecureString ('Op'+[Guid]::NewGuid().ToString('N')) -AsPlainText -Force
        $credentials | Add-Member -NotePropertyName $name -NotePropertyValue $value
    }
}
$credentials | Export-Clixml -LiteralPath $path
. (Join-Path $PSScriptRoot 'Entorno-Web.ps1')
. (Join-Path $PSScriptRoot 'Entorno.ps1') -Admin
Set-Location -LiteralPath (Split-Path $PSScriptRoot)
& $WebPython -m scripts.preparar_operacion
if ($LASTEXITCODE -ne 0) { throw 'No se pudo preparar la persistencia de operaciones.' }
