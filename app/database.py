"""Nombres de esquema configurables; los identificadores nunca vienen de una petición."""
import os
import re


def schema_name(variable, default):
    value = os.environ.get(variable, default)
    if not re.fullmatch(r'[A-Z][A-Z0-9_]{0,29}', value):
        raise ValueError(f'Identificador Oracle inválido en {variable}.')
    return value


BUSINESS_SCHEMA = schema_name('TELECOM_ORACLE_SCHEMA', 'TELECOM_OWNER')
AUTH_SCHEMA = schema_name('TELECOM_AUTH_SCHEMA', 'TELECOM_AUTH_OWNER')
