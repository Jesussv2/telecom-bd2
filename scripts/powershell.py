"""Ejecuta Windows PowerShell 5.1 sin ventana para operaciones de DPAPI."""
import subprocess


def powershell(script,environment):
    # PowerShell 7 puede heredar rutas de módulos incompatibles a Windows PowerShell 5.1.
    environment={k:v for k,v in environment.items() if k.casefold()!='psmodulepath'}
    script="[Console]::OutputEncoding=[Text.UTF8Encoding]::new($false);\n"+script
    result=subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-Command',script],env=environment,
                          capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=60,
                          creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
    if result.returncode:
        raise RuntimeError('No se pudo leer o escribir el archivo privado protegido.')
    return result.stdout
