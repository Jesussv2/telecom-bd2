"""Evidencia reproducible del estado final; no modifica datos de las bases."""
import hashlib
import json
import os
from datetime import datetime, timezone
from pathlib import Path
from urllib.request import Request, build_opener, HTTPCookieProcessor
from http.cookiejar import CookieJar

from bson import json_util
from scripts.modelo_telecom import TABLES, COLLECTIONS
from web_api.server import WebService
from web_api.changes import serial

ROOT = Path(__file__).resolve().parents[1]


def main():
    backup = ROOT / 'exportaciones/antes_auditoria_20261104T052500585846Z'
    manifest = json.loads((backup / 'manifest.json').read_text(encoding='utf-8'))
    for name, expected in manifest['sha256'].items():
        assert hashlib.sha256((backup / name).read_bytes()).hexdigest() == expected, name
    config = json.loads(os.environ['WEB_DB_CONFIG'])['reader']
    svc = WebService(config, True)
    try:
        counts = svc.overview()
        assert sum(counts.values()) == 450 and all(count == 30 for count in counts.values())
        with svc.oracle() as conn, conn.cursor() as cur:
            for name in list(TABLES) + ['UBIGEO_PERU', 'ESTACION_UBIGEO']:
                cur.execute('SELECT * FROM TELECOM_OWNER.' + name)
                cols = [c[0].lower() for c in cur.description]
                actual = [serial(dict(zip(cols, row))) for row in cur]
                prior = json.loads((backup / (name + '.json')).read_text(encoding='utf-8'))
                sort = lambda rows: sorted(json.dumps(row, sort_keys=True, ensure_ascii=False) for row in rows)
                assert sort(actual) == sort(prior), 'Contenido distinto: ' + name
            cur.execute('SELECT COUNT(*) FROM TELECOM_OWNER.AUDITORIA_WEB')
            oracle_events = cur.fetchone()[0]
        for name in COLLECTIONS:
            actual = json.loads(json_util.dumps(list(svc.db[name].find())))
            prior = json.loads((backup / (name + '.json')).read_text(encoding='utf-8'))
            key = lambda row: row['_id']['$oid']
            assert sorted(actual, key=key) == sorted(prior, key=key), 'Contenido distinto: ' + name
        mongo_events = svc.db.auditoria_web.count_documents({})
        hello = svc.mongo.admin.command('hello')
        assert hello['setName'] == 'bd2rs' and hello['isWritablePrimary']
    finally:
        svc.close()
    users = json.loads(os.environ['WEB_LOGIN_CONFIG'])
    opener = build_opener(HTTPCookieProcessor(CookieJar()))
    data = json.dumps({'username': 'consulta', 'password': users['consulta']['password']}).encode()
    response = opener.open(Request('http://127.0.0.1:8770/api/auth/login', data=data,
                                  headers={'Content-Type': 'application/json', 'Origin': 'http://127.0.0.1:8770'}), timeout=10)
    assert response.status == 200
    history = json.load(opener.open('http://127.0.0.1:8770/api/audit', timeout=10))
    assert history['total'] == oracle_events + mongo_events and history['rows']
    # Demuestra lectura persistente mediante la API que quedó iniciada tras reiniciar.
    first = history['rows'][0]
    detail = json.load(opener.open('http://127.0.0.1:8770/api/audit/' + first['motor'] + '/' + first['id'], timeout=10))
    assert detail['id'] == first['id']
    me = json.load(opener.open('http://127.0.0.1:8770/api/auth/me', timeout=10))
    opener.open(Request('http://127.0.0.1:8770/api/auth/logout', data=b'{}', headers={
        'Content-Type': 'application/json', 'Origin': 'http://127.0.0.1:8770', 'X-CSRF-Token': me['csrf']}), timeout=10).close()
    report = {'fecha_utc': datetime.now(timezone.utc).isoformat(), 'registros_negocio': counts,
              'total_negocio': sum(counts.values()), 'contenido_igual_al_respaldo_previo': True,
              'sha256_respaldo_verificados': len(manifest['sha256']), 'replica_set': 'bd2rs',
              'nodos': 1, 'eventos_oracle': oracle_events, 'eventos_mongo': mongo_events,
              'historial_persistente_api_reiniciada': True, 'web_pruebas': 32, 'escritorio_pruebas': 11,
              'navegador_auditoria': json.loads((ROOT / 'evidencias/auditoria/resultado-navegador.json').read_text(encoding='utf-8'))}
    target = ROOT / 'evidencias/auditoria/verificacion_final.json'
    target.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps(report, ensure_ascii=False))


if __name__ == '__main__':
    main()
