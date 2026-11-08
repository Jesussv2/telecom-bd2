"""Comparación de datos, permisos y secuencias mediante hashes; sin valores privados en archivos."""
import hashlib
import json
import re


def digest(rows):
    def plain(value):
        if hasattr(value, 'read'):
            return value.read()
        if isinstance(value, (list, tuple)):
            return [plain(item) for item in value]
        if isinstance(value, dict):
            return {key: plain(item) for key, item in value.items()}
        return value
    lines = sorted(json.dumps(plain(row), default=str, sort_keys=True) for row in rows)
    return hashlib.sha256('\n'.join(lines).encode()).hexdigest()


def source_snapshot(admin, client):
    """Solo hashes: no escribe valores de contraseñas, sesiones ni abonados."""
    result = {}
    with admin.cursor() as cur:
        for owner in ['TELECOM_OWNER', 'TELECOM_AUTH_OWNER']:
            cur.execute('SELECT table_name FROM dba_tables WHERE owner=:owner ORDER BY table_name', owner=owner)
            for table, in cur.fetchall():
                if not re.fullmatch(r'[A-Z][A-Z0-9_]{0,29}', table):
                    raise RuntimeError('Tabla inesperada en la instantánea.')
                cur.execute(f'SELECT * FROM {owner}.{table}')
                rows = cur.fetchall()
                result[owner + '.' + table] = {'count': len(rows), 'sha256': digest(rows)}
            cur.execute('SELECT sequence_name,last_number,increment_by,cache_size FROM dba_sequences WHERE sequence_owner=:owner ORDER BY sequence_name', owner=owner)
            result[owner + '.sequences'] = digest(cur.fetchall())
            cur.execute('SELECT grantee,table_name,privilege,grantable FROM dba_tab_privs WHERE owner=:owner ORDER BY grantee,table_name,privilege', owner=owner)
            result[owner + '.grants'] = digest(cur.fetchall())
    db = client['telecom_operaciones']
    for name in sorted(db.list_collection_names()):
        rows = list(db[name].find())
        result['mongo.' + name] = {'count': len(rows), 'sha256': digest(rows)}
    return result
