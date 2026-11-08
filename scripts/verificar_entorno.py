"""Comprueba conexiones sin imprimir credenciales ni modificar datos de negocio."""
import json
import os
import sys
import tkinter
import oracledb
import pymongo

results = {'python': sys.version.split()[0], 'tkinter': tkinter.TkVersion,
           'oracledb': oracledb.__version__, 'pymongo': pymongo.version}
failed = False
try:
    with oracledb.connect(user=os.environ['ORACLE_USER'], password=os.environ['ORACLE_PASSWORD'],
                         dsn=os.environ['ORACLE_DSN'], tcp_connect_timeout=10) as conn:
        with conn.cursor() as cur:
            cur.execute("select user, sys_context('USERENV','CON_NAME') from dual")
            user, pdb = cur.fetchone()
        results['oracle'] = {'estado': 'OK', 'usuario': user, 'pdb': pdb, 'version': conn.version}
except Exception as exc:
    failed = True
    results['oracle'] = {'estado': 'ERROR', 'tipo': type(exc).__name__}
try:
    with pymongo.MongoClient(host=os.environ['MONGO_HOST'], port=int(os.environ['MONGO_PORT']),
                            username=os.environ['MONGO_USER'], password=os.environ['MONGO_PASSWORD'],
                            authSource=os.environ['MONGO_AUTH_SOURCE'], serverSelectionTimeoutMS=5000) as client:
        client[os.environ['MONGO_DB']].consumos_servicio.find_one({}, {'_id': 1})
        results['mongodb'] = {'estado': 'OK', 'usuario': os.environ['MONGO_USER'],
                              'base': os.environ['MONGO_DB'], 'puerto': int(os.environ['MONGO_PORT'])}
except Exception as exc:
    failed = True
    results['mongodb'] = {'estado': 'ERROR', 'tipo': type(exc).__name__}
print(json.dumps(results, ensure_ascii=False, indent=2))
sys.exit(1 if failed else 0)
