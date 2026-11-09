"""Cifrado autenticado de respaldos privados; clave protegida con DPAPI de Windows."""
import base64
import hashlib
import json
import os
from pathlib import Path
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from scripts.desktop_config import powershell


def protect_folder(path):
    env=dict(os.environ,BD2_PRIVATE_FOLDER=str(path))
    powershell("""$ErrorActionPreference='Stop'
$acl=[Security.AccessControl.DirectorySecurity]::new()
$acl.SetAccessRuleProtection($true,$false)
$account=[Security.Principal.WindowsIdentity]::GetCurrent().Name
$rule=[Security.AccessControl.FileSystemAccessRule]::new($account,'FullControl','ContainerInherit,ObjectInherit','None','Allow')
$acl.AddAccessRule($rule)
[IO.Directory]::SetAccessControl($env:BD2_PRIVATE_FOLDER,$acl)
$check=[IO.Directory]::GetAccessControl($env:BD2_PRIVATE_FOLDER,[Security.AccessControl.AccessControlSections]::Access)
if(-not $check.AreAccessRulesProtected){throw 'La carpeta privada no protege su DACL.'}
""",env)


def save_key(path,key):
    env=dict(os.environ,BD2_PRIVATE_KEY_PATH=str(path),BD2_PRIVATE_KEY=base64.b64encode(key).decode())
    powershell("$ErrorActionPreference='Stop'; ConvertTo-SecureString $env:BD2_PRIVATE_KEY -AsPlainText -Force | Export-Clixml -LiteralPath $env:BD2_PRIVATE_KEY_PATH",env)


def load_key(path):
    env=dict(os.environ,BD2_PRIVATE_KEY_PATH=str(path))
    raw=powershell("$ErrorActionPreference='Stop'; [Console]::OutputEncoding=[Text.UTF8Encoding]::new($false); $key=Import-Clixml -LiteralPath $env:BD2_PRIVATE_KEY_PATH; [Console]::Write([Net.NetworkCredential]::new('', $key).Password)",env)
    return base64.b64decode(raw,validate=True)


def encrypt(path,name,data,key,tag):
    nonce=os.urandom(12);cipher=AESGCM(key).encrypt(nonce,data,('telecom-auth-v1:'+tag+':'+name).encode())
    (path/name).write_bytes(cipher)
    return {'bytes':len(cipher),'sha256':hashlib.sha256(cipher).hexdigest(),'nonce':base64.b64encode(nonce).decode()}


def decrypt_files(path,manifest):
    path=Path(path).resolve();records=manifest['files']
    if set(records)!={'identidades.dmp.aes','metadatos.json.aes','exportacion.log.aes'}:
        raise ValueError('Archivos privados inesperados o ausentes.')
    encrypted={}
    for name,entry in records.items():
        file=(path/name).resolve()
        if not file.is_relative_to(path) or not file.is_file():raise ValueError('Archivo fuera del respaldo privado.')
        data=file.read_bytes()
        if len(data)!=entry['bytes'] or hashlib.sha256(data).hexdigest()!=entry['sha256']:
            raise ValueError('El respaldo privado fue alterado.')
        encrypted[name]=data
    key=load_key(path/'clave.dpapi.xml');result={}
    for name,data in encrypted.items():
        nonce=base64.b64decode(records[name]['nonce'],validate=True)
        if len(nonce)!=12:raise ValueError('Nonce privado inválido.')
        result[name]=AESGCM(key).decrypt(nonce,data,('telecom-auth-v1:'+manifest['tag']+':'+name).encode())
    return result
