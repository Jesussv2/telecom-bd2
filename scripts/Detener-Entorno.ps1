. (Join-Path $PSScriptRoot 'Entorno.ps1') -Admin
@'
import os
from pymongo import MongoClient
from pymongo.errors import AutoReconnect, ServerSelectionTimeoutError
try:
    with MongoClient('127.0.0.1',27018,username='bd2_admin',password=os.environ['BD2_MONGO_ADMIN_PASSWORD'],authSource='admin',serverSelectionTimeoutMS=2000) as client:
        try:
            client.admin.command('shutdown')
        except AutoReconnect:
            pass
    print('MongoDB del proyecto detenido.')
except ServerSelectionTimeoutError:
    print('MongoDB del proyecto ya estaba detenido.')
'@ | & $PythonProject -
& $DockerExe stop --timeout 90 $OracleContainer
exit $LASTEXITCODE
