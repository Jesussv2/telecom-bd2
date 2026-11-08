# Entorno de desarrollo del proyecto

Para la instalación repetible y la operación actual, consultar [INSTALACION_WINDOWS.md](INSTALACION_WINDOWS.md) y [OPERACION_Y_MANTENIMIENTO.md](OPERACION_Y_MANTENIMIENTO.md). El detalle siguiente registra la preparación inicial del equipo; no acredita una instalación completa en un segundo equipo.

Preparado el 3 de noviembre de 2026 para la plataforma de operaciones de telecomunicaciones.

Verificación completada: CRUD Oracle y MongoDB; exportación Oracle con expdp y restauración con impdp; exportación MongoDB con mongodump y restauración con mongorestore; lectura permitida y escritura rechazada para el lector MongoDB; rechazo de escrituras sin autenticar. Las nueve comprobaciones pasaron. Resultados en `evidencias/verificacion_instalacion.json`.

## Uso diario

1. Abrir **Iniciar-Entorno.cmd** y esperar la verificación de ambas bases.
2. Abrir **Terminal-Proyecto.cmd** para trabajar con Python y las consolas.
3. Abrir **Verificar-Entorno.cmd** para comprobar las conexiones en cualquier momento.
4. Abrir **Detener-Entorno.cmd** cuando se termine de trabajar. Conserva los datos.

Los lanzadores están en esta misma carpeta. Configuran las herramientas para esa terminal; no dependen de modificar el PATH global del equipo.

## Herramientas preparadas

- Python 3.13.3 y Tkinter 8.6, disponibles previamente en el equipo.
- Entorno virtual propio en `C:\Users\Jesus\BD2-Tools\.venv`.
- python-oracledb 26.1.0, PyMongo 4.19.0 y python-dotenv 1.2.4; versiones fijadas en `requirements.txt`.
- Oracle AI Database Free 26ai, versión de servidor 23.26.3.0.0, imagen comunitaria `gvenzl/oracle-free:23.26.3-slim` en Docker, fijada por digest SHA256.
- Oracle Instant Client Basic Light, SQL*Plus y Data Pump 23.26.4.0.0, portables para Windows. Descargas verificadas contra los SHA256 publicados por Oracle.
- MongoDB Server 8.3.4, reutilizando el ejecutable ya instalado para una instancia independiente del proyecto.
- MongoDB Shell 2.14.1 y MongoDB Database Tools 100.20.1, descargados de los servidores oficiales.
- Docker Desktop 4.96.0, Git, Visual Studio Code y MongoDB Compass estaban instalados y se reutilizan.

