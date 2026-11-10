. (Join-Path $PSScriptRoot 'Entorno.ps1')
$credentials = Import-Clixml -LiteralPath (Join-Path $RuntimeRoot 'config\credentials.xml')
foreach ($name in @('WebOperator','WebReader')) {
    if (-not $credentials.PSObject.Properties[$name]) { throw 'Ejecuta scripts\Preparar-Web.ps1 primero.' }
}
$common = @{oracle_dsn=$env:ORACLE_DSN;mongo_host=$env:MONGO_HOST;mongo_port=$env:MONGO_PORT;mongo_db=$env:MONGO_DB;mongo_auth_source=$env:MONGO_AUTH_SOURCE}
$operator = $common.Clone()
$operator.oracle_user = 'TELECOM_APP'
$operator.oracle_password = Get-PlainSecret $credentials.OracleApp
$operator.mongo_user = 'telecom_app'
$operator.mongo_password = Get-PlainSecret $credentials.MongoApp
$reader = $common.Clone()
$reader.oracle_user = 'TELECOM_LECTOR'
$reader.oracle_password = Get-PlainSecret $credentials.OracleReader
$reader.mongo_user = 'telecom_lector'
$reader.mongo_password = Get-PlainSecret $credentials.MongoReader
$env:WEB_DB_CONFIG = @{operator=$operator;reader=$reader} | ConvertTo-Json -Compress -Depth 4
$env:WEB_LOGIN_CONFIG = @{
    operador=@{password=(Get-PlainSecret $credentials.WebOperator);role='operator';display='Operador'}
    consulta=@{password=(Get-PlainSecret $credentials.WebReader);role='reader';display='Consulta'}
} | ConvertTo-Json -Compress -Depth 4
if ($credentials.PSObject.Properties['OracleAuth']) {
    $env:WEB_AUTH_CONFIG=@{user='TELECOM_AUTH';password=(Get-PlainSecret $credentials.OracleAuth);dsn=$env:ORACLE_DSN} | ConvertTo-Json -Compress
    $logins=$env:WEB_LOGIN_CONFIG | ConvertFrom-Json
    if($settings.InitialUsername -and $credentials.PSObject.Properties['WebInitial']){
        # Una instalación nueva comienza solo con su cuenta personal administradora.
        $logins=[pscustomobject]@{}
        $logins | Add-Member -NotePropertyName $settings.InitialUsername -NotePropertyValue @{password=(Get-PlainSecret $credentials.WebInitial);role='operator';display=$settings.InitialDisplay;admin=$true;must_change=$true}
    }elseif($credentials.PSObject.Properties['WebJesus']){
    $logins | Add-Member -NotePropertyName 'jesus.cordova' -NotePropertyValue @{password=(Get-PlainSecret $credentials.WebJesus);role='operator';display=('Jes'+[char]0xFA+'s Cordova Cornejo');admin=$true;must_change=$true}
    }
    if ($credentials.PSObject.Properties['WebLuciaDemo']) {
        $logins | Add-Member -NotePropertyName 'lucia.demo' -NotePropertyValue @{password=(Get-PlainSecret $credentials.WebLuciaDemo);role='operator';display=('Luc'+[char]0xED+'a Torres Vega [DEMO]');admin=$false;must_change=$true}
    }
    if($settings.DemoInitialChange){foreach($sharedName in @('operador','consulta')){if($logins.PSObject.Properties[$sharedName]){$logins.$sharedName | Add-Member -NotePropertyName must_change -NotePropertyValue $true -Force}}}
    $env:WEB_LOGIN_CONFIG=$logins | ConvertTo-Json -Compress -Depth 4
}
if(-not $env:WEB_INTEGRITY_INTERVAL){$env:WEB_INTEGRITY_INTERVAL='900'}
$WebPython = Join-Path $RuntimeRoot 'web-venv\Scripts\python.exe'
