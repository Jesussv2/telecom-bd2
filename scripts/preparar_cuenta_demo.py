"""Crea exclusivamente la cuenta ficticia autorizada, sin reemplazar claves existentes."""
import json
import os
from pathlib import Path
from web_api.identity import Store


def main():
    users = json.loads(os.environ['WEB_LOGIN_CONFIG'])
    data = users['lucia.demo']
    store = Store(json.loads(os.environ['WEB_AUTH_CONFIG']))
    try:
        if not any(user['username'] == 'lucia.demo' for user in store.users()):
            store.create_user('lucia.demo', data['display'], 'operator', False, data['password'], 'sistema:preparacion_demo')
        report = {'cuentas': store.users(), 'identidad_ficticia': 'lucia.demo',
                  'integrante_academico_confirmado': False, 'clave_publicada': False}
        path = Path(__file__).resolve().parents[1] / 'evidencias/correcciones_identidad/cuentas.json'
        path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8', newline='\n')
        print(json.dumps({'cuenta':'lucia.demo','ficticia':True,'clave_publicada':False}))
    finally:
        store.close()


if __name__ == '__main__':
    main()
