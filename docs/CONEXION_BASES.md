# Conectarse a Oracle y MongoDB

Esta guía sirve para abrir las bases del proyecto con una consola o un programa externo (SQL Developer, SQL*Plus, MongoDB Compass o mongosh), por ejemplo para mostrar el CRUD y la seguridad en la sustentación. La aplicación web no necesita estos pasos.

## Antes de conectarte

1. Abre **`Iniciar-Entorno.cmd`** y espera a que confirme las dos bases.
2. Abre **`Ver-Accesos.cmd`** para ver las claves de las bases en una ventana local. No la incluyas en capturas, informes ni repositorios.

Las claves se generan en cada instalación y se guardan cifradas para tu usuario de Windows en `%USERPROFILE%\BD2-Tools\config\credentials.xml`. No sirven en otro equipo. Las cuentas de la web (`Ver-Accesos-Web.cmd`) son distintas de estas.

## Oracle

| Dato | Valor |
|---|---|
| Host | `127.0.0.1` |
| Puerto | `1521` |
| Servicio (PDB) | `FREEPDB1` |
| Cadena para Python | `127.0.0.1:1521/FREEPDB1` |
| Contenedor Docker | `bd2-oracle` (volumen `bd2-oracle-data`) |

| Cuenta | Uso |
|---|---|
| `TELECOM_OWNER` | Dueña del esquema. Crea y modifica tablas. Úsala solo para diseño y administración. |
| `TELECOM_APP` | Operador: `SELECT`, `INSERT`, `UPDATE` y `DELETE` sobre las tablas de negocio. Es la que usa la web. |
| `TELECOM_LECTOR` | Solo lectura. Las escrituras se rechazan. |
| `SYSTEM` | Administrador del motor. No se usa para trabajar con datos. |

**SQL Developer:** crea una conexión con tipo *Básico*, host `127.0.0.1`, puerto `1521` y *Nombre del servicio* `FREEPDB1`, con el usuario y la clave de `Ver-Accesos.cmd`.

**SQL*Plus:** abre **`Terminal-Proyecto.cmd`** y ejecuta `oracle-sql`. Pide la clave de `TELECOM_OWNER`.

## MongoDB

| Dato | Valor |
|---|---|
| Host | `127.0.0.1` |
| Puerto | `27018` (el `27017`, si existe, es otra instancia y no se usa) |
| Base de negocio | `telecom_operaciones` |
| Réplica | `bd2rs` |

| Cuenta | Base de autenticación | Uso |
|---|---|---|
| `telecom_app` | `telecom_operaciones` | Operador: lee y escribe documentos. Es la que usa la web. |
| `telecom_lector` | `telecom_operaciones` | Solo lectura. |
| `bd2_admin` | `admin` | Administrador de la instancia. |

**Compass:** nueva conexión con `mongodb://127.0.0.1:27018/?directConnection=true` y, en *Authentication*, usuario, clave y *Authentication Database* según la tabla.

**mongosh:** abre **`Terminal-Proyecto.cmd`** y ejecuta `mongo-shell`. Entra como `telecom_app`.

## Scripts de creación y CRUD

- Oracle: `oracle/01_esquema.sql` (tablas), `02_seguridad.sql` (cuentas y permisos), `03_datos.sql` (muestra) y `06_consultas.sql` (consultas).
- MongoDB: `mongodb/01_colecciones.js` (colecciones y validadores), `02_indices.js`, `04_datos.js` y `06_consultas.js`.
- Demostración de CRUD: `oracle/09_demo_crud.sql` y `mongodb/09_demo_crud.js`. Solo se ejecutan sobre una copia restaurada (`BD2_R_…` en Oracle, `telecom_restore_…` en MongoDB) y revierten sus cambios, para no tocar los datos de la demostración. Las copias se crean con `Respaldar-Y-Probar.cmd`; ver [RESPALDOS_Y_RESTAURACION.md](RESPALDOS_Y_RESTAURACION.md).

## Si algo no responde

- Comprueba las dos conexiones con **`Verificar-Entorno.cmd`**. No muestra claves.
- Oracle: `docker ps --filter name=bd2-oracle` para ver el estado y `docker logs --tail 60 bd2-oracle` para los registros.
- MongoDB: configuración en `%USERPROFILE%\BD2-Tools\config\mongod.cfg` y registros en `%USERPROFILE%\BD2-Tools\mongodb\log\mongod.log`.
- Para apagar las bases conservando los datos, usa **`Detener-Entorno.cmd`**.
