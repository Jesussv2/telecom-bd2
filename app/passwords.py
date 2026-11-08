"""Perfiles de contraseña explícitos; solo se ejecutan costes conocidos y acotados."""
import hashlib
import hmac
import json
import re

LEGACY = {'n': 16384, 'r': 8, 'p': 1, 'dklen': 64}
CURRENT = {'n': 16384, 'r': 8, 'p': 5, 'dklen': 64}
LEGACY_JSON = json.dumps(LEGACY, sort_keys=True, separators=(',', ':'))
CURRENT_JSON = json.dumps(CURRENT, sort_keys=True, separators=(',', ':'))
ALGORITHM = 'scrypt'


def profile(user):
    if user.get('password_algorithm', ALGORITHM) != ALGORITHM:
        return None
    try:
        params = json.loads(user.get('password_params', LEGACY_JSON))
    except (ValueError, TypeError):
        return None
    if not isinstance(params, dict) or any(type(v) is not int for v in params.values()):
        return None
    return params if params in (LEGACY, CURRENT) else None


def digest(password, salt, params=None):
    params = CURRENT if params is None else params
    if params not in (LEGACY, CURRENT) or not re.fullmatch(r'[a-f0-9]{32}', salt):
        raise ValueError('Perfil de contraseña no admitido.')
    return hashlib.scrypt(password.encode('utf-8'), salt=bytes.fromhex(salt),
                          maxmem=64 * 1024 * 1024, **params).hex()


def verify(password, user, dummy_salt, uniform=False):
    params = profile(user) if user else None
    salt = user.get('salt', '') if user else ''
    well_formed = bool(re.fullmatch(r'[a-f0-9]{32}', salt))
    salt = salt if well_formed else dummy_salt
    if uniform:
        # Las cuentas ausentes, antiguas y actuales pagan los mismos dos perfiles.
        old = digest(password, salt, LEGACY)
        new = digest(password, salt, CURRENT)
        candidate = old if params == LEGACY else new
    else:
        candidate = digest(password, salt, params or CURRENT)
    expected = user.get('password_hash', '') if user else ''
    valid_hash = isinstance(expected, str) and bool(re.fullmatch(r'[a-f0-9]{128}', expected))
    matches = hmac.compare_digest(candidate, expected if valid_hash else '0' * 128)
    return bool(user and params and well_formed and valid_hash and matches)


def fingerprint(user):
    return tuple(user.get(key) for key in ('salt', 'password_hash', 'password_algorithm', 'password_params'))
