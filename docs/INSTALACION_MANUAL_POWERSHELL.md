# Instalar Telecom desde GitHub con PowerShell

Para la mayoría de instalaciones, usa primero la [guía breve con el asistente](INSTALAR_DESDE_GITHUB.md). Este documento conserva los pasos manuales para diagnóstico y configuración avanzada.

Esta guía permite descargar e instalar el proyecto desde la terminal de **Windows**, en una computadora que todavía no tiene Telecom. Los ejemplos usan la cuenta de Fabrizio y el respaldo académico de **900 registros**. La instalación crea sus propias claves y bases locales.

Ejecuta los bloques **en orden, uno por uno**. Si un comando falla, detente y resuelve el error antes de continuar. No pegues toda la guía de una sola vez. Los comandos se ejecutan en **PowerShell de Windows**, no dentro de Ubuntu/WSL, Git Bash ni la terminal de Python.

La descarga e instalación se lanzan por comandos. Windows puede pedir permisos o reiniciar; GitHub puede abrir el navegador para autenticarte y Docker Desktop requiere aceptar sus términos al iniciarse por primera vez. El ingreso a Telecom y el cambio de contraseña se hacen en el navegador.

## Antes de empezar

- Windows de 64 bits compatible con los [requisitos actuales de Docker Desktop](https://docs.docker.com/desktop/setup/install/windows-install/), virtualización habilitada y permisos para instalar programas.
- Al menos 8 GB de RAM y, como referencia, 20 GB libres. Oracle tiene un límite de 3 GB y necesita memoria adicional para Windows y los demás programas.
- Internet estable: se descargan dependencias y la imagen de Oracle.
- Haber aceptado la invitación al repositorio privado `Jesussv2/telecom-bd2` con tu propia cuenta de GitHub.
- Recibir de Jesús `Entrega_BD2_Telecom_20261110b.zip` y guardarlo, por ejemplo, en Descargas. **Este archivo no está en GitHub.**

Tu cuenta de GitHub permite descargar el código. `fabrizio.castillo` es la cuenta de Telecom; las credenciales del equipo de Jesús no se copian.

## Paso 1: Instala los programas necesarios

### Preparar Windows y WSL

Abre **PowerShell como administrador**, con tu mismo usuario de Windows, y comprueba WinGet y WSL:

```powershell
winget --version
wsl --status
```

Si `winget` no existe, instala o actualiza **Instalador de aplicación / App Installer** desde Microsoft Store. Si WSL todavía no está instalado, ejecuta:

```powershell
wsl --install
```

Reinicia si Windows lo solicita y después ejecuta:

```powershell
wsl --update
wsl --set-default-version 2
```

`wsl --install` puede instalar Ubuntu como distribución predeterminada. Aunque exista Ubuntu, continúa esta guía desde **PowerShell de Windows**. Si la virtualización está deshabilitada, habrá que habilitarla en BIOS/UEFI según el fabricante del equipo.

### Instalar Git, Python, Node, Docker y las herramientas MongoDB

Ejecuta **cada línea por separado** y espera a que termine. Revisa los permisos y acuerdos que muestre el instalador:

```powershell
winget install --id Git.Git --exact --source winget
winget install --id Python.Python.3.13 --exact --source winget --architecture x64 --scope user
winget install --id OpenJS.NodeJS.22 --exact --source winget
winget install --id Docker.DockerDesktop --exact --source winget
winget install --id MongoDB.DatabaseTools --exact --source winget
```

Estos identificadores seleccionan Python **3.13** y la familia Node **22**. El instalador de Telecom exige Python 3.13 y Node 22.14 o posterior. Database Tools aporta `mongorestore`, necesario para recuperar los 900 registros.

Para MongoDB Server, consulta las versiones disponibles y elige una de la familia **8.x**; el entorno original se comprobó con **8.3.4**:

```powershell
winget show --id MongoDB.Server --exact --source winget --versions
$versionMongo = Read-Host 'Escribe una version 8.x disponible en la lista (por ejemplo 8.3.4 si aparece)'
if ($versionMongo -notmatch '^8\.\d+\.\d+$') { throw 'Selecciona una version 8.x de la lista.' }
winget install --id MongoDB.Server --exact --source winget --version $versionMongo
```

La disponibilidad del catálogo puede cambiar. Si una versión no está disponible, no sustituyas automáticamente MongoDB por otra versión mayor. Las descargas manuales alternativas están en [Python](https://www.python.org/downloads/windows/), [Node.js](https://nodejs.org/), [Docker Desktop](https://www.docker.com/products/docker-desktop/), [MongoDB Server](https://www.mongodb.com/try/download/community) y [Database Tools](https://www.mongodb.com/try/download/database-tools).

El servicio MongoDB que cree el instalador puede usar el puerto 27017. Telecom arranca una instancia propia, con datos y configuración separados, en el **27018**.

### Configurar el PATH de Database Tools

Cierra las terminales después de instalar. Abre **PowerShell normal**, con el usuario de Windows que utilizará Telecom. El proyecto cifrará sus claves para ese usuario; no continúes con una cuenta administrativa distinta.

Si `mongorestore --version` no se reconoce, ejecuta este bloque. Ajusta la ruta si elegiste otra carpeta al instalar:

```powershell
$mongoToolsBin = 'C:\Program Files\MongoDB\Tools\100\bin'
if (-not (Test-Path -LiteralPath (Join-Path $mongoToolsBin 'mongorestore.exe'))) {
    throw 'No se encontro mongorestore.exe. Revisa donde se instalo Database Tools y ajusta $mongoToolsBin.'
}
$telecomUserPath = [Environment]::GetEnvironmentVariable('Path', 'User')
if (($telecomUserPath -split ';') -notcontains $mongoToolsBin) {
    [Environment]::SetEnvironmentVariable('Path', (($telecomUserPath, $mongoToolsBin) -join ';').Trim(';'), 'User')
}
$env:Path = $mongoToolsBin + ';' + $env:Path
mongorestore --version
```

Este bloque agrega la carpeta al PATH del usuario y de la terminal actual. No reemplaza las otras entradas.

### Verificar programas y arrancar Docker Desktop

```powershell
git --version
py -3.13 --version
node --version
npm.cmd --version
docker --version
mongorestore --version
```

Python debe mostrar `3.13.x`; Node, al menos `22.14.0`. Si un comando no se reconoce, revisa su instalación y vuelve a abrir PowerShell.

Inicia Docker Desktop desde la terminal:

```powershell
$dockerDesktop = @(
    "$env:ProgramFiles\Docker\Docker\Docker Desktop.exe",
    "$env:LOCALAPPDATA\Programs\DockerDesktop\Docker Desktop.exe"
) | Where-Object { Test-Path -LiteralPath $_ } | Select-Object -First 1
if (-not $dockerDesktop) { throw 'No se encontro Docker Desktop. Revisa su instalacion.' }
Start-Process -FilePath $dockerDesktop -WindowStyle Hidden
```

En el primer inicio, completa las pantallas de Docker Desktop y acepta sus términos si corresponde. Espera a que el motor Linux esté listo. Después comprueba:

```powershell
docker info --format '{{.OSType}}'
```

Debe imprimir **`linux`**. `docker --version` por sí solo solo comprueba el cliente; si `docker info` falla, resuelve el arranque de Docker antes de instalar Telecom.

## Paso 2: Descarga el proyecto desde GitHub

Acepta primero la invitación desde [las notificaciones de GitHub](https://github.com/notifications). En **PowerShell normal** ejecuta:

```powershell
New-Item -ItemType Directory -Force -Path C:\Proyectos | Out-Null
Set-Location C:\Proyectos
git clone https://github.com/Jesussv2/telecom-bd2.git
```

Si Git abre el navegador, ingresa con la cuenta de GitHub invitada al repositorio. Cuando termine correctamente:

```powershell
Set-Location C:\Proyectos\telecom-bd2
git remote -v
Get-ChildItem
```

Deberías ver `README.md`, `scripts`, `web` y `web_api`. **Clonar** significa descargar el código y su historial; todavía no instala bases ni copia los registros.

Si aparece `Repository not found`, comprueba que aceptaste la invitación y que Git está autenticado con la cuenta correcta. Si `telecom-bd2` ya existe, revisa su contenido; no la borres ni repitas la instalación encima. Usa una carpeta local fuera de OneDrive y del Escritorio sincronizado.

## Paso 3: Comprueba que todo está listo

Los siguientes comandos parten de la raíz del proyecto. Obtén la ruta de Python 3.13 y señala dónde guardaste el ZIP:

```powershell
Set-Location C:\Proyectos\telecom-bd2
$python313 = py -3.13 -c "import sys; print(sys.executable)"
if ($LASTEXITCODE -ne 0) { throw 'No se encontro Python 3.13 con el lanzador py.' }
$respaldoTelecom = Join-Path $env:USERPROFILE 'Downloads\Entrega_BD2_Telecom_20261110b.zip'
if (-not (Test-Path -LiteralPath $respaldoTelecom -PathType Leaf)) {
    throw 'El ZIP no esta en esa ruta. Ajusta $respaldoTelecom a su ubicacion real.'
}
```

Si lo guardaste en otra carpeta, define `$respaldoTelecom` con esa ruta completa. **No descomprimas ni modifiques el ZIP.** Comprueba las herramientas y el respaldo:

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File scripts/Instalar-Telecom.ps1 -Modo Comprobar -PythonBase $python313 -PaqueteRespaldo $respaldoTelecom
if ($LASTEXITCODE -ne 0) { throw 'La comprobacion fallo. Resuelve los problemas antes de instalar.' }
```

Este modo comprueba sin crear perfiles ni motores. El resultado debe tener `problemas: []`, `configuracion_existente: false` y, dentro de `respaldo`, `status: RESPALDO_VERIFICADO`. Si ya hay una configuración, detente y revisa a qué instalación pertenece.

Si vas a elegir la instalación sin ZIP, omite la variable del respaldo y su comprobación de archivo; ejecuta el mismo comando anterior **sin** `-PaqueteRespaldo $respaldoTelecom`.

## Paso 4: Instala Telecom

Usa la misma terminal para conservar `$python313` y `$respaldoTelecom`. Si la cerraste, vuelve a definirlas siguiendo el paso 3. Mantén Docker funcionando y comprueba que los puertos de Telecom estén libres:

```powershell
Get-NetTCPConnection -State Listen -ErrorAction SilentlyContinue |
    Where-Object { $_.LocalPort -in @(1521, 27018, 8770) } |
    Select-Object LocalAddress, LocalPort, OwningProcess
```

Si aparecen resultados, identifica qué programa los usa antes de continuar. No cierres procesos ni borres contenedores que puedan pertenecer a otra instalación. Elige **solo una** de las dos opciones siguientes.

### Opción A (recomendada): con los 900 registros del equipo

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File scripts/Instalar-Telecom.ps1 -Modo Instalar -PythonBase $python313 -PaqueteRespaldo $respaldoTelecom -UsuarioInicial fabrizio.castillo -NombreInicial 'Fabrizio Castillo Jorge'
if ($LASTEXITCODE -ne 0) { throw 'La instalacion fallo. Conserva el perfil y los registros para revisar el error.' }
```

El comando recibe la ruta del ZIP directamente, sin abrir un selector de archivos. Descarga las dependencias y Oracle, compila la interfaz, crea las bases, importa los 900 registros y arranca la web. **Espera sin cerrar la terminal**. Al terminar correctamente muestra:

```text
Telecom instalado con 900 registros de negocio y claves propias. La cuenta personal debe cambiar su clave inicial.
```

### Opción B: instalación limpia con 450 registros (30 por entidad)

Úsala si vas a trabajar con la muestra inicial sin respaldo. No ejecutes esta opción antes de la A: la recuperación de 900 registros exige una instalación nueva.

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File scripts/Instalar-Telecom.ps1 -Modo Instalar -PythonBase $python313 -UsuarioInicial fabrizio.castillo -NombreInicial 'Fabrizio Castillo Jorge'
if ($LASTEXITCODE -ne 0) { throw 'La instalacion fallo. Revisa el mensaje antes de continuar.' }
```

Si falla una instalación, conserva `%USERPROFILE%\BD2-Tools`, contenedores y volúmenes. Revisa [Problemas frecuentes](#problemas-frecuentes) antes de intentar continuar.

## Paso 5: Entra por primera vez

Comprueba la disponibilidad y muestra tu clave inicial en tu terminal privada:

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File scripts/Estado-Web.ps1
powershell.exe -NoProfile -ExecutionPolicy Bypass -File scripts/Ver-Accesos-Web.ps1
```

El estado esperado es `ready`, con las dependencias disponibles. Busca `Cuenta individual: fabrizio.castillo / Clave inicial: ...`. Abre la aplicación:

```powershell
Start-Process 'http://127.0.0.1:8770/'
```

Entra con `fabrizio.castillo` y la clave mostrada. Elige la nueva contraseña directamente en Telecom. Esta cuenta administra **tu instalación local**. No compartas capturas ni redirijas la salida de accesos a archivos; la clave inicial deja de servir después del cambio y el script no recupera tu contraseña nueva.

## Paso 6: Uso diario

En una terminal nueva, vuelve a la carpeta del proyecto. Ejecuta cada comando cuando necesites esa acción; no pegues juntos los comandos de abrir y detener.

Para iniciar la aplicación y abrirla:

```powershell
Set-Location C:\Proyectos\telecom-bd2
powershell.exe -NoProfile -ExecutionPolicy Bypass -File scripts/Abrir-Web.ps1
```

Para consultar su estado:

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File scripts/Estado-Web.ps1
```

Para detener solo la web:

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File scripts/Detener-Web.ps1
```

Para detener la web y después ambas bases del proyecto:

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File scripts/Detener-Web.ps1
powershell.exe -NoProfile -ExecutionPolicy Bypass -File scripts/Detener-Entorno.ps1
```

Para descargar cambios posteriores del equipo:

```powershell
Set-Location C:\Proyectos\telecom-bd2
git pull --ff-only
```

`git pull` actualiza el código; no vuelve a importar los 900 registros ni actualiza automáticamente dependencias, compilaciones o esquemas. Sigue las instrucciones de cada cambio antes de reiniciar. Para trabajar con ramas y pull requests, consulta [CONTRIBUTING.md](../CONTRIBUTING.md).

## Problemas frecuentes

| Mensaje | Qué hacer |
|---|---|
| `Python 3.13 no encontrado.` | Reinstala Python 3.13 marcando **"Add python.exe to PATH"**. Cierra y abre PowerShell. |
| `Se requiere Python 3.13 para las versiones fijadas.` | Tienes otra versión de Python primero en el PATH. Indica la ruta de la 3.13 (ver el ejemplo debajo de la tabla). |
| `Node.js y npm no encontrados.` / `Se requiere Node.js 22.14 o posterior.` | Instala o actualiza Node.js LTS y reabre PowerShell. |
| `Docker Desktop CLI no encontrado.` | Instala Docker Desktop y ábrelo al menos una vez. |
| `Inicia Docker Desktop y vuelve a ejecutar el instalador.` | Abre Docker Desktop, espera a *Engine running* y repite el paso 4. |
| `MongoDB Server no encontrado. Indica -MongoServidor.` | Instala MongoDB Server. Si lo instalaste en otra carpeta, indica la ruta de `mongod.exe` (ver ejemplo). |
| `Falta MongoDB Database Tools: mongorestore debe estar en PATH.` | Instala Database Tools, agrega su carpeta `bin` al PATH ([cómo](#agregar-mongodb-database-tools-al-path)) y reabre la ventana. |
| `El respaldo no es el corte aprobado o esta incompleto/alterado.` | El ZIP no es el correcto o se dañó al copiarlo. Pide a Jesús que te lo vuelva a enviar y no lo modifiques. |
| Error de *socket* o de puerto en uso | Otro programa usa el puerto 1521, 27018 u 8770. Averigua cuál con `Get-NetTCPConnection -LocalPort 1521` y ciérralo. |
| `El directorio no esta vacio.` | Ya existe `%USERPROFILE%\BD2-Tools`, quizá de un intento anterior. **No la borres sin revisarla**: avisa al equipo. |
| `El contenedor bd2-oracle ya existe.` / `El volumen bd2-oracle-data ya existe.` | Ya hay un Oracle de Telecom en Docker. No lo elimines sin revisar; avisa al equipo. |
| `Instalacion iniciada previamente.` o la instalación se detuvo a mitad | No borres nada. Envía al equipo el mensaje y los archivos de `%USERPROFILE%\BD2-Tools\logs`. |
| `Las bases estan preparadas, pero la web no paso la comprobacion…` | Ejecuta `Estado-Web.cmd` y revisa `%USERPROFILE%\BD2-Tools\logs`. |

Ejemplo para indicar las rutas de Python o MongoDB a mano. Ajusta las rutas a tu equipo y agrega `-PaqueteRespaldo "ruta\del\zip"` si usas la opción A:

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File scripts/Instalar-Telecom.ps1 -Modo Instalar -UsuarioInicial fabrizio.castillo -NombreInicial 'Fabrizio Castillo Jorge' -PythonBase "$env:LOCALAPPDATA\Programs\Python\Python313\python.exe" -MongoServidor "C:\Program Files\MongoDB\Server\8.0\bin\mongod.exe"
```

---

## Detalles técnicos (referencia)

Esta sección no es necesaria para instalar. Explica qué hace el instalador por dentro y qué queda pendiente.

### Dónde se guarda cada cosa

- **Código:** la carpeta clonada, por ejemplo `C:\Proyectos\telecom-bd2`.
- **Datos privados, claves, entornos Python y registros:** `%USERPROFILE%\BD2-Tools`, fuera del repositorio. Las claves están cifradas con DPAPI para tu usuario de Windows y no sirven en otro equipo.
- **Configuración no secreta:** `config/runtime.json` dentro de esa carpeta (rutas de Docker y MongoDB, puerto web, nombre del contenedor y navegador de pruebas). Las claves van aparte, cifradas en `config/credentials.xml`.
- **Otra carpeta:** puedes elegirla con `-Directorio`. En ese caso, define `TELECOM_RUNTIME_ROOT` con la misma ruta antes de usar los lanzadores; si no, buscarán la carpeta predeterminada.
- **Resultados de la instalación con respaldo:** `%USERPROFILE%\BD2-Tools\logs\installation\restauracion.json` y `verificacion.json`.

### Modos del instalador

`scripts/Instalar-Telecom.ps1` tiene tres modos:

- `-Modo Comprobar`: es el predeterminado. Solo revisa herramientas y, si se indica, el ZIP.
- `-Modo Preparar`: crea el perfil cifrado y las claves, sin iniciar motores. Admite `-PaqueteRespaldo` para guardar una copia verificada del respaldo vinculada a ese perfil.
- `-Modo Instalar`: prepara el perfil si todavía no existe y ejecuta toda la instalación.

`Instalar-Con-Respaldo.cmd` equivale a `-Modo Instalar -PaqueteRespaldo …`. Pide el ZIP, el usuario y el nombre de forma interactiva.

Si el instalador no encuentra Python o MongoDB, indícalos con `-PythonBase 'ruta\python.exe'` o `-MongoServidor 'ruta\mongod.exe'`.

Durante la instalación, el instalador:

1. Crea los entornos Python e instala las dependencias fijadas.
2. Ejecuta `npm ci`, descarga Chromium de pruebas y compila React.
3. Crea Oracle con la imagen `gvenzl/oracle-free@sha256:366fe85702d764d81a0272b72e94e629290c27aa72a47825fcc45701a0633dac` (2 CPU, 3 GB), según la [documentación del mantenedor](https://github.com/gvenzl/oci-oracle-free/blob/main/README.md).
4. Inicia MongoDB autenticado como réplica `bd2rs` en el puerto 27018.
5. Prepara esquemas, permisos e identidades, y arranca la web con su supervisor.

Rechaza perfiles, contenedores, volúmenes o puertos ya en uso, para no sobrescribir datos. Si una etapa falla después de crear los motores, la marca queda en `INICIALIZANDO` y no se reintenta sola: conserva el perfil y sus registros para ver qué etapa falta, sin borrar volúmenes.

Los reportes PDF usan Arial de Windows y, si no está, las fuentes Vera incluidas en ReportLab.

### Verificación del respaldo de 900 registros

- El instalador lee únicamente `05_Exportaciones` del ZIP. No ejecuta el código histórico que contiene.
- También acepta la carpeta `05_Exportaciones` ya extraída y el ZIP nativo del mismo corte.
- Primero verifica el SHA256 del inventario contra [`config/respaldo_900.json`](../config/respaldo_900.json); después, el tamaño y el hash de sus 19 archivos.
- Un respaldo diferente requiere actualizar esa referencia a propósito; no se acepta recalcular sus hashes. Las huellas detectan diferencias con el corte aprobado, pero no son una firma digital del remitente.
- La importación de Oracle usa la API Data Pump del servidor y el driver de Python, sin el ejecutable `impdp`. La de MongoDB usa `mongorestore`.

### Condiciones y garantías de la importación

- Exige el contenedor creado por esa misma instalación, un esquema Oracle vacío y ninguna colección MongoDB de negocio.
- No borra ni mezcla registros, no usa opciones de reemplazo y no importa cuentas del equipo de Jesús.
- Después compara datos, restricciones, índices, validadores y permisos de lectura, y prueba las restricciones con datos temporales que luego revierte.
- La marca `INSTALADO` se escribe solo si la web pasa su comprobación de disponibilidad.
- Las marcas intermedias `INICIALIZANDO` o `BASES_PREPARADAS` impiden volver a importar sin aviso.
- El procedimiento es para una computadora nueva para el proyecto. No convierte una instalación ya cargada.

Comprobaciones realizadas en el equipo del proyecto:

- [Restauración real y lectura de los 900 registros desde la API](validacion_instalar_respaldo.json).
- [Preparación cifrada del perfil, cuenta personal y rechazo de un ZIP inválido](validacion_perfil_respaldo.json).

Ese ensayo usó cinco cuentas Oracle y una base MongoDB temporales sobre los motores existentes, que luego se eliminaron. No equivale a instalar los motores desde cero en otro equipo. Las pruebas unitarias están en `tests_web/test_install_backup.py` y no necesitan motores.

### Recuperación administrativa y otros cortes

Fuera de la instalación nueva, cualquier recuperación debe hacerse primero en destinos separados y compararse. No se importa encima de una base existente. El procedimiento está en [RESPALDOS_Y_RESTAURACION.md](RESPALDOS_Y_RESTAURACION.md).

El respaldo operativo con identidades es privado y requiere su propia clave transferible; sigue [RECUPERACION_OPERATIVA.md](RECUPERACION_OPERATIVA.md). Copiar un `credentials.xml` de otro usuario o equipo no sirve como recuperación.

### Registrar el ensayo H15

Seguir esta guía no cierra H15 por sí solo: hay que ejecutar la instalación en la computadora real de Fabrizio y registrar el resultado. Guarda lo siguiente:

- Versiones de las herramientas.
- Resultado de la instalación.
- Disponibilidad de los cinco accesos técnicos.
- Ingreso personal con cambio de clave.
- CRUD aislado, reportes y auditoría.
- Reinicio y restauración comparada.

Para la batería completa de pruebas, desde la raíz del proyecto ejecuta:

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File scripts/Validar-Proyecto.ps1 -Muestra ambos
```

La validación puede pausar y reabrir la web, y utiliza destinos de prueba aislados. Consulta [PRUEBAS_AISLADAS.md](PRUEBAS_AISLADAS.md). La fecha, el equipo y los fallos deben corresponder al ensayo que realmente se haga.

### Referencias de instalación por terminal

- [Microsoft: comandos de instalación con WinGet](https://learn.microsoft.com/windows/package-manager/winget/install).
- [Microsoft: instalar WSL y reiniciar Windows](https://learn.microsoft.com/windows/wsl/install).
- [Docker: instalación y requisitos para Windows](https://docs.docker.com/desktop/setup/install/windows-install/).
- [Catálogo de manifiestos de WinGet](https://github.com/microsoft/winget-pkgs/tree/master/manifests).
