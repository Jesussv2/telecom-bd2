# Instalación de Telecom en Windows

Para obtener el código y preparar otra computadora, seguir [Instalar desde GitHub](docs/INSTALAR_DESDE_GITHUB.md). La publicación se describe en [Publicar en GitHub](docs/PUBLICAR_EN_GITHUB.md).

Esta guía distingue la instalación de demostración existente de una instalación nueva. El instalador no sobrescribe perfiles, contenedores, volúmenes ni puertos ocupados. La preparación se comprobó con dos perfiles efímeros; la inicialización completa todavía requiere ensayo en otro equipo. H15 continúa abierto hasta ese ensayo.

## Herramientas y ubicación

Entorno comprobado: Windows, Python 3.13 con Tkinter, Node.js 22.14, npm, Docker Desktop con motor Linux/WSL2 y MongoDB Server 8.3.4. Python, Node, Docker y el servidor MongoDB deben estar instalados previamente. Se necesita Internet para descargar dependencias, la imagen de Oracle y Chromium de pruebas. El contenedor usa 2 CPU y 3 GB; reserva memoria adicional para Windows y MongoDB.

`scripts/Rutas.ps1` busca ejecutables en PATH y ubicaciones de instalación habituales. Los datos se guardan en `%USERPROFILE%\BD2-Tools` por defecto. `TELECOM_RUNTIME_ROOT` permite seleccionar otra carpeta. Se recomienda un disco local fuera de carpetas sincronizadas. El repositorio puede tener espacios en su ruta.

Las configuraciones no secretas están en `config/runtime.json`: rutas Docker/MongoDB, puerto web, contenedor, directorio de fuentes y navegador de pruebas. Las claves se generan para cada perfil y se guardan en `config/credentials.xml`, protegidas con DPAPI del usuario de Windows. No copiar ese archivo a otro equipo como mecanismo de recuperación.

## Comprobar la instalación actual

Abrir `Instalar-Telecom.cmd`. Por defecto ejecuta únicamente la comprobación de herramientas y rutas. No instala ni cambia claves. Para usar los lanzadores existentes se conserva el perfil actual; no se debe ejecutar una instalación nueva encima de él.

## Preparar una instalación nueva

Si se desea empezar directamente con el corte aprobado de **900 registros**, usar `Instalar-Con-Respaldo.cmd` y seguir [la instalación con respaldo](docs/INSTALAR_DESDE_GITHUB.md). Requiere MongoDB Database Tools y recibir el ZIP académico aparte. No ejecutar primero la carga de 450 registros: se importa sobre destinos vacíos creados por el instalador.

Desde PowerShell, en la carpeta del proyecto, utilizar una carpeta vacía y una cuenta personal real:

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File scripts/Instalar-Telecom.ps1 -Modo Preparar -Directorio C:\TelecomRuntime -UsuarioInicial nombre.apellido -NombreInicial 'Nombre Apellido'
```

Si la detección falla, añadir `-PythonBase 'ruta\python.exe'` o `-MongoServidor 'ruta\mongod.exe'`. `Preparar` crea claves nuevas, permisos de carpeta privados, configuración MongoDB con autenticación y réplica `bd2rs`, y una marca de instalación. No inicia motores. Repetir la preparación sobre un perfil existente se rechaza.

## Inicializar los motores y la aplicación

Esta etapa está implementada, pero pendiente de validación completa fuera del equipo actual. Deben estar libres los puertos 1521, 27018 y 8770; tampoco deben existir `bd2-oracle` ni `bd2-oracle-data` en Docker. Iniciar Docker Desktop antes de continuar.

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File scripts/Instalar-Telecom.ps1 -Modo Instalar -Directorio C:\TelecomRuntime -UsuarioInicial nombre.apellido -NombreInicial 'Nombre Apellido'
```

El proceso crea ambos entornos Python, instala las versiones fijadas, ejecuta `npm ci`, descarga Chromium y compila React. Crea Oracle con la imagen comunitaria fijada por digest y almacenamiento persistente, inicia MongoDB local autenticado, prepara los esquemas, permisos, ubicación, auditoría e identidades, e inicia la web con supervisor. La imagen es `gvenzl/oracle-free@sha256:366fe85702d764d81a0272b72e94e629290c27aa72a47825fcc45701a0633dac`; su configuración procede del [mantenedor de la imagen](https://github.com/gvenzl/oci-oracle-free/blob/main/README.md). La réplica autenticada sigue el mecanismo de [MongoDB con keyfile](https://www.mongodb.com/docs/manual/tutorial/deploy-replica-set-with-keyfile-access-control/).

La instalación nueva contiene **30 registros por entidad**, datos de demostración. No recupera los 60 registros por entidad de la instalación actual. Las cuentas nuevas deben elegir contraseña al entrar; la cuenta personal inicial es administradora. `Ver-Accesos-Web.cmd` muestra las claves iniciales únicamente en la consola local. No publica la contraseña elegida después.

Si una etapa falla después de crear motores, la marca queda en `INICIALIZANDO`. No se reinicializa automáticamente: conservar el perfil y los registros para determinar qué etapa falta. No borrar volúmenes para reintentar.

Para usar después una carpeta alternativa, establecer `TELECOM_RUNTIME_ROOT` antes de abrir los lanzadores. El perfil de escritorio se prepara por separado como copia independiente, siguiendo `COMPARACION_ESCRITORIO.md`.

## Comprobación y límites

Ejecutar `scripts/Validar-Proyecto.ps1 -Muestra ambos` después de instalar. Requiere motores disponibles y crea destinos de prueba propios. Incluye formato, tipos, pruebas de formularios, Python, navegador y recuperación aislada; conserva la demostración y limpia sus propios destinos.

Para los respaldos nativos todavía se necesitan Oracle Instant Client/Data Pump y MongoDB Database Tools. Este instalador no descarga esas herramientas ni restaura el respaldo operativo final: su preparación, portabilidad de claves y ensayo coordinado corresponden a la fase 7. Instalar desde cero y restaurar un proyecto existente son entregas distintas.

El generador PDF web utiliza las fuentes del sistema y, si faltan Arial, las fuentes Vera incluidas en ReportLab. Los scripts académicos históricos aún se revisarán al sincronizar la entrega final.
