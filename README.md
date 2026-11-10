# Telecom

Plataforma académica de operaciones de telecomunicaciones para Base de Datos II. Integra clientes, contratos, pagos, atención e infraestructura en Oracle con consumo, señal, conexiones, eventos y reportes técnicos en MongoDB. Los datos de demostración son sintéticos y están adaptados al contexto peruano.

La interfaz principal usa React y TypeScript, con una API FastAPI. La versión de escritorio con Python, Tkinter y ttk se conserva para comparación sobre bases independientes.

## Empezar en otra computadora

Sigue la [guía de instalación desde PowerShell](docs/INSTALAR_DESDE_GITHUB.md): incluye instalación de programas con WinGet, clonación, comprobación del respaldo y arranque. También puedes usar los accesos de Windows. En resumen:

1. Instalar Git, Python **3.13**, Node.js **22.14 o posterior**, Docker Desktop y MongoDB Server. Para los 900 registros, también MongoDB Database Tools.
2. Clonar este repositorio en una carpeta local, por ejemplo `C:\Proyectos\telecom-bd2`, fuera de OneDrive.
3. Abrir `Instalar-Telecom.cmd` para comprobar las herramientas. No modifica nada.
4. Abrir `Instalar-Con-Respaldo.cmd` y seleccionar el ZIP académico recibido aparte.
5. Ver la clave inicial con `Ver-Accesos-Web.cmd` y entrar en http://127.0.0.1:8770/.

El proceso crea claves propias del equipo; no copiar credenciales de otra persona.
La instalación nueva crea **30 registros por cada una de 15 entidades de negocio**. La demostración del equipo original tiene **60 por entidad, 900 en total**; recuperar esa muestra requiere sus exportaciones nativas, entregadas aparte. Descargar el código no copia bases ni cuentas.

Para instalar directamente los **900 registros del corte aprobado**, usar `Instalar-Con-Respaldo.cmd` desde este código actualizado y seleccionar el ZIP académico recibido aparte. Se requieren también MongoDB Database Tools (`mongorestore` en PATH). El instalador comprueba el respaldo antes de preparar el perfil, rechaza instalaciones existentes y crea claves y cuenta personal nuevas. El detalle está en [la guía de instalación desde GitHub](docs/INSTALAR_DESDE_GITHUB.md).

La instalación completa y recuperación en una segunda computadora siguen pendientes de ensayo **H15**. Una comprobación del código o de GitHub Actions no acredita ese resultado.

## Funciones principales

- CRUD, búsqueda y filtros sobre Oracle y MongoDB.
- Expediente que relaciona datos comerciales e historial técnico.
- Reportes con exportación CSV/PDF.
- Usuarios individuales, permisos, sesiones persistentes y auditoría.
- Control de ediciones concurrentes y comprobación de referencias entre motores.
- Supervisión, disponibilidad, mediciones y respaldo/restauración documentados.

## Documentación

- [Índice de todas las guías](docs/README.md)
- [Instalación en Windows](docs/INSTALACION_WINDOWS.md)
- [Guía de instalación paso a paso (desde GitHub)](docs/INSTALAR_DESDE_GITHUB.md)
- [Cómo publicar este proyecto en GitHub](docs/PUBLICAR_EN_GITHUB.md)
- [Seguridad de acceso y cuentas](docs/SEGURIDAD_DE_ACCESO.md)
- [Comparación con el escritorio](docs/COMPARACION_ESCRITORIO.md)
- [Respaldos académicos](docs/RESPALDOS_Y_RESTAURACION.md) y [recuperación operativa privada](docs/RECUPERACION_OPERATIVA.md)
- [Estado de correcciones](docs/PLAN_CORRECCIONES.md) y [entrega académica](docs/ENTREGA_ACADEMICA.md)
- [Cómo colaborar](CONTRIBUTING.md)
- [Resultado de la comprobación desde un clon limpio](docs/VALIDACION_GITHUB.md)

## Qué se comparte

Se versionan fuentes, dependencias fijadas, scripts de creación y datos sintéticos, modelos, documentación y evidencias públicas seleccionadas. Las dependencias instaladas, compilaciones y documentos finales se regeneran o distribuyen aparte.

No se suben `.env`, perfiles `credentials.xml`, claves DPAPI/AES, keyfiles, respaldos privados ni datos de los motores. `.gitignore` protege los archivos nuevos; no elimina información que ya hubiese entrado al historial. La revisión previa a publicar está descrita en [la guía de publicación](docs/PUBLICAR_EN_GITHUB.md).

## Organización del repositorio

- `web/` y `web_api/`: interfaz web y API; `app/`: escritorio activo.
- `oracle/`, `mongodb/` y `config/`: scripts de bases y configuración pública.
- `scripts/`: instalación, operación, validaciones y generación de entregables.
- `tests/`, `tests_web/` y `tests_support/`: pruebas y herramientas de apoyo.
- `docs/`, `diagramas/` y `evidencias/`: guías, modelos y evidencias académicas públicas seleccionadas.
- `referencias/escritorio_original/`: copia verificable del escritorio original.
- `.github/`: validación automática del repositorio.

Los accesos `.cmd` permanecen en la raíz para instalar, iniciar y administrar el proyecto. Las carpetas locales `output/`, `exportaciones/`, `tmp/`, `configuracion_privada/`, las dependencias y las cachés están excluidas de Git; pueden existir en este equipo sin formar parte del repositorio publicado. Compartir el código mediante Git, sin arrastrar toda la carpeta a la web de GitHub.

## Comprobaciones

Las comprobaciones básicas de código no necesitan bases de datos:

```powershell
python -m pip install -r requirements-dev.txt
python -m ruff check
python -m ruff format --check
python -m unittest tests_web.test_identity tests_web.test_delivery_bundle tests_web.test_repository_readiness tests_web.test_recovery_protocol tests_web.test_install_backup
npm.cmd --prefix web ci --ignore-scripts
npm.cmd --prefix web test
npm.cmd --prefix web run build
```

GitHub Actions ejecuta estas comprobaciones y verifica la referencia original del escritorio. La batería integral con Oracle/MongoDB se ejecuta localmente con `scripts/Validar-Proyecto.ps1`, después de preparar las herramientas y credenciales propias; utiliza destinos aislados.

## Equipo

- Jesús Cordova Cornejo — 202212095.
- Fabrizio Castillo Jorge — 202311375.

Proyecto académico. Docente y sección pendientes de confirmar. No se han establecido permisos de redistribución mediante una licencia de software; mantener el repositorio privado mientras el equipo decide su publicación.
