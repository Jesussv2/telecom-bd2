"""Invariantes contrato/línea y orden común de bloqueo: contrato antes de línea."""
from app.database import BUSINESS_SCHEMA as SCHEMA
from app.errors import BusinessError, ConcurrentChange


def lock(cur, name, data=None, key=None):
    if name not in ('CONTRATO', 'LINEA'):
        return
    if name == 'CONTRATO' and data is not None:
        if data.get('id_cliente') is not None:
            cur.execute(f'SELECT id_cliente FROM {SCHEMA}.CLIENTE WHERE id_cliente=:key FOR UPDATE WAIT 5', key=int(data['id_cliente']))
            cur.fetchone()
        if data.get('id_plan') is not None:
            cur.execute(f'SELECT id_plan FROM {SCHEMA}.PLAN_SERVICIO WHERE id_plan=:key FOR UPDATE WAIT 5', key=int(data['id_plan']))
            cur.fetchone()
    parents = set()
    previous_parent = None
    if name == 'CONTRATO' and key is not None:
        parents.add(int(key))
    if name == 'LINEA':
        if key is not None:
            cur.execute(f'SELECT id_contrato FROM {SCHEMA}.LINEA WHERE id_linea=:key', key=int(key))
            row = cur.fetchone()
            if row:
                previous_parent = row[0]
                parents.add(previous_parent)
        if data is not None:
            parents.add(int(data['id_contrato']))
    for parent in sorted(parents):
        cur.execute(f'SELECT id_contrato FROM {SCHEMA}.CONTRATO WHERE id_contrato=:key FOR UPDATE WAIT 5', key=parent)
        cur.fetchone()
    if name == 'LINEA' and key is not None:
        cur.execute(f'SELECT id_contrato FROM {SCHEMA}.LINEA WHERE id_linea=:key FOR UPDATE WAIT 5', key=int(key))
        current = cur.fetchone()
        if current and current[0] != previous_parent:
            raise ConcurrentChange('Otro usuario reasignó esta línea. Actualiza el registro antes de continuar.')


def ensure_line_can_leave(cur, key):
    cur.execute(f'SELECT l.id_contrato,c.estado FROM {SCHEMA}.LINEA l JOIN {SCHEMA}.CONTRATO c ON c.id_contrato=l.id_contrato WHERE l.id_linea=:key', key=int(key))
    row = cur.fetchone()
    if row and row[1] == 'ACTIVO':
        cur.execute(f'SELECT COUNT(*) FROM {SCHEMA}.LINEA WHERE id_contrato=:parent AND id_linea<>:key', parent=row[0], key=int(key))
        if not cur.fetchone()[0]:
            raise BusinessError('No puedes eliminar ni reasignar la única línea de un contrato activo. Suspende primero la línea y el contrato.')


def validate(cur, name, data, key=None):
    if name == 'CONTRATO' and key is not None:
        cur.execute(f'SELECT estado FROM {SCHEMA}.LINEA WHERE id_contrato=:key', key=int(key))
        lines = [row[0] for row in cur]
        if data['estado'] == 'ACTIVO' and not lines:
            raise BusinessError('El contrato necesita una línea asociada para activarse. Utiliza el alta conjunta o registra primero una línea suspendida.')
        if data['estado'] != 'ACTIVO' and 'ACTIVA' in lines:
            raise BusinessError('Suspende o da de baja la línea activa antes de suspender o cancelar el contrato.')
    if name == 'LINEA':
        cur.execute(f'SELECT estado FROM {SCHEMA}.CONTRATO WHERE id_contrato=:key', key=int(data['id_contrato']))
        parent = cur.fetchone()
        if parent and data['estado'] == 'ACTIVA' and parent[0] != 'ACTIVO':
            raise BusinessError('Solo puedes activar una línea cuando su contrato está activo.')
        if key is not None:
            cur.execute(f'SELECT id_contrato FROM {SCHEMA}.LINEA WHERE id_linea=:key', key=int(key))
            previous = cur.fetchone()
            if previous and previous[0] != data['id_contrato']:
                ensure_line_can_leave(cur, key)
