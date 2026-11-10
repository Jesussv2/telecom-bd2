# Telecom: versión web y comparación con escritorio

Las referencias indicadas como «archivo local» son evidencias de ese equipo y no se distribuyen en GitHub.

Estado vigente al 9 de noviembre de 2026: 900 registros de negocio, identidad y sesiones persistentes, reconciliación, supervisión y rendimiento medido. La versión activa de escritorio utiliza bases independientes y comparte servicios corregidos. La entrega y las verificaciones vigentes están en `ENTREGA_ACADEMICA.md`; los resultados iniciales inferiores mantienen su alcance histórico.

La pasada de mejoras con Impeccable unifica contraste y tipografía, completa el menú móvil, incorpora fichas operativas en pantallas pequeñas y centraliza los tokens de diseño. Ver `MEJORAS_INTERFAZ.md` y `DESIGN.md` para el resultado, los componentes y los límites de la verificación.

Actualización del 4 de noviembre: la versión 2 incorpora cuentas individuales, administración de accesos, sesiones persistentes Oracle, revisión y reparación auditada de referencias y mediciones de rendimiento visibles en la web. La cuenta personal inicial es `jesus.cordova`; consultar `OPERACION_WEB.md` y `Ver-Accesos-Web.cmd` para el primer ingreso.

Los desplegables de formularios, filtros, reportes, auditoría, permisos y UBIGEO comparten estilo, foco visible y selección por teclado. Los catálogos de más de siete opciones incluyen búsqueda local sin distinguir tildes; las referencias comerciales conservan su búsqueda en el servidor. Los menús se muestran mediante portales para evitar recortes dentro de paneles o diálogos. `evidencias/selectores/resultado.json` contiene la verificación de siete escenarios Chrome, incluidos campos dependientes y móvil.

La segunda interfaz está implementada en React y TypeScript, con Vite, Tailwind CSS y componentes de shadcn/ui. FastAPI atiende las operaciones y reutiliza `app/service.py`, `app/metadata.py` y `app/presentation.py`. La versión original de escritorio está archivada y verificada; la versión activa incorpora las correcciones compartidas y usa un entorno independiente de comparación.

## Abrir y comparar

1. Ejecuta **Abrir-Web.cmd**. Inicia el servidor del proyecto y abre **http://127.0.0.1:8770** en el navegador.
2. Ejecuta **Ver-Accesos-Web.cmd** para consultar las contraseñas de `operador` y `consulta`. Son credenciales propias de esta interfaz; no son las contraseñas de Oracle o MongoDB.
3. Abre **Abrir-Aplicacion.cmd** para la versión de escritorio, o **Abrir-Consulta.cmd** para usarla con permisos de lectura.
4. En ambas interfaces compara el resumen, Clientes, solicitudes, reportes de incidencias y el expediente de una misma línea. En la web también encontrarás **Comparar versiones** en el menú lateral.

La web y el escritorio utilizan **destinos separados**. El escritorio parte de una copia certificada de la muestra y sus cambios permanecen allí; no se reflejan en la web. `Preparar-Comparacion.cmd` comprueba o prepara el perfil cifrado. Consulta `COMPARACION_ESCRITORIO.md` para renovar la copia sin sobrescribir el origen ni copias anteriores.

Las muestras están adaptadas al contexto peruano: DNI/RUC de demostración, celulares, distritos y ciudades de Perú, planes en soles e incidencias de esas zonas. Consulta `DATOS_PERU.md`. Actualiza la vista para consultar los datos nuevos; las credenciales se mantienen.

La web incorpora validación de documentos, celulares y correos, errores por campo, protección frente a duplicados de documento/línea y selectores con búsqueda. Consulta `FORMULARIOS_WEB.md` para conocer los formatos admitidos y las pruebas. La versión original se conserva en archivo y el escritorio sigue disponible para comparación.

También dispone de ubicaciones con departamento/provincia/distrito vinculados y del apartado **Reportes**, con filtros por mes y zona según el tipo de consulta y descargas CSV/PDF. Consulta `UBICACIONES_Y_REPORTES.md` para conocer los criterios de cada reporte.

La web añade **Historial de cambios**, con usuario, fecha y valores antes/después, y rechaza ediciones o eliminaciones basadas en una versión antigua. El historial se guarda en la misma transacción que el cambio. Consulta `AUDITORIA_Y_CONCURRENCIA.md` para el alcance, las pruebas y la configuración transaccional de MongoDB. Estas garantías corresponden a las escrituras web; el escritorio realiza sus operaciones en una copia independiente con cuentas propias.

Cerrar la pestaña no detiene el servidor local. **Detener-Web.cmd** cierra únicamente el servidor web iniciado por este proyecto; conserva las bases y la aplicación de escritorio. Al volver a ejecutar Abrir-Web.cmd se inicia otra vez.

## Funciones disponibles

