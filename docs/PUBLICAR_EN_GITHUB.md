# Publicar Telecom en GitHub

El proyecto se prepara para un repositorio privado. Estos pasos publican código y documentación; no alojan la aplicación ni trasladan las bases de datos.

## Antes de publicar

Revisar las diferencias y los archivos preparados. No usar `git add .` para incorporar resultados locales sin revisarlos. Los registros, credenciales, respaldos y configuraciones privadas están excluidos. Las evidencias públicas históricas ya versionadas se conservan aunque ahora se ignoren resultados nuevos.

```powershell
python -m scripts.revisar_repositorio --history
git status --short
git diff --cached --stat
```

La revisión incluye los nombres prohibidos y patrones de credenciales en las fuentes y los blobs históricos alcanzables desde HEAD, ramas y etiquetas. Excluye referencias internas de herramientas (`refs/codex/...`), que no se envían con el comando de publicación indicado; no usar `git push --mirror`. El modo adicional `--local-secrets`, ejecutado con el entorno privado del proyecto, contrasta también secretos locales conocidos solo en memoria; nunca los imprime. No es un detector universal: una credencial no reconocida ni disponible localmente puede requerir revisión adicional. El informe no almacena valores encontrados.

Si se encuentra un secreto histórico, detener la publicación y corregirlo; agregarlo a `.gitignore` después no borra la exposición. No reescribir el historial de un repositorio compartido sin coordinarlo.

El modo `--local-secrets` usa claves de perfiles/configuración ya disponibles en el entorno privado, sin conectar ni iniciar motores. No contrasta verificadores de usuarios ni sesiones almacenados dentro de Oracle. La revisión del paquete académico conserva su comprobación adicional con las identidades cuando se genera esa entrega.

## Crear el repositorio

En GitHub, crear `telecom-bd2` como **Private**, sin README, licencia ni `.gitignore` iniciales, porque el proyecto ya los administra localmente. El equipo todavía no ha elegido una licencia de redistribución.

Copiar la URL HTTPS que GitHub muestra. En PowerShell, dentro del proyecto, sustituir `TU_USUARIO` por el propietario real:

```powershell
git remote add origin https://github.com/TU_USUARIO/telecom-bd2.git
git push -u origin master
```

La rama actual es `master`; no es necesario renombrarla. Si ya existe un remoto llamado `origin`, comprobar su destino antes de agregar o cambiar otro. Usar la autenticación normal de Git/GitHub Desktop; no escribir tokens en la URL, archivos o chat. No usar `--force` ni reiniciar Git: se conserva el historial local existente.

Para publicarlo desde GitHub Desktop, agregar el repositorio local existente y usar Publish repository manteniendo la opción privada; comprobar el propietario y visibilidad antes de confirmar.

## Incorporar a Fabrizio

Desde Settings → Collaborators → Add people, invitar su **usuario de GitHub** y esperar a que acepte. No confundirlo con `fabrizio.castillo` de Telecom. La cuenta del servicio de código no crea una cuenta en Oracle ni comparte una base en ejecución.

Después de publicar, revisar Actions. Los controles comprueban código, pruebas aisladas y referencia del escritorio; no disponen de los motores ni credenciales locales y no acreditan la recuperación H15.

## Trabajar en equipo

```powershell
git switch -c mejora-descripcion
# Editar y comprobar los archivos elegidos.
git add ruta/del/archivo
git commit -m "Describir el cambio"
git push -u origin mejora-descripcion
```

Abrir una pull request y pedir revisión al otro integrante. Traer cambios con `git pull --ff-only` antes de iniciar trabajo; si hay divergencias o cambios locales, revisarlos en lugar de forzar o borrar archivos.

Las exportaciones académicas y documentos finales se comparten aparte mediante la entrega preparada; los respaldos operativos cifrados y sus claves no se adjuntan al repositorio ni a sus releases.

Referencias oficiales: [invitar colaboradores](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/repository-access-and-collaboration/inviting-collaborators-to-a-personal-repository), [tratamiento de datos sensibles](https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/removing-sensitive-data-from-a-repository) y [clonar un repositorio](https://docs.github.com/en/repositories/creating-and-managing-repositories/cloning-a-repository).
