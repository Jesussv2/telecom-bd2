# Ubicaciones y reportes de la versión web

Los puntos 3 y 4 están implementados en la web. La aplicación de escritorio y sus accesos originales se conservan para comparar. Los 450 registros de negocio se mantienen; se añadieron un catálogo geográfico y las asociaciones de estaciones con ese catálogo.

## Ubicaciones

En **Infraestructura > Estaciones base**, el formulario permite elegir **Departamento > Provincia > Distrito**. Al cambiar una selección se limpian las que dependen de ella. La API comprueba la correspondencia de los tres niveles y guarda el código UBIGEO; el nombre del distrito se obtiene de ese código. La estación y su asociación geográfica se guardan en una transacción Oracle.

El catálogo se descargó del Sistema de Consulta de Códigos Estandarizados del **INEI, versión 2026**. Contiene 25 agrupaciones departamentales —los 24 departamentos y Callao—, 196 provincias y 1.893 distritos. Se conserva localmente, por lo que los selectores no necesitan conexión a Internet. La procedencia, la fecha de descarga y la huella SHA256 están en `web_api/data/ubigeo_fuente.json`.

Las 30 estaciones de muestra se clasificaron según sus ubicaciones peruanas ya definidas. No se reemplazaron sus identificadores, coordenadas, nombres ni direcciones. No se adivina la ubicación de registros nuevos o editados desde otras herramientas: las estaciones sin asociación aparecen como **Sin clasificar** hasta que se complete su ubicación desde la web.

Los listados de estaciones, antenas, equipos, mediciones, conexiones, eventos, logs e informes técnicos permiten filtrar por departamento, provincia o distrito. En los informes técnicos el filtro comprueba sus recursos relacionados. Los registros comerciales de una línea móvil no se asignan a una zona fija de antena.

Las tablas auxiliares son `UBIGEO_PERU` y `ESTACION_UBIGEO`. La segunda relaciona la estación con un distrito del catálogo y se elimina en cascada al eliminar esa estación. El catálogo es de solo lectura para las cuentas de la aplicación. Las nueve tablas de negocio originales siguen definidas sin cambios para el escritorio; su editor conserva el campo libre de distrito, mientras la clasificación estructurada se mantiene desde la web.

## Reportes

En el menú lateral, abre **Reportes**. Las consultas se actualizan al cambiar los filtros y se pueden descargar en CSV o PDF.

- **Pagos mensuales:** filtra la fecha efectiva del pago, con estado registrado, anulado o todos. La recaudación suma únicamente pagos registrados. Se muestra también el periodo comercial para distinguirlo del mes de pago.
- **Consumo de servicios:** agrupa por línea, servicio y unidad dentro del mes seleccionado. Datos en MB, llamadas en minutos y mensajes SMS tienen totales separados.
- **Seguimiento de solicitudes:** filtra por mes de apertura y estado actual. La selección inicial muestra pendientes: abiertas o en proceso.
- **Fallos y eventos de red:** filtra por mes, tipo de evento, departamento/provincia/distrito y, opcionalmente, una estación. La selección inicial muestra fallos de antena. Presenta recuentos por estación y severidad.

El mes se interpreta en **America/Lima** mediante un intervalo que incluye el primer instante del mes y excluye el primero del mes siguiente; se consulta su equivalente UTC. Dejarlo vacío consulta todo el historial.

Los eventos usan la ubicación actual de la estación asociada. La clasificación no reconstruye ubicaciones históricas. Pagos, consumo y solicitudes no usan filtros de estación: el modelo no les asigna una ubicación geográfica permanente.

La tabla muestra diez filas por página. La descarga vuelve a consultar con los mismos filtros e incluye todos sus resultados, hasta un máximo de 5.000 filas; si se supera el límite se solicita acotar la consulta. Si se modifican datos entre la consulta y la descarga, el archivo refleja la consulta nueva.

El CSV usa UTF-8 con BOM y neutraliza valores de texto que podrían interpretarse como fórmulas al abrirlos en una hoja de cálculo. El PDF incluye título, filtros, fecha de generación en Lima, totales, cabeceras repetidas y páginas numeradas. Las descargas requieren sesión; el rol de consulta también puede utilizarlas.

## Preparación y pruebas

El entorno de esta máquina ya está preparado. Para repetir la instalación de las tablas auxiliares después de instalar las bases y las cuentas originales:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File scripts/Preparar-Ubicaciones.ps1
```

El preparador crea únicamente los objetos auxiliares ausentes, carga códigos ausentes y clasifica muestras reconocidas que todavía no tengan asociación. Si un código existente tiene nombres diferentes a los del catálogo, se detiene para revisión. No borra ni recarga datos de negocio.

La generación PDF utiliza ReportLab, instalado exclusivamente en el entorno `web-venv`. La versión fijada y sus dependencias están en `web_api/requirements.txt`; se utiliza Arial de Windows para las tildes y caracteres de los reportes. El entorno de escritorio permanece independiente.

Pruebas de API, geografía, formatos y exportación:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File scripts/Probar-Web.ps1
```

Pruebas de uso y descargas reales en Chrome:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File scripts/Probar-Reportes-Web.ps1
```

Las pruebas de escritura crean estaciones temporales y las eliminan. Las capturas y resultados están en `evidencias/reportes/`. El resultado de preparación está en `evidencias/ubicaciones.json`. El diagrama adicional está en `diagramas/ubicaciones.mmd`.

Para utilizar las novedades, actualiza la web con F5 e inicia sesión nuevamente si la API se reinició. Las credenciales no cambiaron.

Fuente: [INEI - Sistema de Consulta de Códigos Estandarizados](https://webapp.inei.gob.pe:8443/sisconcode/main.htm), opción UBIGEO, versión 2026, consultada el 4 de noviembre de 2026. Los códigos y nombres del catálogo son referencias geográficas; las estaciones y operaciones del laboratorio siguen siendo ficticias.
