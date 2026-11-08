# Dashboard de Telecom: visión mixta

Solicitud inicial: revisar dashboard y sugerir rediseño con Impeccable. Decisiones posteriores del usuario: «Visión mixta de atención e infraestructura» y «Rediseño completo con accesos filtrados y mejores estados». Se ejecuta sobre la superficie existente; no se reemplaza la identidad visual ni se cambia el escritorio. No hay nueva identidad, comp de imagen o ronda de seed.

## OWN-WORLD

Modo Operate. Operador o lector consulta atención e inventario de telecomunicaciones en Perú. Se heredan Segoe UI, superficies blancas y fondo claro, texto `--ui-text`, secundario `--ui-muted`, acción `--ui-action`, navegación azul oscuro e iconos Lucide. Un borde define las superficies; no hay nuevos assets, sombras decorativas ni fuentes externas. DESIGN.md y tokens.css siguen siendo la autoridad existente y no cambian.

## FORM

Cabecera compacta con hora de consulta y accesos a expediente/actualización. Dos regiones equivalentes: Atención de clientes e Infraestructura de red, con inventarios enlazados. Fila de histórico de eventos claramente nombrada. Lista reciente a ancho completo con fecha, teléfono de línea resuelto, prioridad, estado y ficha. Base comercial secundaria al pie. En móvil se apilan en el mismo orden DOM y las solicitudes son fichas, sin tabla horizontal.

## FIRST VIEWPORT

En 1163×884 y 1440×1000, atención e inventario y sus acciones se ven conjuntamente. En móvil390×844 se prioriza atención y enseguida infraestructura; las acciones no quedan detrás de cinco solicitudes. Los 14 eventos críticos son históricos, no alarmas activas. La hora muestra la última consulta exitosa en Lima, no actualización del origen ni tiempo real.

## INTERACTION

Ver pendientes abre ABIERTA+EN_PROCESO y mantiene su opción visible al recargar. Ver histórico abre CRITICA. Los tres recursos llevan al inventario correcto. Ver ficha carga el registro exacto con la consulta de detalle existente y al cerrar limpia su parámetro. El estado de búsqueda y filtro se conserva en URL; al cambiar entre módulos se vuelve a inicializar con sus parámetros. Consulta tiene los mismos accesos de lectura; permisos de escritura no cambian.

## MOTION Y ESTADOS

Sin secuencias de entrada. Solo indicador de petición pendiente, con reglas existentes de movimiento reducido. Actualizar anuncia el proceso y `aria-busy`. Si falla después de una consulta, mantiene datos y encabezado, muestra alerta y permite reintentar; el error inicial conserva cabecera. El vacío es explícito. Botones móviles de al menos44px, estado con texto y cifras extensas sin desbordamiento global. Los extremos se simulan solo en navegador.

## Implementación y evidencia

Dashboard.tsx y dashboard.css; App.tsx integra Dashboard y destinos con filtros/ficha. WebService en web_api/server.py incorpora exclusivamente el alias web PENDIENTE, validado para SOLICITUD_ATENCION, y resuelve números de línea. app/service.py no cambia.

Compilación aprobada. tests_web/test_dashboard.py:3 integraciones de lectura aprobadas. tests_web/browser_dashboard.cjs: 13 comprobaciones aprobadas, sin errores JS. Ocho anchos entre360 y1920px, navegación de pendientes/críticos/tres inventarios/ficha/expediente, restauración de filtros, móvil44px, recarga fallida y recuperación, error inicial, vacío, códigos extensos y cifras grandes.68 muestras de contraste representativo con mínimo 5,04:1. detector.json:[] tras una ejecución.

Capturas desktop.png (1440×1000), user-1163.png (1163×884), mobile.png (390×844) en esta carpeta y duplicadas en .impeccable/review/. Estados refreshing.png, refresh-error.png, initial-error.png, empty.png y extreme.png están aquí. Las capturas se toman con transiciones asentadas; se descartó la captura inicial móvil durante el cierre de la barra al redimensionar. Todos los archivos finales iniciales fueron abiertos para inspección. Cuentas temporales y sus sesiones se eliminan al terminar; no hay escrituras de negocio en las nuevas pruebas.

La revisión independiente identificó cantidades de inventario partidas entre dígitos en el extremo simulado. Se sustituyó ese comportamiento por notación compacta desde 10000, manteniendo valor íntegro en title/nombre accesible y números en una línea. Se renovaron las capturas y se añadió extreme-mobile.png. Las 13 comprobaciones volvieron a aprobar, incluida comprobación geométrica de línea y nombre accesible. El revisor confirmó la corrección con disposition: ship limitado al hallazgo puntuado. La regresión adicional de lectura/paginación/filtros/expediente de15 módulos aprobó. DESIGN.md y tokens.css permanecen intactos, y los13 archivos protegidos del escritorio conservan sus hashes.
