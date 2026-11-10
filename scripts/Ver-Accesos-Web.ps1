. (Join-Path $PSScriptRoot 'Entorno-Web.ps1')
$config = $env:WEB_LOGIN_CONFIG | ConvertFrom-Json
Write-Host ('Accesos de la aplicacion web local: http://127.0.0.1:'+$WebPort)
if($config.PSObject.Properties['operador']){Write-Host ('Operador: operador / Clave: ' + $config.operador.password)}
if($config.PSObject.Properties['consulta']){Write-Host ('Consulta: consulta / Clave: ' + $config.consulta.password)}
if ($config.PSObject.Properties['lucia.demo']) {
    Write-Host ('Cuenta ficticia de prueba: lucia.demo / Clave inicial: ' + $config.'lucia.demo'.password)
    Write-Host 'Lucia Torres Vega [DEMO] no representa al segundo integrante real. Debe cambiar su clave al ingresar.'
}
if ($config.PSObject.Properties['jesus.cordova']) {
    Write-Host ('Cuenta personal administradora: jesus.cordova / Clave inicial: ' + $config.'jesus.cordova'.password)
    Write-Host 'La clave inicial personal deja de funcionar después del primer cambio. No se puede recuperar la clave nueva: usa restablecimiento.'
}
Write-Host 'Estas son claves de la web; no son las claves de las bases de datos.'

foreach($account in $config.PSObject.Properties){if($account.Name -notin @('operador','consulta','jesus.cordova','lucia.demo')){Write-Host ('Cuenta individual: '+$account.Name+' / Clave inicial: '+$account.Value.password)}}
