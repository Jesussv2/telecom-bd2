# Dashboard web: atención e infraestructura

El usuario eligió una visión mixta y un rediseño completo con accesos filtrados y mejores estados. Se mantiene la identidad existente de Telecom.

## Comportamiento

- Atención e inventario comparten la primera fila en escritorio. En móvil se apilan antes de las solicitudes recientes.
- Ver pendientes abre solicitudes ABIERTA o EN_PROCESO. El selector muestra Pendientes (abiertas o en proceso); el filtro se conserva al recargar.
- Ver histórico abre eventos con severidad CRITICA. El título aclara que son registros históricos, sin afirmar incidentes activos o salud de red en vivo.
- Estaciones, antenas y equipos enlazan a su inventario. Cifras desde 10000 usan notación compacta; el valor completo permanece en el nombre accesible y al pasar el puntero.
- Solicitudes recientes conserva orden por apertura e incluye cerradas. Muestra fecha, número de línea, prioridad y estado. Ver ficha abre el registro exacto mediante el acceso de detalle existente. En móvil son fichas sin desplazamiento horizontal.
- Actualizar anuncia el proceso y deshabilita el reenvío. La última consulta correcta se muestra en hora de Lima. Si la recarga falla, se conserva el contenido previo y se ofrece Reintentar; el error inicial conserva el encabezado. El vacío tiene explicación y acceso a solicitudes.

## Organización

`web/src/Dashboard.tsx` y `dashboard.css` concentran el resumen. App.tsx integra la navegación, restaura búsqueda/estado desde los parámetros del listado y abre una ficha identificada por `view`. La ruta de pendientes usa `status=PENDIENTE`, la de críticos `status=CRITICA` y la ficha usa `view=<id>` junto a su búsqueda por código.

El alias PENDIENTE existe solo en WebService y SOLICITUD_ATENCION. Se traduce a una condición con parámetros para ABIERTA y EN_PROCESO; los filtros desconocidos siguen siendo rechazados. El servicio web también resuelve el número de línea de las solicitudes recientes. No se modifican Service ni la interfaz de escritorio. Los permisos de lectura y escritura se conservan.

## Verificación

- Compilación de producción aprobada.
- 13 comprobaciones de navegador aprobadas en `tests_web/browser_dashboard.cjs`, sin errores JavaScript. Ocho anchos de 360 a 1920 px; navegación real, filtros al recargar/cambiar, tres inventarios, ficha exacta, expediente, controles móviles de 44 px, recuperación, vacío y contenido extremo simulado.
- Tres pruebas nuevas de integración en `tests_web/test_dashboard.py`: filas/conteos/búsqueda/paginación y rechazo de filtros inválidos; coherencia del dashboard con destinos y números de línea; accesos del lector.
- Regresión de paginación, filtros y expediente de los15 módulos aprobada con `test_every_module_paging_filters_and_dossier`.
- 68 muestras representativas de texto en el dashboard con contraste mínimo 5,04:1 y tamaño mínimo 12 px. No sustituye una auditoría completa de accesibilidad ni pruebas en un teléfono físico.
- Detector de diseño ejecutado una vez, sin hallazgos. La revisión visual independiente pidió evitar cantidades partidas entre dígitos; se corrigió mediante notación compacta y se aprobaron las recapturas de esa corrección (`disposition: ship`, alcance limitado al hallazgo puntuado).
- Se mantienen900 registros de negocio en15 entidades. Los13 archivos protegidos del escritorio conservan sus hashes. Las nuevas pruebas no escriben datos de negocio; las cuentas y sesiones temporales se limpian al terminar.

Evidencia en `evidencias/dashboard_redesign/`. La revisión previa en `.impeccable/critique/2026-11-07T02-56-08Z__web-src-app-tsx.md` documenta el estado anterior, no los defectos vigentes después de estas correcciones. La fecha de revisión local fue el 6 de noviembre de 2026.
