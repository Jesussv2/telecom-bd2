"""Inicializa solo la instancia MongoDB del proyecto (puerto 27018)."""
import os
from pymongo import MongoClient
from pymongo.errors import OperationFailure

password = os.environ['BD2_MONGO_ADMIN_PASSWORD']
options = dict(host='127.0.0.1', port=27018, serverSelectionTimeoutMS=10000)
admin = MongoClient(**options, username='bd2_admin', password=password, authSource='admin')
try:
    admin.admin.command('usersInfo', 'bd2_admin')
except OperationFailure as exc:
    if exc.code not in (13, 18):
        raise
    with MongoClient(**options) as bootstrap:
        bootstrap.admin.command('createUser', 'bd2_admin', pwd=password,
                                roles=[{'role': 'root', 'db': 'admin'}])

db = admin['telecom_operaciones']
if not db.command('rolesInfo', 'telecom_crud')['roles']:
    db.command('createRole', 'telecom_crud', privileges=[{
        'resource': {'db': 'telecom_operaciones', 'collection': ''},
        'actions': ['find', 'insert', 'update', 'remove', 'listCollections', 'listIndexes']
    }], roles=[])
for user, secret, roles in (
    ('telecom_app', os.environ['MONGO_PASSWORD'], [{'role': 'telecom_crud', 'db': 'telecom_operaciones'}]),
    ('telecom_lector', os.environ['BD2_MONGO_READER_PASSWORD'], [{'role': 'read', 'db': 'telecom_operaciones'}]),
):
    if not db.command('usersInfo', user)['users']:
        db.command('createUser', user, pwd=secret, roles=roles)
admin.close()
print('MongoDB del proyecto: administrador, operador y lector preparados; autorizacion activa.')
