. (Join-Path $PSScriptRoot 'Entorno.ps1')
Set-Location -LiteralPath (Split-Path $PSScriptRoot)
function global:oracle-sql { sqlplus 'TELECOM_OWNER@//127.0.0.1:1521/FREEPDB1' }
function global:mongo-shell { mongosh 'mongodb://127.0.0.1:27018/telecom_operaciones?authSource=telecom_operaciones' --username telecom_app }
Write-Host 'Terminal preparada: Python, SQL*Plus, expdp, impdp, mongosh, mongodump y mongorestore.'
Write-Host 'Consolas: oracle-sql o mongo-shell. Las claves se consultan con Ver-Accesos.cmd.'
