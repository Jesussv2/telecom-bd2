# Entrega académica de Telecom

Edición actualizada del 10 de noviembre de 2026. Integrantes confirmados: **Jesús Cordova Cornejo, 202212095**, y **Fabrizio Castillo Jorge, 202311375**. El docente y la sección siguen pendientes. Lucía Torres Vega [DEMO] es una cuenta ficticia de pruebas, no una integrante del trabajo.

**Actualización del 10 de noviembre:** H08 y H13 se cerraron mediante cambio personal de Jesús, retiro de accesos compartidos y prueba con Narrador confirmada por el titular. Después se confirmó al segundo integrante y se creó `fabrizio.castillo`, operador sin administración, con cambio inicial obligatorio todavía pendiente. Los certificados conservan la fecha y el alcance de cada paso.

## Productos

La carpeta `output/entrega_20261110/` contiene el informe editable y PDF con ambos integrantes, los modelos en PDF A3, PNG y SVG, la presentación editable de 16 diapositivas, ejemplos BSON y fuentes. El ZIP actualizado `output/Entrega_BD2_Telecom_20261110.zip` reúne la entrega organizada y su manifiesto de integridad. La carpeta y el ZIP del día 9 se conservan como edición histórica.

Al descomprimir el ZIP, abrir `01_Informe_y_presentacion` para el informe y la presentación; `02_Modelos` para los diagramas; `05_Exportaciones` para los archivos nativos; y `07_Guias` para instalación, guion y matriz de requisitos. El código y la interfaz compilada están en `04_Aplicacion`: esa carpeta es la raíz desde la que se siguen los pasos de instalación. No es necesario copiar las evidencias de revisión a la base ni ejecutar migraciones sobre el equipo de origen para leer la entrega.

1. Informe completo y presentación con notas y fuentes.
2. Modelos relacional y documental, geografía, auditoría, identidades y arquitectura.
3. Scripts Oracle y MongoDB de creación, configuración, consultas y CRUD.
4. Aplicación web compilada y fuentes de web y escritorio, con dependencias declaradas.
5. Exportaciones académicas nativas de Oracle y MongoDB con restauración real comprobada.
6. Evidencias identificadas de pruebas, seguridad, rendimiento y recuperación.
7. Guías, matriz del PDF y guion de sustentación con preguntas de preparación.

La implementación tiene **60 registros por cada una de nueve tablas y seis colecciones de negocio: 900 registros**. El catálogo UBIGEO, sus asociaciones, los historiales y las identidades se cuentan aparte. La semilla reproducible crea 30 por entidad; la ampliación a 60 conserva las muestras originales y asigna identificadores nuevos a las copias. No se presupone numeración continua.

## Qué está comprobado

- Exportación académica de doce tablas Oracle y siete colecciones MongoDB. Su restauración reproduce datos, restricciones, índices, identidades automáticas y validadores. Las copias se retiraron después de comprobarlas.
- Respaldo operativo privado de diecinueve tablas Oracle, MongoDB, identidades, configuración y código. Se recuperó la aplicación en destinos separados y se comprobaron 27 peticiones API, 14 denegaciones y 15 pruebas del protocolo. Se invalida la sesión anterior solo en el destino.
- Sesiones persistentes, usuarios individuales, auditoría, control de ediciones obsoletas, revisión periódica de referencias, supervisión y monitoreo.
- Seis escenarios de carga local, con 60 y 3000 registros por entidad y 1, 5 y 10 usuarios: 99 885 peticiones, cero errores inesperados y 8248 conflictos previstos. Se cumplieron las metas p95 definidas; no acredita saturación máxima o capacidad de producción.
- Ensayo automatizado actual en una copia aislada: siete recorridos generales, ocho de demostración y trece capturas. No modificó datos, auditorías, identidades, permisos ni secuencias originales.

Los conteos de regresión de cohortes anteriores se mantienen con sus fechas y alcance. No se suman como casos únicos ni se presentan como ejecuciones nuevas.

## Separación del material privado

El ZIP académico no contiene las tablas de verificadores de identidad, contraseñas activas, archivos DPAPI, claves de recuperación, keyfile ni el respaldo operativo cifrado. Los permisos se documentan sin sus claves. El respaldo operativo y la copia transferible de su clave permanecen en las ubicaciones indicadas en `RECUPERACION_OPERATIVA.md`; no deben entregarse como anexos del curso.

El hash del ZIP permite detectar modificaciones; no es una firma digital. El manifiesto registra la versión de fuentes y las huellas de cada archivo. Las evidencias históricas mantienen su fecha y se identifican como tales.

## Demostración y seguimiento

El guion está en `GUION_SUSTENTACION.md`. Propone 12 a 15 minutos para contexto, modelos, acceso individual, CRUD en ambos motores, consulta sin escritura, conflicto, auditoría, expediente, reportes, consistencia y evidencia de recuperación. El tiempo y el reparto deben ajustarse al docente y a los aportes reales de los integrantes.

Antes de proyectar, ingresar con la cuenta personal, comprobar disponibilidad y usar una copia de ensayo para las escrituras. El cambio inicial de Jesús ya está completado y las cuentas compartidas están desactivadas. No es necesario repetir una importación larga en clase salvo que el docente la pida: mostrar el certificado y los archivos nativos permite explicar la recuperación.

Falta confirmar docente y sección, completar el primer ingreso de Fabrizio, registrar el seguimiento real de clases, practicar oralmente con el equipo y realizar la exposición de semana 15. La matriz distingue productos preparados de actividades que todavía no ocurrieron. No se inventan asistencia, aportes ni una calificación.

## Límites de uso

El aplicativo requiere motores y cuentas preparados; no incluye entornos virtuales ni node_modules. `INSTALACION_WINDOWS.md` explica la instalación. Todavía no se acredita una instalación completa y recuperación en otro equipo. El paquete no es un ejecutable portátil ni una operadora real.

El escritorio activo utiliza bases independientes para comparar sin alterar la web. La referencia original de trece archivos se conserva en un archivo y se verifica por SHA256. La interfaz web concentra las garantías de identidad y operación descritas en el informe.

Quedan pendientes H15, el ensayo completo en otro equipo, y el traslado físico del respaldo y su clave a medios separados. H08 y H13 tienen cierre documentado en el anexo del 10 de noviembre; los datos académicos y actividades reales siguen pendientes según se indica arriba.
