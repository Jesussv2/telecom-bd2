# Primera implementación de las bases

Estado al 3 de noviembre de 2026: modelo físico inicial creado y primeras muestras (30 por entidad) cargadas en Oracle y MongoDB locales. **Nota vigente (23 de noviembre de 2026):** la implementación final amplía el volumen a **60 registros por cada una de las 15 entidades de negocio (900 registros)**, añade restricciones `UNIQUE` en `CLIENTE.telefono_contacto`, `PLAN_SERVICIO.nombre` y `ESTACION_BASE.nombre`, suma índices compuestos y multikey en ambos motores y separa el esquema `TELECOM_AUTH_OWNER`; consultar `ENTREGA_ACADEMICA.md`.

## Resultado vigente (corte final)

- **Oracle (`TELECOM_OWNER` + `TELECOM_AUTH_OWNER`):** 9 tablas de negocio × 60 filas = **540 filas**, más 3 auxiliares (`UBIGEO_PERU` 1 893 distritos INEI, `ESTACION_UBIGEO` 60 clasificaciones y `AUDITORIA_WEB`) y 7 tablas aisladas de identidad (`TELECOM_AUTH_OWNER`).
- **MongoDB (`telecom_operaciones`, Replica Set `bd2rs`):** 6 colecciones de negocio × 60 documentos = **360 documentos** (**900 registros de negocio totales**), más `auditoria_web` con transacciones ACID multi-documento.

## Resultado de la primera implementación (3 de noviembre)

- Oracle: 9 tablas con 30 filas cada una, 270 filas en total.
- La versión web añade dos tablas auxiliares: UBIGEO_PERU (1.893 códigos del catálogo INEI 2026) y ESTACION_UBIGEO (30 asociaciones de las estaciones de muestra). No forman parte de las nueve tablas de negocio originales. Consultar `UBICACIONES_Y_REPORTES.md`.
- MongoDB: 6 colecciones con 30 documentos cada una, 180 documentos en total.
- Auditoría web: tabla auxiliar `AUDITORIA_WEB` en Oracle y colección `auditoria_web` en MongoDB, adicionales a los 450 registros de negocio. MongoDB 27018 funciona como replica set local `bd2rs` de un nodo para confirmar documento y auditoría en una misma transacción. Consultar `AUDITORIA_Y_CONCURRENCIA.md`.
- 450 registros sintéticos adaptados al contexto peruano: clientes de demostración con DNI/RUC, celulares de nueve dígitos, planes y pagos en soles, y ubicaciones de Perú. No representan abonados ni infraestructura reales. Ver `DATOS_PERU.md` para el alcance y las copias previas.
- Oracle: claves primarias, foráneas, únicas, campos obligatorios, validaciones e índices de consulta.
- MongoDB: validación estricta de campos/tipos y reglas de negocio, con 12 índices de consulta y referencia cruzada además de los índices automáticos de _id.
- Verificadas todas las referencias MongoDB hacia Oracle y la pertenencia de antenas/equipos a estaciones en eventos de red.
- 11 pruebas negativas aprobadas: 5 restricciones Oracle y 6 validaciones MongoDB.

El resultado ejecutado se conserva en `evidencias/verificacion_modelo.json`.

## Archivos