Windows Home no está entre las ediciones admitidas por el instalador nativo de Oracle Free. Por ello se utiliza un contenedor Linux sobre Docker Desktop/WSL2. Se eligió la imagen de desarrollo mantenida en `gvenzl/oci-oracle-free`; su variante Slim conserva las funciones relacionales del proyecto. Referencias: [requisitos de Oracle para Windows](https://docs.oracle.com/en/database/oracle/oracle-database/26/xeinw/requirements.html) y [documentación del mantenedor de la imagen](https://github.com/gvenzl/oci-oracle-free).

Durante la verificación, la imagen oficial `23.26.3.0-lite` permitió exportar, pero falló al restaurar por una referencia de catálogo ausente (`SYS.ALL_XML_TABLES`, ORA-65047). Se reemplazó la instalación inicial vacía antes de crear datos del proyecto. La imagen utilizada queda fijada como `gvenzl/oracle-free@sha256:366fe85702d764d81a0272b72e94e629290c27aa72a47825fcc45701a0633dac`.

## Conexión Oracle

- Host: `127.0.0.1`.
- Puerto: `1521`.
- Servicio/PDB: `FREEPDB1`.
- Cadena para Python: `127.0.0.1:1521/FREEPDB1`.
- Usuario de diseño: `TELECOM_OWNER`.
- Tablespace propio: `TELECOM_DATA`, inicialmente 32 MB, con crecimiento hasta 256 MB; cuota del esquema de 128 MB.
- Contenedor: `bd2-oracle`.
- Volumen persistente: `bd2-oracle-data`.
- Límite del contenedor: 2 CPU y 3 GB de memoria.

El esquema está preparado para crear las tablas del proyecto. La cuenta tiene permisos de diseño dentro de su esquema; los permisos del futuro usuario de la aplicación se definirán junto con las tablas.

En **Terminal-Proyecto.cmd**, ejecutar `oracle-sql` para abrir SQL*Plus. Introducir la contraseña cuando se solicite. También se puede configurar esta conexión en un cliente Oracle compatible.

## Conexión MongoDB

- Host: `127.0.0.1`.
- Puerto exclusivo del proyecto: `27018`.
- Base: `telecom_operaciones`.
- Operador: `telecom_app`; base de autenticación: `telecom_operaciones`.
- Lector: `telecom_lector`; base de autenticación: `telecom_operaciones`.
- Administrador de esta instancia: `bd2_admin`; base de autenticación: `admin`.
- Autorización habilitada desde el inicio.

En **Terminal-Proyecto.cmd**, ejecutar `mongo-shell` e introducir la contraseña del operador. En Compass, crear una conexión con host/puerto anteriores y completar Authentication con usuario, contraseña y Authentication Database.

Los usuarios/roles están preparados. Las seis colecciones de negocio se crearán en la etapa de implementación; que aún no aparezcan colecciones no significa que la instalación haya fallado.

La instancia existente en `27017` conserva su configuración. La del proyecto utiliza datos propios en `C:\Users\Jesus\BD2-Tools\mongodb\data` y un límite de caché WiredTiger de 256 MB. Se inicia con el lanzador y no instala un servicio adicional de Windows.

## Contraseñas y configuración

Abrir **Ver-Accesos.cmd** para consultar las claves en una ventana local. No incluir esa ventana en las capturas del informe.

Las claves se generaron aleatoriamente y están cifradas para el usuario actual de Windows mediante DPAPI en `C:\Users\Jesus\BD2-Tools\config\credentials.xml`. La carpeta del proyecto contiene solamente `.env.example`, sin contraseñas. Los lanzadores cargan las variables de conexión únicamente para su proceso.

Las credenciales cifradas no son portables a otro usuario/equipo. Para el compañero, crear claves propias durante la preparación de su entorno. Docker también conserva la contraseña inicial de Oracle en los metadatos locales de su contenedor; el acceso a Docker debe reservarse al usuario del equipo.

## Exportaciones

En la terminal del proyecto están disponibles `expdp`, `impdp`, `mongodump` y `mongorestore`.

El objeto Oracle `BD2_EXPORT_DIR` apunta a `/opt/oracle/oradata/exports` dentro del volumen persistente del contenedor. El procedimiento actual utiliza Data Pump mediante su API y transfiere los archivos por la conexión Oracle, sin depender de `docker cp`.

Ejecutar **Respaldar-Y-Probar.cmd** para capturar los datos con escrituras pausadas, generar ambos dumps, restaurarlos en destinos nuevos y crear el ZIP con SHA256. MongoDB se exporta con una cuenta administrativa para conservar metadatos; no se incluyen usuarios con sus claves ni la base `admin`.

La restauración de los datos de negocio, ubicaciones y auditoría ya está comprobada. El procedimiento, alcance, permisos sin claves y evidencias están en `RESPALDOS_Y_RESTAURACION.md` y `evidencias/respaldos/ultima_restauracion.json`.

## Verificación y diagnóstico

`scripts/verificar_entorno.py` comprueba las conexiones autenticadas de Python y no imprime contraseñas.

`scripts/probar_instalacion.py` utiliza tablas y colecciones temporales propias para probar CRUD, exportación/restauración y permisos MongoDB. Elimina esos objetos al terminar y guarda el resultado en `evidencias/verificacion_instalacion.json`. Esta prueba de instalación no sustituye los casos de negocio del plan académico.

Para repetir la prueba desde la terminal del proyecto:

```powershell
. .\scripts\Entorno.ps1 -Admin
python .\scripts\probar_instalacion.py
```

- Estado de Oracle: `docker ps --filter name=bd2-oracle`.
- Registros de Oracle: `docker logs --tail 60 bd2-oracle`.
- Configuración MongoDB: `C:\Users\Jesus\BD2-Tools\config\mongod.cfg`.
- Registros MongoDB: `C:\Users\Jesus\BD2-Tools\mongodb\log\mongod.log`.

Los archivos de bases de datos y herramientas se guardan fuera de OneDrive. Tras la instalación y limpieza de sus archivos temporales quedaron aproximadamente 9,8 GB libres en C:. Para detener las bases conservando los datos, utilizar el lanzador de detención.

## Fuentes de instalación

- [Oracle Database Free: inicio y plataformas](https://www.oracle.com/database/free/get-started/).
- [Oracle Instant Client para Windows: paquetes y SHA256](https://www.oracle.com/database/technologies/instant-client/winx64-64-downloads.html).
- [MongoDB Shell y Database Tools](https://www.mongodb.com/try/download/shell).
- [Instalación de python-oracledb](https://python-oracledb.readthedocs.io/en/stable/user_guide/installation.html).
