. (Join-Path $PSScriptRoot 'Entorno.ps1') -Admin
Write-Host 'Accesos locales del proyecto. No incluyas estas claves en capturas, informes ni repositorios.'
Write-Host ''
Write-Host 'ORACLE: 127.0.0.1:1521/FREEPDB1'
Write-Host ('Usuario del esquema: TELECOM_OWNER / Clave: ' + $env:ORACLE_PASSWORD)
Write-Host ('Administrador: SYSTEM / Clave: ' + $env:BD2_ORACLE_ADMIN_PASSWORD)
if ($secrets.PSObject.Properties['OracleApp']) {
    Write-Host ('Operador: TELECOM_APP / Clave: ' + (Get-PlainSecret $secrets.OracleApp))
    Write-Host ('Lector: TELECOM_LECTOR / Clave: ' + (Get-PlainSecret $secrets.OracleReader))
}
Write-Host ''
Write-Host 'MONGODB: 127.0.0.1:27018 / Base: telecom_operaciones'
Write-Host ('Operador: telecom_app / Clave: ' + $env:MONGO_PASSWORD + ' / authSource: telecom_operaciones')
Write-Host ('Lector: telecom_lector / Clave: ' + $env:BD2_MONGO_READER_PASSWORD + ' / authSource: telecom_operaciones')
Write-Host ('Administrador: bd2_admin / Clave: ' + $env:BD2_MONGO_ADMIN_PASSWORD + ' / authSource: admin')