- `scripts/modelo_telecom.py`: definición versionada de tablas, documentos y generador determinista de muestras.
- `scripts/implementar_bases.py`: generación de entregables, despliegue y comprobación.
- `oracle/01_esquema.sql`: estructura física, restricciones e índices, utilizable desde SQL*Plus en un esquema vacío.
- `oracle/03_datos.sql`: carga inicial SQL con nombres explícitos de columnas; ejecutar solo una vez sobre tablas vacías.
- `oracle/05_verificacion.sql`: conteos por tabla.
- `oracle/06_consultas.sql`: consultas iniciales para revisar relaciones y pagos.
- `mongodb/01_colecciones.js`: colecciones y validadores, para mongosh con usuario administrador.
- `mongodb/02_indices.js`: índices.
- `mongodb/04_datos.js`: muestras en Extended JSON, con fechas BSON y ObjectId.
- `mongodb/modelo.json`: especificación completa de campos, documentos anidados y validadores.
- `mongodb/06_consultas.js`: consultas y agregaciones iniciales.
- `diagramas/ER_telecom.mmd`: diagrama entidad-relación completo en Mermaid (`PK`, `FK`, `UK` y cardinalidades Crow's Foot).
- `diagramas/01_contexto.mmd`, `02_red.mmd`, `04_documentos.mmd`, `05_auxiliares.mmd`, `07_arquitectura.mmd`, `identidades.mmd`, `ubicaciones.mmd` y `referencias_documentales.mmd`: fuentes editables en Mermaid del contexto, red, modelo documental, objetos auxiliares, identidades y arquitectura.

## Uso y repetición

Las bases ya están cargadas. Para abrirlas, usar `Iniciar-Entorno.cmd` y `Terminal-Proyecto.cmd`, como indica `CONEXION_BASES.md`.

Para verificar sin volver a cargar datos, ejecutar desde la carpeta del proyecto:

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\scripts\Implementar-Bases.ps1 -Verificar
```

`Implementar-Bases.cmd` crea solo los objetos que faltan y carga Oracle únicamente si todas las tablas están vacías. Si detecta una carga Oracle parcial, se detiene para su revisión. En MongoDB agrega solo ObjectId de muestra ausentes y no sobrescribe documentos existentes. Si el validador existente difiere del previsto, se detiene. No contiene DROP de tablas o colecciones de negocio.

La ruta alternativa es ejecutar los SQL y JavaScript generados en el orden numérico, en un entorno nuevo. Estos scripts de carga directa no son idempotentes: una segunda ejecución produce errores de duplicidad. Para repetir la preparación, usar el lanzador Python/PowerShell.

Los identificadores de muestra Oracle son del 1 al 30. Las columnas identity comienzan en 1000 para separar nuevas altas de los identificadores explícitos de las muestras. MongoDB mantiene ObjectId deterministas para que repetir la carga no duplique los documentos.

Los instantes técnicos Oracle se interpretan como UTC y MongoDB usa BSON Date UTC. La interfaz muestra esos instantes en America/Lima; las fechas civiles de contrato e instalación se conservan como fechas sin desplazamiento horario.

## Alcance de las verificaciones

Las pruebas negativas Oracle intentan modificar filas de muestra y revierten siempre la transacción. Las de MongoDB intentan insertar documentos inválidos; se espera el rechazo del validador. El verificador usa los identificadores 1 y 2 de las muestras para algunas pruebas, por lo que conviene conservarlos durante el desarrollo.

Las comprobaciones de referencias cruzadas se ejecutan en el verificador y la aplicación valida referencias en sus escrituras. MongoDB no impone una FK hacia Oracle. La versión 2 añade una reconciliación periódica, reparación explícita auditada y bloqueo de destinos durante escrituras web; las transacciones de cada motor no constituyen una transacción distribuida. Usuarios y sesiones se conservan en un esquema auxiliar Oracle; consultar `OPERACION_WEB.md`.

Las cuentas actuales Oracle y MongoDB se describen en `CONEXION_BASES.md` y `SEGURIDAD_DE_ACCESO.md`. TELECOM_OWNER es la cuenta de diseño; TELECOM_APP y TELECOM_LECTOR ya cuentan con permisos de operador y lectura sobre las tablas, respectivamente. La interfaz utiliza las cuentas de aplicación.

## Trabajo siguiente

Las exportaciones nativas finales y su restauración lógica aislada en los mismos servidores locales ya están verificadas; consultar `RESPALDOS_Y_RESTAURACION.md` y `evidencias/respaldos/ultima_restauracion.json`. El paquete incluye negocio, ubicaciones y auditoría. La web se conserva funcional. La investigación, los modelos renderizados, el informe editable/PDF y la presentación editable de 16 diapositivas están preparados en `output/entrega_20261123/`. El ZIP académico (`output/Entrega_BD2_Telecom_20261123.zip`) se describe en `ENTREGA_ACADEMICA.md`. Docente: Eduardo Yauri Lozano; ambos integrantes están confirmados; faltan revisar con el equipo y ensayar; no se acredita seguimiento en clases ni exposición mediante estos archivos.
