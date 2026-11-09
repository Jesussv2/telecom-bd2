"""Perfil privado del escritorio, cifrado por Windows DPAPI para este usuario."""
import json
import os
import subprocess
import uuid
from pathlib import Path
from app.runtime import runtime_root

PROFILE=runtime_root()/'config/desktop.xml'


def powershell(script,environment):
    # PowerShell 7 puede heredar rutas de módulos incompatibles a Windows PowerShell 5.1.
    environment={k:v for k,v in environment.items() if k.casefold()!='psmodulepath'}
    script="[Console]::OutputEncoding=[Text.UTF8Encoding]::new($false);\n"+script
    result=subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-Command',script],env=environment,
                          capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=60,
                          creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
    if result.returncode:
        raise RuntimeError('No se pudo leer o escribir el perfil privado de comparación.')
    return result.stdout


def load_profile(path=PROFILE):
    env=dict(os.environ,BD2_DESKTOP_PROFILE_PATH=str(path))
    return json.loads(powershell("$ErrorActionPreference='Stop'; [Console]::OutputEncoding=[Text.UTF8Encoding]::new($false); $secret=Import-Clixml -LiteralPath $env:BD2_DESKTOP_PROFILE_PATH; [Console]::Write([Net.NetworkCredential]::new('', $secret).Password)",env))


def save_profile(config):
    pending=PROFILE.with_name('desktop_pending_'+uuid.uuid4().hex+'.xml')
    old=None
    env=dict(os.environ,BD2_DESKTOP_PROFILE_PATH=str(pending),BD2_DESKTOP_PROFILE_VALUE=json.dumps(config))
    try:
        powershell("""$ErrorActionPreference='Stop'
$secret=ConvertTo-SecureString $env:BD2_DESKTOP_PROFILE_VALUE -AsPlainText -Force
$secret | Export-Clixml -LiteralPath $env:BD2_DESKTOP_PROFILE_PATH
$acl=Get-Acl -LiteralPath $env:BD2_DESKTOP_PROFILE_PATH
$acl.SetAccessRuleProtection($true,$false)
$account=[Security.Principal.WindowsIdentity]::GetCurrent().Name
$rule=[Security.AccessControl.FileSystemAccessRule]::new($account,'FullControl','Allow')
$acl.AddAccessRule($rule)
Set-Acl -LiteralPath $env:BD2_DESKTOP_PROFILE_PATH -AclObject $acl
""",env)
        if load_profile(pending)!=config:
            raise RuntimeError('El perfil cifrado no coincide con el perfil generado.')
        if PROFILE.exists():
            old=PROFILE.with_name('desktop_previous_'+uuid.uuid4().hex+'.xml')
            PROFILE.rename(old)
        pending.replace(PROFILE)
    except Exception:
        if old is not None and old.exists() and not PROFILE.exists():
            old.rename(PROFILE)
        raise
    finally:
        pending.unlink(missing_ok=True)
