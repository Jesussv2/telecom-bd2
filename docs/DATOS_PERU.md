# Datos de demostración en el contexto peruano

El proyecto utiliza ahora el escenario ficticio **Telecom Académica Perú**. Se adaptaron las 270 filas de Oracle y los 180 documentos de MongoDB conservando sus claves, ObjectId y relaciones. El cambio se refleja en la interfaz web al actualizar sus consultas.

## Escenario

- **Clientes:** 25 personas con DNI de ocho dígitos y cinco empresas de demostración con RUC de once dígitos. Los nombres llevan `[DEMO]` o `Demo`; los correos usan `example.test`. Estos números no se consultaron ni validaron contra RENIEC o SUNAT y no identifican a clientes reales del proyecto. Una coincidencia numérica con un documento existente no implica relación con su titular.
- **Telefonía:** líneas de nueve dígitos que empiezan en 9 y contactos con prefijo internacional `+51`. Son números generados para la muestra; no se comprobó si están asignados. No llamar ni enviar mensajes a estos números. Los ICCID se conservan como identificadores sintéticos internos.
- **Planes:** 30 planes ficticios «Perú Conecta», con segmentos Personal, Estudiante, Emprendedor, Trabajo y Negocio. Incluyen paquetes de 10, 20, 30, 50, 75 o 100 GB y cargos de S/ 29.90 a S/ 89.90. Para el catálogo se utiliza 1 GB = 1000 MB. Son precios de laboratorio, sin relación con ofertas de operadores comerciales.
- **Pagos:** importes en PEN, coherentes con el precio pactado del contrato, y operaciones identificadas con el prefijo `PE-DEMO-OP`. Se conservan los medios efectivo, transferencia y tarjeta ya admitidos por el modelo. No se añadió facturación tributaria ni procesamiento de pagos reales.
- **Ubicación:** 30 estaciones de demostración distribuidas en distritos de Lima y Callao y ciudades como Arequipa, Trujillo, Chiclayo, Piura, Cusco, Huancayo, Iquitos, Tacna, Puno, Juliaca, Pucallpa, Tarapoto, Cajamarca, Huánuco, Ica, Chimbote y Huaraz. Las coordenadas son aproximaciones urbanas para simular recorridos; no representan infraestructura ni cobertura reales. Las direcciones dicen «Punto de prueba».
- **Operación:** solicitudes, eventos, diagnósticos y logs mencionan las zonas correspondientes. Las mediciones usan las mismas coordenadas de sus estaciones. Los informes conservan las relaciones con solicitudes, antenas y equipos.
- **Fechas:** las altas y las activaciones se muestran a las 09:00 de Lima y los pagos a las 10:00. Se almacenan los timestamps en UTC. Las fechas sin hora de los contratos mantienen su día de calendario.

## Ejemplos visibles

El cliente «María Fernanda Quispe Huamán [DEMO]» tiene un documento de demostración de ocho dígitos. La primera estación se denomina «EB Demo Miraflores». El primer plan es «Perú Conecta Personal 10 GB», con un cargo mensual de S/ 29.90. Los incidentes incluyen el distrito y el departamento de la estación correspondiente.

## Aplicación y conservación

`scripts/datos_peru.py` define los datos peruanos. `fixture()` los utiliza para las nuevas instalaciones y las pruebas; `fixture_v1()` conserva el conjunto inicial para reconocer las muestras antiguas. Los scripts SQL y mongosh generados también contienen la nueva muestra.

`scripts/Adaptar-Datos-Peru.ps1` sin parámetros muestra el plan sin escribir. Con `-Aplicar` adapta únicamente registros que coincidan exactamente con las muestras conocidas. Conserva los registros nuevos y las muestras editadas por el usuario. La comparación se repite durante la escritura. No cambia esquemas, no elimina registros ni vuelve a cargar las bases.

Antes de cada aplicación con cambios se guardó una copia completa en `exportaciones/antes_peru_*/datos.extjson`, con un archivo SHA256. La primera copia conserva el conjunto genérico original; la siguiente conserva la adaptación anterior al ajuste horario. Estos archivos son copias de datos de esta operación; **no sustituyen los volcados finales de Oracle y MongoDB pendientes para la entrega académica**.

Oracle se actualiza en una transacción. Si falla el proceso antes de confirmar, se revierte Oracle y se intenta compensar cada documento modificado en MongoDB sin sobrescribir ediciones posteriores. No es una transacción distribuida entre ambos motores.

El resultado se registra en `evidencias/adaptacion_peru.json`. La verificación de integridad está en `evidencias/verificacion_modelo.json`. Las dos interfaces conservan su código y sus accesos; ambas usan el mismo conjunto peruano de datos.

## Fuentes de los formatos

- [SUNAT: composición del RUC y sus once dígitos](https://centrovirtual.sunat.gob.pe/tramites/inscribete-ruc).
- [Ministerio de Transportes y Comunicaciones: numeración móvil nacional de nueve dígitos, comenzando en 9](https://portal.mtc.gob.pe/page_english/front-end/services/questions.html).
- [Ministerio de la Mujer: instructivo que describe el DNI de ocho dígitos](https://portalestadistico.warminan.gob.pe/wp-content/uploads/2026/02/Instructivo-Empoderamiento-Economico-2025-vf-F.pdf).
- [Colegio de Ingenieros del Perú: código +51 y formato celular peruano](https://colegiate.cip.org.pe/instructivos/manual_usuario_precolegiado_2025.pdf).

Las fuentes respaldan los formatos usados en la muestra; no acreditan identidad, asignación telefónica ni cumplimiento normativo de un servicio comercial.
# Ampliación de la carga de demostración

La carga operativa se amplió de 30 a **60 registros por cada una de las nueve tablas y seis colecciones de negocio: 900 en total**. Los 450 originales permanecen sin cambios. Las copias usan identificadores nuevos, códigos y documentos únicos y referencias a los contratos, líneas, infraestructura y solicitudes copiados. Los nombres de clientes, planes y estaciones copiados llevan `[COPIA]`; los números son sintéticos y no verifican identidades reales.

El catálogo UBIGEO, usuarios, sesiones y auditorías anteriores no se duplicaron. Se agregaron 450 eventos reales de creación, identificados por `sistema:duplicacion`. El diario y los mapas de identificadores están en `evidencias/duplicacion/`; la copia nativa previa está en `exportaciones/antes_duplicacion_20261107T014702Z/`. Los informes y mediciones anteriores conservan su fecha y su carga original, no se actualizan retrospectivamente. La generación inicial reproducible sin respaldo es de 30 por módulo; la carga ampliada de 60 por módulo se distribuye ya lista en el respaldo de entrega (el script único que generó esa ampliación se retiró del repositorio).

