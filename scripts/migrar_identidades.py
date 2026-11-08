"""Migración del origen autorizada solo tras restaurar un respaldo privado coincidente."""
import json
import os
from pathlib import Path
from app.passwords import LEGACY_JSON
from scripts import respaldos as native
from scripts.identity_migration import apply_columns
from scripts.private_crypto import decrypt_files
from scripts.respaldar_identidades import SOURCE, package_path


def main():
    path = package_path(os.environ['BD2_IDENTITY_BACKUP'])
    manifest = json.loads((path / 'manifiesto.json').read_text(encoding='utf-8'))
    certificate = json.loads((path / 'restauracion.json').read_text(encoding='utf-8'))
    if manifest.get('source') != SOURCE or manifest.get('status') != 'RESTAURACION_VERIFICADA' or certificate.get('status') != 'VERIFICADO':
        raise RuntimeError('Se requiere una restauración privada verificada.')
    metadata = json.loads(decrypt_files(path, manifest)['metadatos.json.aes'])
    with native.oracle(admin=True) as conn, conn.cursor() as cur:
        if native.oracle_snapshot(conn, SOURCE, ['AUTH_USERS'])['AUTH_USERS'] != metadata['rows']['AUTH_USERS']:
            raise RuntimeError('Las cuentas cambiaron desde el respaldo; hay que generar otro.')
        columns = 'username,display,role,admin,active,must_change,salt,password_hash,created'
        cur.execute(f'SELECT {columns} FROM {SOURCE}.AUTH_USERS ORDER BY username')
        before = cur.fetchall()
        changed = apply_columns(cur, SOURCE)
        cur.execute(f'SELECT {columns} FROM {SOURCE}.AUTH_USERS ORDER BY username')
        if cur.fetchall() != before:
            raise RuntimeError('La migración alteró datos anteriores de una cuenta.')
        cur.execute(f'SELECT COUNT(*) FROM {SOURCE}.AUTH_USERS WHERE password_algorithm=\'scrypt\' AND password_params=:params', params=LEGACY_JSON)
        legacy = cur.fetchone()[0]
        if apply_columns(cur, SOURCE):
            raise RuntimeError('La migración no fue idempotente.')
        conn.commit()
    folder = Path(__file__).resolve().parents[1] / 'evidencias/correcciones_identidad'
    folder.mkdir(exist_ok=True)
    report = {'columnas_agregadas': changed, 'cuentas_previas': len(before), 'datos_previos_iguales': True,
              'perfiles_anteriores': legacy, 'idempotente': True, 'respaldo_previo': str(path)}
    native.write_json(folder / 'migracion.json', report)
    print(json.dumps(report))


if __name__ == '__main__':
    main()
