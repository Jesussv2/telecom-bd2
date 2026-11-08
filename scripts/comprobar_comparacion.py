"""Prueba permisos y CRUD del escritorio sobre su copia; no modifica el origen."""
import json
import os
import uuid
import time
from datetime import datetime,timezone
import oracledb
from pymongo.errors import OperationFailure
from app.desktop_environment import configure_profile,make_service


def check_ui(readonly):
    import tkinter as tk
    from unittest.mock import patch
    from app.desktop import App
    original=tk.Tk.__init__
    def hidden(window,*args,**kwargs):
        original(window,*args,**kwargs);window.withdraw()
    with patch.object(tk.Tk,'__init__',hidden):app=App()
    errors=[];app.report_callback_exception=lambda *args:errors.append(type(args[1]).__name__)
    def wait():
        deadline=time.monotonic()+10
        while app.pending is not None and time.monotonic()<deadline:
            app.update();time.sleep(.01)
        app.update()
        if app.pending is not None or errors:raise RuntimeError('El escritorio no completó la consulta.')
    try:
        wait();app.group('Clientes y servicios');wait()
        if 'Comparación' not in app.title() or not app.tree.get_children():raise RuntimeError('No abrió la interfaz de comparación.')
        app.tree.selection_set('0');app.update()
        if readonly and any(button.instate(['!disabled']) for button in [app.new_button,app.edit_button,app.delete_button]):
            raise RuntimeError('La interfaz de consulta habilitó controles de escritura.')
        return 'Interfaz Tk verificada con datos de la copia y permisos del rol'
    finally:app.close()


def check():
    configure_profile()
    service=make_service();checks=[];created=None
    try:
        counts=service.overview()
        if len(counts)!=15:
            raise RuntimeError('La copia no incluye todos los módulos.')
        for owner in ['TELECOM_OWNER','TELECOM_AUTH_OWNER']:
            table='CLIENTE' if owner=='TELECOM_OWNER' else 'AUTH_USERS'
            with service.oracle() as conn,conn.cursor() as cur:
                for statement in [f'SELECT COUNT(*) FROM {owner}.{table}',f'UPDATE {owner}.{table} SET '+('nombre=nombre' if table=='CLIENTE' else 'display=display')+' WHERE 1=0']:
                    try:cur.execute(statement)
                    except oracledb.DatabaseError as exc:
                        if exc.args[0].code not in (942,1031,41900):raise
                    else:raise RuntimeError('El escritorio tiene acceso al origen de la web.')
        try:service.mongo['telecom_operaciones'].logs_tecnicos.find_one()
        except OperationFailure as exc:
            if exc.code!=13:raise
        else:raise RuntimeError('El escritorio puede consultar MongoDB de la web.')
        checks.append('Acceso al negocio y a identidades de la web rechazado')
        if service.readonly:
            try:service.delete('CLIENTE',1)
            except PermissionError:pass
            else:raise RuntimeError('La consulta aceptó una escritura.')
            from app.database import BUSINESS_SCHEMA
            with service.oracle() as conn,conn.cursor() as cur:
                try:cur.execute(f'UPDATE {BUSINESS_SCHEMA}.CLIENTE SET nombre=nombre WHERE 1=0')
                except oracledb.DatabaseError as exc:
                    if exc.args[0].code not in (1031,41900):raise
                else:raise RuntimeError('Oracle permite escribir al lector de comparación.')
            try:service.db.logs_tecnicos.update_one({'_id':None},{'$set':{'mensaje':'no debe escribirse'}})
            except OperationFailure as exc:
                if exc.code!=13:raise
            else:raise RuntimeError('MongoDB permite escribir al lector de comparación.')
            checks.append('Consulta protegida en interfaz y ambos motores')
        else:
            document=str(80000000+uuid.uuid4().int%10000000)
            values={'tipo_documento':'DNI','numero_documento':document,'nombre':'Comparación temporal '+uuid.uuid4().hex,
                    'correo':'','telefono_contacto':'','fecha_registro':datetime.now(timezone.utc).isoformat(),'estado':'ACTIVO'}
            created=service.save('CLIENTE',values)
            values['nombre']='Comparación editada'
            service.save('CLIENTE',values,created)
            if not any(row['nombre']=='Comparación editada' for row in service.list('CLIENTE',document)):
                raise RuntimeError('El CRUD de comparación no conservó la edición.')
            service.delete('CLIENTE',created);created=None
            from scripts.modelo_telecom import fixture
            from app.metadata import fields
            from app.formatting import nested
            from app.serialization import json_safe
            _,docs=fixture();row=docs['logs_tecnicos'][0]
            payload={path:json_safe(nested(row,path)) for path,spec in fields('logs_tecnicos').items() if not spec.get('readonly') and nested(row,path) is not None}
            key=service.save('logs_tecnicos',payload)
            try:
                service.save('logs_tecnicos',dict(payload,mensaje='Comparación editada'),key)
                if service.db.logs_tecnicos.find_one({'_id':key})['mensaje']!='Comparación editada':
                    raise RuntimeError('El CRUD MongoDB de comparación no conservó la edición.')
            finally:service.delete('logs_tecnicos',key)
            checks.append('CRUD independiente en Oracle y MongoDB con limpieza')
        if service.overview()!=counts:raise RuntimeError('La comprobación dejó registros temporales en la copia.')
        checks.append(check_ui(service.readonly))
        return {'readonly':service.readonly,'counts':counts,'checks':checks}
    finally:
        if created is not None:service.delete('CLIENTE',created)
        service.close()


if __name__=='__main__':
    try:print(json.dumps(check(),ensure_ascii=False))
    except Exception as exc:
        print('No se verificó la copia de escritorio: '+type(exc).__name__)
        raise SystemExit(1) from None
