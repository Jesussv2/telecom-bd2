# Telecom

Plataforma de operaciones de una empresa de telecomunicaciones, hecha para el proyecto de laboratorio de **Base de Datos II (2026-2)** de la Universidad Ricardo Palma (tema *e*).

Combina dos bases de datos y una aplicación web para administrarlas:

| Parte | Qué guarda o hace | Por qué ahí |
|---|---|---|
| **Oracle** | Clientes, planes, contratos, líneas, pagos, solicitudes de atención, estaciones base, antenas y equipos (9 tablas) | Son datos de negocio relacionados entre sí, que necesitan llaves, restricciones y transacciones |
| **MongoDB** | Consumos, mediciones de señal, conexiones, eventos de red, logs técnicos y reportes de incidencias (6 colecciones) | Son registros técnicos numerosos y de forma variable, que encajan mejor como documentos |
| **Aplicación web** | Consultar, crear, editar y eliminar en las 15 entidades, con usuarios, permisos, reportes e historial de cambios | Es la interfaz que pide el punto 6 del enunciado |

Los datos de demostración son ficticios y están ambientados en Perú.

## Instalar

Sigue la **[guía de instalación](docs/INSTALAR_DESDE_GITHUB.md)**. En resumen:

1. Descarga el proyecto con `git clone https://github.com/Jesussv2/telecom-bd2.git` en una carpeta fuera de OneDrive.
2. Ejecuta **`Instalar-Facil.cmd`**. Instala lo que falte, crea las bases y carga los datos.
3. Abre **`Ver-Accesos-Web.cmd`** para ver tu clave inicial y entra a **http://127.0.0.1:8770**.

Necesitas Windows de 64 bits, 8 GB de RAM, 20 GB libres y el respaldo `Entrega_BD2_Telecom_20261123.zip`, que se comparte aparte (no está en GitHub). Si prefieres un despliegue portátil en contenedores, consulta [Despliegue portátil con Docker Compose](docs/DOCKER.md).

## Usar

Todos los accesos están en la carpeta principal del proyecto:

| Para… | Abre |
|---|---|
| Encender las bases y abrir Telecom | `Abrir-Web.cmd` |
| Saber si Telecom está funcionando | `Estado-Web.cmd` |
| Apagar Telecom | `Detener-Web.cmd` |
| Apagar las bases | `Detener-Entorno.cmd` |
| Ver las claves iniciales de la web | `Ver-Accesos-Web.cmd` |
| Ver las claves de Oracle y MongoDB | `Ver-Accesos.cmd` |
| Abrir una consola con SQL*Plus y mongosh | `Terminal-Proyecto.cmd` |
| Hacer un respaldo y comprobar que se restaura | `Respaldar-Y-Probar.cmd` |

Para conectarte a las bases con SQL Developer o MongoDB Compass, sigue [Conectarse a Oracle y MongoDB](docs/CONEXION_BASES.md).

## Dónde está cada entregable

| Entregable del enunciado | Dónde |
|---|---|
| Diagrama entidad-relación y modelo de documentos | `diagramas/*.mmd` (7 diagramas en Mermaid renderizados con `scripts/entrega/renderizar_mermaid.cjs`) y `mongodb/modelo.json` |
| Scripts de creación, seguridad, datos y CRUD de Oracle | `oracle/` (en orden: `01_esquema.sql`, `02_seguridad.sql`, `03_datos.sql`…) |
| Scripts de colecciones, índices, datos y CRUD de MongoDB | `mongodb/` (en orden: `01_colecciones.js`, `02_indices.js`, `04_datos.js`…) |
| Exportación de las bases | Dentro del ZIP de entrega, que se comparte aparte |
| Aplicación de interfaz | `web/` (pantallas) y `web_api/` (servidor que se conecta a las bases) |
| Informe y presentación | Reproducibles con `scripts/entrega/construir_informe.py` (`python-docx` + Mermaid HD), `Exportar-Word-Pdf.ps1` (LibreOffice/Word) y `scripts/entrega/construir_presentacion.py` (`python-pptx`) |

## Documentación

- [Guía de instalación](docs/INSTALAR_DESDE_GITHUB.md) e [instalación manual](docs/INSTALACION_MANUAL_POWERSHELL.md)
- [Conectarse a Oracle y MongoDB](docs/CONEXION_BASES.md)
- [Usar la aplicación web](docs/VERSION_WEB.md)
- [Cuentas y seguridad](docs/SEGURIDAD_DE_ACCESO.md)
- [Respaldos y restauración](docs/RESPALDOS_Y_RESTAURACION.md)
- [Contenido de la entrega](docs/ENTREGA_ACADEMICA.md) y [guion de sustentación](docs/GUION_SUSTENTACION.md)
- [Despliegue portátil con Docker Compose](docs/DOCKER.md)
- [Índice completo](docs/README.md)

## Organización del código

| Carpeta | Contenido |
|---|---|
| `oracle/`, `mongodb/` | Scripts de las bases de datos |
| `web/` | Interfaz web (React y TypeScript) |
| `web_api/` | API (Python, FastAPI) que conecta la web con las bases |
| `app/` | Reglas de negocio que usa la API |
| `scripts/` | Instalación, operación, respaldos y generación de la entrega |
| `tests/`, `tests_web/`, `tests_support/` | Pruebas automáticas |
| `docs/`, `diagramas/`, `evidencias/` | Guías, diagramas y resultados de pruebas |

No se suben al repositorio claves, respaldos ni datos de las bases. Cada instalación crea sus propias claves.

## Para desarrollar

Antes de proponer un cambio, lee [CONTRIBUTING.md](CONTRIBUTING.md). Estas comprobaciones no necesitan las bases y son las mismas que corre GitHub Actions:

```powershell
python -m pip install -r requirements-dev.txt
python -m ruff check
python -m ruff format --check
python -m ruff check --isolated --select F --extend-exclude web,output .
python -m unittest tests.test_datos_peru tests.test_numbers tests.test_isolation tests_web.test_access_security tests_web.test_validation tests_web.test_backups tests_web.test_private_backup tests_web.test_load_protocol tests_web.test_operations tests_web.test_identity tests_web.test_delivery_bundle tests_web.test_repository_readiness tests_web.test_recovery_protocol tests_web.test_install_backup
npm.cmd --prefix web ci --ignore-scripts
npm.cmd --prefix web run lint
npm.cmd --prefix web test
npm.cmd --prefix web run build
```

La prueba completa, con Oracle y MongoDB, se corre con `scripts/Validar-Proyecto.ps1`. Usa copias temporales y no toca los datos de demostración. Ver [Pruebas aisladas](docs/PRUEBAS_AISLADAS.md).

## Equipo

- Jesús Cordova Cornejo — 202212095
- Fabrizio Castillo Jorge — 202311375

Proyecto académico. Docente: Eduardo Yauri Lozano. Repositorio privado y sin licencia de redistribución.
