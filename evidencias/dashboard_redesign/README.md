# Evidencias del dashboard rediseñado

`brief.md` documenta la decisión del usuario y el contrato visual de esta superficie local.

## Capturas finales

- `desktop.png`: 1440×1000, visión mixta normal.
- `user-1163.png`: 1163×884, ancho de la captura del usuario.
- `mobile.png`: 390×844, contenido normal, sin menú durante una transición.
- `refreshing.png`: recarga en curso con datos conservados.
- `refresh-error.png`: fallo de recarga, datos anteriores y reintento.
- `initial-error.png`: fallo inicial con cabecera y recuperación.
- `empty.png`: respuesta vacía simulada.
- `extreme.png` y `extreme-mobile.png`: cifras grandes y código extenso simulados; las cifras de inventario permanecen en una línea, con valor íntegro accesible.

Los estados simulados afectan solo a la respuesta interceptada en un navegador de prueba. No cambian el contenido de Oracle o MongoDB.

## Resultados

`resultado.json`: 13 comprobaciones aprobadas y sin errores JS. `contraste.json`: 68 muestras representativas, mínimo 5,04:1. `detector.json`:sin hallazgos mecánicos tras una ejecución. `integridad.json`:900 registros de negocio en15 entidades. `escritorio.json`: 13 archivos protegidos comprobados, 0 modificados.

También aprobaron 3 pruebas nuevas de integración y 1 regresión de lectura de los15 módulos y expediente. Pruebas de datos sin escrituras de negocio; cuenta temporal del navegador y sesiones eliminadas al finalizar. Se actualizaron los localizadores de las pruebas anteriores para el nuevo título y componente del dashboard; no se afirma que toda la batería CRUD se haya ejecutado en esta intervención.

La revisión independiente emitió un único hallazgo sobre cantidades partidas. La corrección fue puntuada como resuelta y recibió `disposition: ship` para ese hallazgo, sin regresiones materiales observadas. El veredicto no sustituye pruebas en dispositivo físico o lector de pantalla.

## Documento de operación

Ver [`docs/DASHBOARD_WEB.md`](../../docs/DASHBOARD_WEB.md) para composición, rutas, filtros, permisos y alcance de la verificación. La aplicación queda iniciada en http://127.0.0.1:8770/ con Oracle y MongoDB disponibles.
