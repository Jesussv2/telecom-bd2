"""Rechaza integración sin los destinos y cuentas efímeros del ejecutor."""
import json
import os
import re


def require_isolated():
    tag = os.environ.get('BD2_TEST_RUN_ID', '')
    if not re.fullmatch(r'[a-f0-9]{12}', tag):
        raise RuntimeError('Ejecuta scripts/Validar-Proyecto.ps1; integración requiere bases aisladas.')
    prefix = 'BD2_T_' + tag.upper()
    expected_db = 'telecom_test_' + tag
    configs = json.loads(os.environ.get('WEB_DB_CONFIG', '{}'))
    auth = json.loads(os.environ.get('WEB_AUTH_CONFIG', '{}'))
    checks = [
        os.environ.get('TELECOM_ORACLE_SCHEMA') == prefix + '_B',
        os.environ.get('TELECOM_AUTH_SCHEMA') == prefix + '_I',
        auth.get('user') == prefix + '_A',
        os.environ.get('ORACLE_USER') == prefix + '_O',
        os.environ.get('MONGO_DB') == expected_db,
        set(configs) == {'operator', 'reader'},
    ]
    for role, suffix in [('operator', '_O'), ('reader', '_R')]:
        config = configs.get(role, {})
        checks.extend([
            config.get('oracle_user') == prefix + suffix,
            config.get('mongo_db') == expected_db,
            config.get('mongo_auth_source') == expected_db,
            config.get('mongo_user') == 'test_' + role,
            config.get('oracle_dsn') == auth.get('dsn'),
        ])
    if not all(checks):
        raise RuntimeError('Configuración de integración rechazada: los destinos no pertenecen a esta ejecución.')
    return {'tag': tag, 'prefix': prefix, 'mongo_db': expected_db}
