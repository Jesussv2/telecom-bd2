# Ejecución y lectura de las pruebas de rendimiento

El protocolo de aceptación está en `RENDIMIENTO_PROTOCOLO.md`. Se definieron sus objetivos antes de la carga sostenida. El ejecutor previo que mezclaba HTTP y TestClient fue sustituido; sus resultados históricos se conservan por separado.

## Ejecutar

Con Oracle y MongoDB iniciados, abrir `Medir-Rendimiento.cmd` o ejecutar desde PowerShell:

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File scripts/Medir-Carga.ps1
```

El comando crea dos volúmenes completos, de 60 y 3000 registros por entidad. Para cada volumen ejecuta 1, 5 y 10 usuarios, veinte segundos de calentamiento y cinco minutos de carga admitida, más el drenaje de solicitudes en curso. Son unos 32 minutos, además de preparación y limpieza. Pausa la web original y la recupera al finalizar; no apaga motores. No ejecutar otras pruebas o compilaciones durante la medición.

Para calibrar únicamente un recorrido antes de una prueba larga:

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File scripts/Medir-Carga.ps1 -Calibrar -Volumenes 3000 -Usuarios 10 -Duracion 30
```

La calibración nunca publica una medición sostenida. Una selección parcial tampoco reemplaza la matriz publicada. `Medir-Rendimiento.cmd` llama directamente a `scripts/Medir-Carga.ps1`, que no acepta los antiguos parámetros que ejecutaban parte de la carga sobre el origen.

Si una medición queda bloqueada después de terminar abruptamente PowerShell, comprobar el PID de `server/measurement.lock` dentro del perfil local antes de retirar ese bloqueo. Nunca eliminarlo con otro proceso de medición vivo. `cancel.request` en la carpeta de la ejecución solicita cancelación cooperativa y conserva su resultado como interrumpido.

## Evidencia

Cada ejecución tiene una carpeta nueva en `evidencias/correcciones_rendimiento/carga_/`; las calibraciones se guardan en `smoke_/` y no se presentan como aceptación.

- `resultado.json`: matriz, objetivos, equipo, versiones, duración, preservación y limpieza. El manifiesto identifica los archivos de código y protocolo medidos.
- `origen_antes.json` y `origen_despues.json`: conteos y hashes de datos, identidades, auditorías, permisos y secuencias del origen, sin sus valores privados.
- Por volumen, `usuarios_N.json` contiene las latencias y verificaciones. Las muestras comprimidas CSV permiten recalcular percentiles. `progreso.json` es informativo y no sustituye el resultado final.
- Los archivos de recursos contienen CPU y memoria del grupo de servidor, generador, MongoDB y contenedor Oracle. El CPU de procesos usa 100 % por núcleo lógico; el del host está normalizado al equipo completo. Los valores de bloqueo Oracle son muestras, no un registro de todas las esperas.
- `planes_N.json` conserva estadísticas y planes Oracle hasta esa captura e inspecciones MongoDB con documentos/claves examinadas. No equivale a trazar todas las consultas.
- La espera de identidad y adquisición de su pool es acumulada desde el arranque de cada volumen. No se presenta como un percentil exclusivo de la celda final.

Solo una matriz completa, terminada, con origen conservado y destinos retirados se publica en `evidencias/correcciones_rendimiento/resultado.json`. Esa publicación es atómica y la página **Rendimiento** permite comparar escenarios y operaciones. El cumplimiento de objetivos se evalúa separadamente del hecho de terminar la medición; si hay incumplimientos, la interfaz los indica.

## Interpretación

Los percentiles incluyen la conexión HTTP y la lectura completa de cada respuesta; excluyen calentamiento y preparación. Se muestra el tamaño de muestra. Los 409 intencionales se cuentan aparte; se comprueba que solo una escritura gana y que su valor queda almacenado. La auditoría debe coincidir exactamente con las escrituras aceptadas, incluido su actor. Al acabar, las quince entidades del destino deben tener el mismo contenido que antes del CRUD temporal.

La tasa es consecuencia de un flujo cerrado con pausa de 150 ms. No demuestra saturación máxima ni disponibilidad de producción. Las mediciones de CPU/memoria pueden omitir picos entre muestras, y el equipo conserva sus servicios habituales de Windows. La comparación entre calibraciones breves no sustituye los escenarios sostenidos ni un ensayo de despliegue en otro equipo.

Para interpretar planes se siguen las definiciones de [MongoDB sobre documentos y claves examinadas](https://www.mongodb.com/docs/manual/reference/explain-results/). La carga ampliada ajusta únicamente las secuencias de sus tablas temporales mediante [START WITH LIMIT VALUE de Oracle](https://docs.oracle.com/en/database/oracle/oracle-database/26/sqlrf/ALTER-TABLE.html), evitando colisiones al insertar después de preparar más de mil filas.
