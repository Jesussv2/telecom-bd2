# Instalar Telecom en tu computadora (paso a paso)

Esta guía es para instalar Telecom en una computadora Windows **que todavía no tiene el proyecto**. Al terminar tendrás Oracle, MongoDB y la aplicación web funcionando en tu equipo, con tus propias claves y tu cuenta personal.

| Paso | Qué haces | ¿Modifica algo? |
|---|---|---|
| [1](#paso-1-instala-los-programas-necesarios) | Instalar los programas necesarios | Sí, instala programas |
| [2](#paso-2-descarga-el-proyecto-desde-github) | Descargar el proyecto desde GitHub | Crea la carpeta del proyecto |
| [3](#paso-3-comprueba-que-todo-está-listo) | Comprobar que todo está listo | No |
| [4](#paso-4-instala-telecom) | Instalar Telecom | Sí, crea las bases y la web |
| [5](#paso-5-entra-por-primera-vez) | Entrar por primera vez y cambiar tu clave | Solo tu clave |
| [6](#paso-6-uso-diario) | Uso diario: abrir, revisar y detener | — |

Si algo falla, busca el mensaje en [Problemas frecuentes](#problemas-frecuentes).

## Antes de empezar

Necesitas:

- **Windows 10 u 11 de 64 bits**, con permisos de administrador para instalar programas.
- **Al menos 8 GB de RAM**. Oracle usa 3 GB por sí solo.
- **Espacio en disco suficiente.** Se recomiendan 20 GB libres o más para la imagen de Oracle, las dependencias y los datos.
- **Internet estable.** La instalación descarga varios GB.
- Que Jesús te haya **invitado al repositorio** de GitHub.
- Para instalar los 900 registros (la opción recomendada): el archivo **`Entrega_BD2_Telecom_20261110.zip`**, que Jesús te envía aparte por Drive o USB. **No está en GitHub.**

> [!IMPORTANT]
> Tu cuenta de GitHub y tu usuario de Telecom (`fabrizio.castillo`) son cosas distintas. GitHub solo sirve para descargar el código. Las bases de datos y las claves se crean nuevas en tu computadora.

## Paso 1: Instala los programas necesarios

Instálalos en este orden. Si no se indica otra cosa, deja las opciones por defecto.

| # | Programa | Dónde descargarlo | Importante al instalar |
|---|---|---|---|
| 1 | **Git** | https://git-scm.com/download/win | Opciones por defecto. |
| 2 | **Python 3.13** | https://www.python.org/downloads/windows/ | ✅ Marca **"Add python.exe to PATH"** en la primera pantalla. Tiene que ser la versión **3.13**; ni la 3.12 ni la 3.14 sirven. |
| 3 | **Node.js** 22.14 o posterior | https://nodejs.org/ (versión LTS) | Opciones por defecto; incluye npm. |
| 4 | **Docker Desktop** | https://www.docker.com/products/docker-desktop/ | Acepta usar **WSL 2**. Reinicia si te lo pide, abre Docker Desktop una vez, acepta los términos y espera a que diga *Engine running*. |
| 5 | **MongoDB Server** (Community, versión 8) | https://www.mongodb.com/try/download/community | Elige **Complete**. Puedes dejar marcado "Install MongoDB as a Service": Telecom usa su propio servidor en el puerto 27018. |
| 6 | **MongoDB Database Tools** (solo para los 900 registros) | https://www.mongodb.com/try/download/database-tools | Después de instalarlo, agrega su carpeta `bin` al PATH (instrucciones abajo). |

### Agregar MongoDB Database Tools al PATH

1. Abre el menú Inicio, escribe **variables de entorno** y elige *Editar las variables de entorno del sistema*.
2. Pulsa **Variables de entorno…**.
3. En *Variables de usuario*, selecciona **Path** y pulsa **Editar…**.
4. Pulsa **Nuevo** y pega la carpeta donde se instaló `mongorestore.exe`, normalmente `C:\Program Files\MongoDB\Tools\100\bin`.
5. Acepta todas las ventanas.

### Verifica los programas

Cierra todas las ventanas de PowerShell, abre una nueva y ejecuta:

```powershell
git --version
python --version
node --version
docker --version
mongorestore --version
```

Deberías ver:

- `python --version` → `Python 3.13.x`
- `node --version` → `v22.14.0` o una versión más alta
- Los demás comandos muestran una versión, sin errores. Si no instalarás los 900 registros, puedes ignorar `mongorestore`.

> [!TIP]
> Si un comando dice *"no se reconoce como nombre de un cmdlet"*, ese programa no está en el PATH. Reinstálalo marcando la opción de PATH, o cierra y vuelve a abrir PowerShell.

## Paso 2: Descarga el proyecto desde GitHub

1. Acepta la invitación al repositorio. Llega a tu correo y también aparece en https://github.com/notifications.
2. En la página del repositorio, pulsa el botón verde **Code** y copia la dirección **HTTPS**.
3. Abre PowerShell y ejecuta lo siguiente, reemplazando la dirección por la que copiaste:

```powershell
mkdir C:\Proyectos -Force
cd C:\Proyectos
git clone https://github.com/Jesussv2/telecom-bd2.git
cd telecom-bd2
```

La primera vez, Git abre el navegador para que inicies sesión en GitHub. Es normal.

> [!WARNING]
> Usa una carpeta local como `C:\Proyectos`. **Evita el Escritorio y OneDrive**, porque la sincronización puede bloquear archivos durante la instalación. No copies `node_modules`, `.venv` ni archivos de configuración desde la computadora de otra persona.

*Alternativa sin comandos:* en GitHub Desktop, usa *File → Clone repository* y elige el repositorio.

## Paso 3: Comprueba que todo está listo

Este paso **no instala ni cambia nada**. Solo revisa que los programas estén bien.

1. Abre la carpeta `C:\Proyectos\telecom-bd2` en el Explorador de archivos.
2. Haz doble clic en **`Instalar-Telecom.cmd`**.
3. Verás un resultado como este:

```json
{
  "modo": "Comprobar",
  "problemas": [],
  "configuracion_existente": false
}
```

✅ Si `problemas` está vacío (`[]`), puedes continuar.
❌ Si aparece algún mensaje dentro de `problemas`, corrígelo con [Problemas frecuentes](#problemas-frecuentes) y repite este paso.

**Para comprobar también el ZIP de los 900 registros**, ejecuta esto en PowerShell, dentro de la carpeta del proyecto y con la ruta real del ZIP:

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File scripts/Instalar-Telecom.ps1 -Modo Comprobar -PaqueteRespaldo "C:\Users\TU_USUARIO\Downloads\Entrega_BD2_Telecom_20261110.zip"
```

En el resultado debe aparecer `"status": "RESPALDO_VERIFICADO"`.

## Paso 4: Instala Telecom

Antes de empezar:

- Abre **Docker Desktop** y espera a que diga *Engine running*.
- Cierra programas que ocupen los puertos **1521**, **27018** u **8770**, por ejemplo otra base Oracle.

Elige **una** de las dos opciones.

### Opción A (recomendada): con los 900 registros del equipo

1. Haz doble clic en **`Instalar-Con-Respaldo.cmd`**.
2. Se abre una ventana para elegir archivo. Selecciona **`Entrega_BD2_Telecom_20261110.zip`**. No lo descomprimas ni lo modifiques.
3. Cuando lo pida, escribe:
   - **Usuario personal:** `fabrizio.castillo`
   - **Nombre completo:** `Fabrizio Castillo Jorge`
4. Espera **sin cerrar la ventana**. El proceso:
   - descarga Oracle y las dependencias;
   - compila la interfaz;
   - crea las bases e importa los 900 registros;
   - verifica que todo coincida;
   - y arranca la web.

   La primera vez puede tardar bastante.
5. La instalación terminó bien si ves este mensaje:

   ```
   Telecom instalado con 900 registros de negocio y claves propias. La cuenta personal debe cambiar su clave inicial.
   ```

### Opción B: instalación limpia con datos de demostración (30 por entidad)

Úsala solo si no tienes el ZIP. En PowerShell, dentro de la carpeta del proyecto:

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File scripts/Instalar-Telecom.ps1 -Modo Instalar -UsuarioInicial fabrizio.castillo -NombreInicial 'Fabrizio Castillo Jorge'
```

> [!CAUTION]
> Si la instalación falla a mitad de camino, **no borres** la carpeta `%USERPROFILE%\BD2-Tools`, ni contenedores o volúmenes de Docker, para "volver a intentarlo". Copia el mensaje de error y revisa [Problemas frecuentes](#problemas-frecuentes). El instalador está hecho para no sobrescribir datos.

## Paso 5: Entra por primera vez

1. Haz doble clic en **`Ver-Accesos-Web.cmd`**.
2. Busca la línea con tu usuario:

   ```
   Cuenta individual: fabrizio.castillo / Clave inicial: ••••••••
   ```

3. Abre http://127.0.0.1:8770/ en tu navegador.
4. Entra con `fabrizio.castillo` y esa clave inicial. La aplicación te pedirá elegir **una clave nueva**.

Tu cuenta es **administradora de tu instalación local**.

> [!IMPORTANT]
> No compartas capturas de `Ver-Accesos-Web.cmd` ni tus claves. La clave inicial deja de funcionar cuando la cambias.

## Paso 6: Uso diario

Todos estos accesos están en la carpeta del proyecto:

| Quieres… | Haz doble clic en |
|---|---|
| Abrir la aplicación. Si hace falta, inicia Docker, Oracle, MongoDB y la web, y abre el navegador. | **`Abrir-Web.cmd`** |
| Ver si todo está funcionando | **`Estado-Web.cmd`** |
| Apagar la web | **`Detener-Web.cmd`** |
| Volver a ver las claves iniciales | **`Ver-Accesos-Web.cmd`** |

Para traer los cambios más recientes del equipo:

```powershell
cd C:\Proyectos\telecom-bd2
git pull --ff-only
```

Para colaborar con ramas y *pull requests*, sigue [CONTRIBUTING.md](../CONTRIBUTING.md).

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
- **Otra carpeta:** puedes elegirla con `-Directorio`. En ese caso, define `TELECOM_RUNTIME_ROOT` con la misma ruta antes de usar los lanzadores; si no, buscarán la carpeta predeterminada.
- **Resultados de la instalación con respaldo:** `%USERPROFILE%\BD2-Tools\logs\installation\restauracion.json` y `verificacion.json`.

### Modos del instalador

`scripts/Instalar-Telecom.ps1` tiene tres modos:

- `-Modo Comprobar`: es el predeterminado. Solo revisa herramientas y, si se indica, el ZIP.
- `-Modo Preparar`: crea el perfil cifrado y las claves, sin iniciar motores. Admite `-PaqueteRespaldo` para guardar una copia verificada del respaldo vinculada a ese perfil.
- `-Modo Instalar`: prepara el perfil si todavía no existe y ejecuta toda la instalación.

`Instalar-Con-Respaldo.cmd` equivale a `-Modo Instalar -PaqueteRespaldo …`. Pide el ZIP, el usuario y el nombre de forma interactiva.

Durante la instalación, el instalador:

1. Crea los entornos Python e instala las dependencias fijadas.
2. Ejecuta `npm ci`, descarga Chromium de pruebas y compila React.
3. Crea Oracle con la imagen `gvenzl/oracle-free` fijada por digest (2 CPU, 3 GB).
4. Inicia MongoDB autenticado como réplica `bd2rs` en el puerto 27018.
5. Prepara esquemas, permisos e identidades, y arranca la web con su supervisor.

Rechaza perfiles, contenedores, volúmenes o puertos ya en uso, para no sobrescribir datos.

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

### Escritorio

La versión de escritorio se prepara aparte, siguiendo [COMPARACION_ESCRITORIO.md](COMPARACION_ESCRITORIO.md). La referencia de sus trece archivos originales está en `referencias/escritorio_original/`.

### Registrar el ensayo H15

Seguir esta guía no cierra H15 por sí solo: hay que ejecutar la instalación en la computadora real de Fabrizio y registrar el resultado. Guarda lo siguiente:

- Versiones de las herramientas.
- Resultado de la instalación.
- Disponibilidad de los cinco accesos técnicos.
- Ingreso personal con cambio de clave.
- CRUD aislado, reportes y auditoría.
- Reinicio y restauración comparada.

Para la batería completa de pruebas, ejecuta `scripts/Validar-Proyecto.ps1 -Muestra ambos` (ver [INSTALACION_WINDOWS.md](INSTALACION_WINDOWS.md)). La fecha, el equipo y los fallos deben corresponder al ensayo que realmente se haga.
