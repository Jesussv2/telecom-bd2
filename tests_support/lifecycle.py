"""Limpieza comercial por transiciones válidas, exclusivamente en pruebas aisladas."""
from app.database import BUSINESS_SCHEMA as SCHEMA
from app.metadata import fields
from tests_support.safety import require_isolated


def prepare_line_removal(service, key):
    require_isolated()
    def read(name, primary, value):
        with service.oracle() as conn, conn.cursor() as cur:
            cur.execute(f'SELECT {",".join(fields(name))} FROM {SCHEMA}.{name} WHERE {primary}=:id', id=int(value))
            row = cur.fetchone()
            return dict(zip(fields(name), row)) if row else None
    def save(name, row):
        from web_api.changes import version
        values = {key: value for key, value in row.items() if not fields(name)[key].get('readonly')}
        key = row[next(iter(fields(name)))]
        if hasattr(service, 'get'):
            service.save(name, values, key, expected=version(service.get(name, str(key))), actor='prueba:limpieza')
        else:
            service.save(name, values, key)
    line = read('LINEA', 'id_linea', key)
    if not line:
        return
    contract = read('CONTRATO', 'id_contrato', line['id_contrato'])
    if contract and contract['estado'] == 'ACTIVO':
        if line['estado'] == 'ACTIVA':
            line['estado'] = 'SUSPENDIDA'
            save('LINEA', line)
        contract['estado'] = 'SUSPENDIDO'
        save('CONTRATO', contract)
