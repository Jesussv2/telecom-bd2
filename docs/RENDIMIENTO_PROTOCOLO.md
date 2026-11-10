# Protocolo de rendimiento — H17

Definido antes de ejecutar la carga de fase 6, el 8 de noviembre de 2026. Los resultados anteriores se conservan como históricos y no se comparan directamente: mezclaban HTTP real y TestClient, y no tenían duración sostenida.

## Objetivos locales

Todos los tiempos se miden desde el cliente HTTP, incluida la lectura completa de la respuesta. Percentiles por rango más cercano, sin interpolar. Criterios por operación y por escenario, fijados antes de medir:

- Acceso: p95 ≤ 2000 ms; respuesta 200 y cuenta individual correcta.
- Listados Oracle/MongoDB, búsquedas y ficha: p95 ≤ 1000 ms; contenido y paginación válidos.
- Expediente que combina motores: p95 ≤ 1500 ms; línea y relaciones correctas.
- Altas, ediciones y eliminaciones en cada motor: p95 ≤ 1500 ms; resultado persistido y auditado.
- Rechazo por versión desactualizada: p95 ≤ 1500 ms; respuesta 409, preservación del ganador y ninguna escritura de auditoría adicional por el intento rechazado.
- Reporte JSON y CSV: p95 ≤ 2000 ms. PDF: p95 ≤ 5000 ms. Respuestas válidas, tipo y contenido esperados, sin descarga vacía.
- Cero errores inesperados, pérdida de actualizaciones o auditorías omitidas. Los 409 intencionales se cuentan por separado y no se ocultan del total de peticiones. Se informa p50/p95/p99/máximo, muestras y rendimiento efectivo, también cuando una operación no cumple.

Son objetivos de aceptación para esta aplicación local, no acuerdos de servicio ni afirmaciones de capacidad de producción. El máximo y p99 son informativos. No se cambian umbrales al conocer los resultados. Un percentil con pocas observaciones se identifica mediante su número de muestras.

## Matriz y carga

Se utilizan dos destinos temporales independientes: 60 registros en cada una de las quince entidades (900 en total) y 3000 por entidad (45000 en total), con todas las referencias e índices del modelo. No se multiplica la demostración original. Se mantienen los límites del contenedor Oracle y de los pools de la aplicación.

Para cada volumen se comparan 1, 5 y 10 usuarios concurrentes, siempre mediante TCP/HTTP contra un servidor propio. Cada escenario incluye veinte segundos de calentamiento descartados y al menos 300 segundos de carga medida. La carga es cerrada: cada usuario realiza una operación y espera 150 ms antes de continuar. La tasa es la que permite ese flujo, no una tasa de llegada fija; no mide saturación ilimitada ni corrige omisión coordinada. Se registran el tiempo de admisión y el de drenaje final.

El recorrido alterna consultas comerciales y técnicas, búsqueda de línea, expediente, CRUD temporal de cliente y log técnico, control de versión, reporte mensual y descargas CSV/PDF. Cada usuario tiene cuenta propia y registros de trabajo propios. Con cinco y diez usuarios, las dos escrituras de un conflicto se envían en paralelo con cuentas activas distintas. Con un usuario se comprueba el rechazo de versión secuencial durante la carga y se hace una comprobación adicional de dos cuentas en paralelo fuera del tramo medido. No se presenta esa comprobación adicional como carga de un solo usuario. No se debilita el hash ni el control de acceso para medir. Se autentican durante el calentamiento y se vuelve a medir el acceso cada veinte segundos mediante una sesión transitoria; la sesión de trabajo permanece válida entre acciones.

Al terminar cada escenario se contrasta el número de escrituras aceptadas con la auditoría, su atribución y los valores finales. Las altas y bajas temporales deben dejar los conteos del negocio en el volumen inicial. Las revisiones periódicas de disponibilidad e integridad siguen activas con la configuración habitual.

## Recursos, consultas y preservación

Se registra equipo, memoria, CPU, versiones, límites de Docker y preparación de datos. Se muestrean recursos del servidor, generador, MongoDB y contenedor Oracle, junto con esperas/bloqueos de las sesiones Oracle del destino. Se inspeccionan índices y planes de las consultas representativas. Las mediciones de recursos son muestras y pueden omitir picos breves.

Los seis escenarios se ejecutan secuencialmente, sin otras pruebas/compilaciones deliberadas durante el tramo medido. Se pausa la web original para comparar íntegramente datos, identidad, auditorías, permisos y secuencias antes/después; se reinicia al terminar. Los motores originales permanecen encendidos. Se eliminan solo destinos aleatorios registrados por el ejecutor.

Si se demuestra un cuello de botella, se conserva el resultado inicial, se modifica únicamente lo justificado y se repite el escenario afectado con la misma duración y configuración. Cualquier interrupción queda marcada como incompleta y no satisface H17.

## Versión que se somete a aceptación

Las calibraciones breves identificaron coste de composición PDF y esperas del bloqueo de identidad en Python. La versión final evita el motor de párrafos para celdas que caben en una línea, agrupa texto al dibujar las filas y conserva los párrafos para texto largo. Dos procesos PDF separan ese trabajo de la API; se acotan a dieciséis exportaciones admitidas y se retiran sus variables de credenciales. Oracle usa conexiones independientes para lecturas de identidad y mantiene `AUTH_MUTEX` para escrituras entre procesos; SQLite conserva su bloqueo por conexión compartida.

Las comparaciones breves sirven para calibrar, no acreditan los cinco minutos. La aceptación se hará con la matriz completa y un manifiesto de hashes del código y de este protocolo. La instrumentación de identidad registra espera y uso del bloqueo de Python y tiempo de adquisición del pool, acumulados desde el arranque de cada volumen; no son percentiles exclusivos de una sola celda. Los planes de Oracle también son acumulados hasta su captura.

Cada volumen guarda `progreso.json` durante la carga. Crear `cancel.request` en la carpeta de esa ejecución solicita terminar los recorridos, retirar destinos y recuperar la web; el resultado queda interrumpido. El archivo de bloqueo local impide dos mediciones iniciadas con el lanzador. No ejecutar otra validación ni abrir la demostración manualmente mientras se compara su huella.