- Inicio de sesión, cierre de sesión y roles de operador y consulta.
- Resumen con cifras reales y últimas solicitudes de atención.
- Consulta, búsqueda, filtros, ordenamiento, fichas y paginación en los **15 módulos**: nueve tablas de Oracle y seis colecciones de MongoDB.
- Creación, edición y eliminación con validación y protección de registros relacionados.
- Alta de contrato y línea en dos pasos, guardados en una sola transacción de Oracle.
- Expediente con datos comerciales, consumo, conexiones, solicitudes e informes técnicos.
- Formularios agrupados, selección de referencias, errores junto al campo y aviso al descartar cambios.
- Editor de intervenciones y evidencias para informes de incidencias. Las evidencias registran nombre, ruta relativa y tipo; no cargan archivos al servidor.
- Menú y formularios adaptados a pantallas pequeñas; las tablas anchas se desplazan dentro de su panel.
- Fechas de operación presentadas y editadas en hora de Lima. Los importes se muestran en soles.
- Historial persistente de altas, ediciones y bajas, con filtros y consulta desde cada ficha.
- Control de versión al editar o eliminar; conservación del borrador y comparación con los datos actuales ante un conflicto.

## Organización y ejecución técnica

`web/` contiene el código de la interfaz; `web_api/` contiene la API; `tests_web/` contiene las pruebas de integración y de navegador. El entorno Python de escritorio sigue en `C:\Users\Jesus\BD2-Tools\.venv`; la API utiliza un entorno independiente en `C:\Users\Jesus\BD2-Tools\web-venv`. Las dependencias web están fijadas en `web/package-lock.json` y `web_api/requirements.txt`.

La API se ejecuta en **127.0.0.1:8770** y sirve la compilación de `web/dist`. Oracle conserva el puerto 1521 y MongoDB del proyecto el 27018. La instancia ajena al proyecto en 27017 no se utiliza. La aplicación funciona localmente en este equipo; no fue publicada en Internet.

Para recompilar cambios de la interfaz desde la carpeta del proyecto:

```powershell
npm --prefix web run build
```

Para desarrollar con recarga automática, deja la API iniciada y ejecuta:

```powershell
npm --prefix web run dev
```

Vite muestra su URL local en el puerto 5173 y reenvía `/api` al servidor en 8770. Para reiniciar la API después de modificar Python, utiliza Detener-Web.cmd y Abrir-Web.cmd.

Las sesiones duran ocho horas y se conservan en el esquema Oracle de identidad. Un reinicio normal del servidor mantiene las sesiones no revocadas y no vencidas. Se utilizan cookies HttpOnly y SameSite, validación de origen y token CSRF para las escrituras. Las contraseñas locales se conservan cifradas mediante Windows DPAPI en el archivo de credenciales existente. Las conexiones del operador usan TELECOM_APP/telecom_app y las de consulta TELECOM_LECTOR/telecom_lector; el navegador no recibe credenciales de las bases.

El esquema OpenAPI se consulta en `/api/openapi` después de iniciar sesión. El acceso público `/api/health` indica vida del servidor; `/api/ready` comprueba identidad y las cuatro conexiones de negocio, mientras `/api/status` ofrece el diagnóstico seguro. El supervisor y los registros de operación se describen en `OPERACION_Y_MANTENIMIENTO.md`.

## Verificación inicial histórica

Se aprobaron **32 pruebas web** que incluyen CRUD de los 15 módulos, autenticación, CSRF, permisos, validaciones, geografía, reportes, auditoría atómica y control de ediciones simultáneas. También se aprobaron las **11 pruebas de escritorio y datos de Perú**.

La revisión en Chrome cubrió los 15 formularios, validación de campos obligatorios, paginación, creación/edición/eliminación de un cliente temporal, expediente, comparación, rol de consulta y presentación a 390 píxeles de ancho. Los registros temporales se eliminaron. Se conservan **270 filas de Oracle y 180 documentos de MongoDB: 450 registros de ejemplo**.

Para repetir las pruebas de integración y compilación:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File scripts/Probar-Web.ps1
```

Para repetir las pruebas originales:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File scripts/Probar-Aplicacion.ps1
```

Con la aplicación web abierta, puedes repetir la revisión en Chrome:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File scripts/Probar-Navegador-Web.ps1
```

Las huellas SHA256 anteriores a este trabajo están en `evidencias/desktop_antes_web.json`. La comprobación de los 13 archivos protegidos está en `evidencias/desktop_conservado.json` y puede repetirse con `scripts/Verificar-Escritorio-Conservado.ps1`.

Las capturas y el resultado del navegador están en `evidencias/web/`. La prueba `tests_web/browser.cjs` usa Playwright del runtime local de Codex y Chrome instalado; no añade dependencias al entorno de escritorio. Puede indicarse otra instalación de Playwright mediante `BD2_PLAYWRIGHT`.

Resumen de operaciones web (archivo local: `evidencias/web/02-resumen.png`)
