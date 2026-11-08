"""El escritorio normal solo puede abrir su copia de comparación."""
import json
import os
import re


def profile_environment(config, readonly=False):
    tag=config.get('tag','')
    if not re.fullmatch(r'[a-f0-9]{12}',tag):
        raise PermissionError('Falta un perfil de comparación válido. Ejecuta Preparar-Comparacion.cmd.')
    prefix='BD2_D_'+tag.upper()
    role='reader' if readonly else 'operator'
    account=config.get(role,{})
    if (config.get('schema')!=prefix+'_B' or config.get('mongo_db')!='telecom_desktop_'+tag
        or account.get('oracle_user')!=prefix+('_R' if readonly else '_O')
        or account.get('mongo_user')!='desktop_'+role):
        raise PermissionError('El perfil no identifica una copia aislada de escritorio.')
    return {
        'TELECOM_DESKTOP_COMPARISON':tag,'TELECOM_ORACLE_SCHEMA':config['schema'],
        'ORACLE_DSN':config['oracle_dsn'],'ORACLE_USER':account['oracle_user'],'ORACLE_PASSWORD':account['oracle_password'],
        'MONGO_HOST':'127.0.0.1','MONGO_PORT':'27018','MONGO_DB':config['mongo_db'],'MONGO_AUTH_SOURCE':config['mongo_db'],
        'MONGO_USER':account['mongo_user'],'MONGO_PASSWORD':account['mongo_password'],
        'TELECOM_READONLY':'1' if readonly else '0',
    }


def configure_profile():
    raw=os.environ.pop('TELECOM_DESKTOP_PROFILE','')
    if not raw:
        raise PermissionError('Abre Abrir-Aplicacion.cmd o Abrir-Consulta.cmd; el escritorio necesita su perfil de comparación.')
    os.environ.update(profile_environment(json.loads(raw),os.environ.get('TELECOM_READONLY')=='1'))


def make_service():
    from app.database import BUSINESS_SCHEMA
    from app.service import Service
    tag=os.environ.get('TELECOM_DESKTOP_COMPARISON','')
    role='R' if os.environ.get('TELECOM_READONLY')=='1' else 'O'
    prefix='BD2_D_'+tag.upper()
    if (not re.fullmatch(r'[a-f0-9]{12}',tag) or BUSINESS_SCHEMA!=prefix+'_B'
        or os.environ.get('ORACLE_USER')!=prefix+'_'+role
        or os.environ.get('MONGO_DB')!='telecom_desktop_'+tag
        or os.environ.get('MONGO_AUTH_SOURCE')!=os.environ.get('MONGO_DB')
        or os.environ.get('MONGO_USER')!='desktop_'+('reader' if role=='R' else 'operator')):
        raise PermissionError('Se rechazó el acceso del escritorio a un entorno distinto de su copia de comparación.')
    service=Service()
    service.comparison=True
    return service
