# Resultados de rendimiento — fase 6

Medición terminada: 2026-11-09T00:30:35.708857+00:00 a 2026-11-09T01:03:39.293341+00:00 (UTC).

Se completaron seis escenarios HTTP reales, con 99,885 peticiones, 0 errores inesperados y 8,248 rechazos por versión previstos.

El cumplimiento se evalúa por operación y escenario. Los objetivos se fijaron en `RENDIMIENTO_PROTOCOLO.md` antes de la carga sostenida.

- 60 registros por entidad, 1 usuario: 300.021 s de admisión, 4,165 peticiones, 13.88 peticiones/s. Auditoría: verificada. Datos del escenario: conservados. Objetivos: cumplidos. Mayor p95: acceso, 363.84 ms (15 muestras).
- 60 registros por entidad, 5 usuarios: 300.026 s de admisión, 20,396 peticiones, 67.97 peticiones/s. Auditoría: verificada. Datos del escenario: conservados. Objetivos: cumplidos. Mayor p95: acceso, 451.87 ms (75 muestras).
- 60 registros por entidad, 10 usuarios: 300.029 s de admisión, 39,692 peticiones, 132.29 peticiones/s. Auditoría: verificada. Datos del escenario: conservados. Objetivos: cumplidos. Mayor p95: acceso, 547.31 ms (150 muestras).
- 3,000 registros por entidad, 1 usuario: 300.025 s de admisión, 2,813 peticiones, 9.38 peticiones/s. Auditoría: verificada. Datos del escenario: conservados. Objetivos: cumplidos. Mayor p95: pdf, 881.9 ms (116 muestras).
- 3,000 registros por entidad, 5 usuarios: 300.02 s de admisión, 13,451 peticiones, 44.77 peticiones/s. Auditoría: verificada. Datos del escenario: conservados. Objetivos: cumplidos. Mayor p95: pdf, 945.03 ms (555 muestras).
- 3,000 registros por entidad, 10 usuarios: 300.031 s de admisión, 19,368 peticiones, 64.12 peticiones/s. Auditoría: verificada. Datos del escenario: conservados. Objetivos: cumplidos. Mayor p95: pdf, 2016.76 ms (799 muestras).

Se retiraron los destinos temporales y la huella completa del origen coincidió antes y después. Las escrituras aceptadas coincidieron con su auditoría y los conflictos preservaron al ganador. El origen conserva sus 900 registros de negocio.

La página Rendimiento presenta la matriz y los percentiles por operación. La evidencia detallada está en `evidencias\correcciones_rendimiento\carga_\20261109T003035Z_eeeb73`. El resumen verificable está en `evidencias/correcciones_rendimiento/verificacion/resumen.json`.

## Optimizaciones justificadas

Las calibraciones identificaron composición PDF costosa y serialización de lecturas de identidad. Se redujo el trabajo de composición conservando filas y paginación, se separó el PDF en dos procesos y se retiró el bloqueo Python de las lecturas Oracle. Las escrituras conservan su bloqueo transaccional. Las calibraciones breves anteriores permanecen identificadas como tales y no sustituyen la aceptación sostenida.

## Límites

- HTTP real con modelo cerrado y pausa 150 ms; no mide saturación máxima.
- Estadísticas recogidas al completar peticiones; una petición que cruza el corte de calentamiento puede incluirse.
- Los recorridos admitidos completan su verificación y limpieza durante el drenaje.
- Las esperas de identidad y planes Oracle son acumulados por volumen.
- Cuentas operadoras sintéticas; escrituras de cliente y log, no todos los procesos comerciales.
- Muestreo de recursos en un equipo de uso habitual; no prueba capacidad de producción.
