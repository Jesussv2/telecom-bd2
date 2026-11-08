"""Migración aditiva e idempotente; no cambia ningún verificador existente."""
import re
from app.passwords import LEGACY_JSON

COLUMNS = {
    'PASSWORD_ALGORITHM': "VARCHAR2(16) DEFAULT 'scrypt' NOT NULL",
    'PASSWORD_PARAMS': f"VARCHAR2(240) DEFAULT '{LEGACY_JSON}' NOT NULL",
}


def apply_columns(cur, schema):
    if not re.fullmatch(r'[A-Z][A-Z0-9_]{0,29}', schema):
        raise ValueError('Esquema de identidades inválido.')
    cur.execute('SELECT column_name FROM all_tab_columns WHERE owner=:owner AND table_name=\'AUTH_USERS\'', owner=schema)
    present = {row[0] for row in cur.fetchall()}
    changed = []
    for name, definition in COLUMNS.items():
        if name not in present:
            cur.execute(f'ALTER TABLE {schema}.AUTH_USERS ADD ({name} {definition})')
            changed.append(name)
    return changed
