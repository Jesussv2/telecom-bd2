"""Comprueba una recuperación aislada sin necesitar contraseñas de personas reales."""
import json
import os
import secrets
import uuid
import oracledb
STAGE='configuracion'


def check():
    global STAGE
    config=json.loads(os.environ['BD2_AUTH_RESTORE_CONFIG'])
    os.environ['TELECOM_AUTH_SCHEMA']=config.pop('schema')
    from web_api.identity import Store
    state=Store(config)
    name='restore.'+uuid.uuid4().hex[:12];password='Prueba-'+secrets.token_hex(20)
    try:
        STAGE='sesiones_antiguas'
        with state.db() as run:
            if run('SELECT COUNT(*) FROM auth_sessions').fetchone()[0]:raise RuntimeError('Se conservaron sesiones antiguas en el destino.')
        STAGE='crear_cuenta_sintetica'
        state.seed({name:{'display':'Recuperación sintética','role':'reader','password':password}})
        STAGE='autenticar_cuenta_sintetica'
        token,user=state.login(name,password,'restauracion:aislada')
        if state.session(token)['username']!=name or user['role']!='reader':raise RuntimeError('La copia restaurada no autentica.')
        state.logout(token,name)
        denied=0
        with oracledb.connect(**config) as conn,conn.cursor() as cur:
            for index,sql in enumerate([f'DELETE FROM {os.environ["TELECOM_AUTH_SCHEMA"]}.AUTH_USERS WHERE 1=0',
                        f'DELETE FROM {os.environ["TELECOM_AUTH_SCHEMA"]}.AUTH_EVENTS WHERE 1=0',
                        'SELECT username FROM TELECOM_AUTH_OWNER.AUTH_USERS WHERE 1=0',
                        'SELECT id_cliente FROM TELECOM_OWNER.CLIENTE WHERE 1=0']):
                STAGE='permiso_prohibido_'+str(index)
                try:cur.execute(sql)
                except oracledb.DatabaseError as exc:
                    # Oracle 26ai también expresa la falta de permiso como ORA-41900.
                    if exc.args[0].code not in (942,1031,41900):raise
                    denied+=1
                else:raise RuntimeError('El usuario de recuperación excede los permisos previstos.')
        return {'sesiones_previas_invalidadas':True,'autenticacion_y_permisos':True,'cuenta_sintetica':True,'permisos_prohibidos_rechazados':denied}
    finally:state.close()


if __name__=='__main__':
    try:print(json.dumps(check()))
    except Exception as exc:
        print(json.dumps({'status':'FALLIDO','error_type':type(exc).__name__,'oracle_code':getattr(exc.args[0],'code',None) if exc.args else None,'stage':STAGE}))
        raise SystemExit(1) from None
