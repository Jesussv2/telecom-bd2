# Entrega académica de Base de Datos II

Integrante confirmado: **Jesús Cordova Cornejo, 202212095**. Faltan el segundo integrante, su código, el docente y la sección. Se señalan en la portada; no se inventaron nombres ni contribuciones.

La carpeta `output/entrega/` contiene el informe editable, su PDF, los modelos y mapas, la presentación editable y ejemplos de documentos. `output/Entrega_BD2_Telecom.zip` reúne esos archivos, las bases exportadas, el código de las dos interfaces, los scripts y las evidencias.

## Relación con lo solicitado

- Contexto investigado: informe, fuentes citadas y mapas de elaboración propia.
- Justificación Oracle y MongoDB: decisiones de almacenamiento, estructura y límites explicados en el informe.
- ER y diccionario relacional: nueve tablas de negocio y tres auxiliares, con tipos, claves, reglas e índices.
- Modelo documental: seis colecciones de negocio, ejemplos completos, tipos, anidamiento, referencias e índices. La colección de auditoría está documentada en la guía técnica y los scripts.
- Implementación: scripts Oracle y MongoDB, 30 registros por tabla o colección de negocio y datos peruanos sintéticos.
- Pruebas: 37 pruebas web y de protección de respaldos y 11 de escritorio aprobadas en la ejecución consolidada. Se incluyen capturas y evidencia de permisos y CRUD.
- Exportaciones: dumps nativos y prueba real de restauración en destinos lógicos separados, con SHA256 y sin claves.
- Informe y presentación: DOCX, PDF y PPTX editable. Los modelos también se entregan como SVG, PNG y Mermaid.
- Aplicativo: fuentes de escritorio y web, distribución web compilada y dependencias declaradas. No se incluye el entorno virtual ni node_modules.

El seguimiento en clase, las respuestas al docente y la exposición de semana 15 son actividades del equipo. El paquete no acredita que hayan ocurrido ni asigna una calificación.

## Guion sugerido de exposición

Duración orientativa de 12 a 15 minutos, ajustable a las indicaciones del docente.

1. Explicar el problema y el contexto peruano. Diferenciar el tamaño real del mercado de los 450 registros sintéticos.
2. Mostrar el mapa de procesos y justificar la división entre motores.
3. Explicar las relaciones Oracle y el anidamiento MongoDB. Aclarar que contrato con línea es uno a cero o uno y que las referencias entre motores no son FK automáticas.
4. Abrir `Abrir-Web.cmd`. Iniciar sesión sin proyectar las claves. Mostrar un expediente de línea, un reporte y sus filtros.
5. Con operador, crear un cliente temporal con DNI de formato válido que no exista. Cambiar su nombre y revisar la ficha.
6. Abrir ese cliente en dos pestañas. Guardar un cambio en la primera y comprobar el conflicto en la segunda. Mostrar el borrador conservado y el historial antes/después.
7. Eliminar el cliente temporal si no tiene dependencias. Confirmar que desapareció del listado y que su historial permanece.
8. Con consulta, mostrar los controles de solo lectura y la evidencia de rechazo de escrituras. Evitar cambiar registros de muestra durante la exposición.
9. Mostrar el manifiesto de respaldo, el log de importación y el resultado de comparación. No es necesario ejecutar una restauración larga durante la exposición salvo que el docente lo solicite.
10. Mostrar brevemente escritorio y explicar qué se conservó y qué garantías pertenecen exclusivamente a la web.
11. Cerrar con los límites reales: usuarios compartidos, reconciliación pendiente, sesiones en memoria y rendimiento aún no medido.

La presentación incluye notas para explicar cada diapositiva y rastrear sus fuentes. Antes de ensayar, comprobar que Oracle y MongoDB estén disponibles, cerrar paneles con credenciales y ajustar el zoom a la pantalla de exposición.

## Preparación del equipo

El reparto entre integrantes debe acordarse y reflejar aportes reales. Como propuesta, una persona puede explicar contexto, Oracle y seguridad; la otra, documentos, interfaz y recuperación. Ambos deben comprender las relaciones entre motores y poder ejecutar la demostración completa.

Completar antes de entregar:

- Segundo integrante y código, docente y sección en el DOCX y la portada correspondiente.
- Confirmación de la duración y el formato de recepción del aula virtual.
- Ensayo de la demostración en el equipo de exposición.
- Registro real del seguimiento en clases y de la participación de cada integrante.

Las instalaciones y credenciales de Windows son locales. El paquete incluye instrucciones y fuentes; no es un instalador portátil que garantice funcionar en otro equipo sin preparar Oracle, MongoDB, los drivers y las cuentas. No se realizaron pruebas de carga ni se declaró cumplimiento regulatorio de una operadora real.

## Bitácora técnica y seguimiento

Los resultados fechados están en los JSON y logs de `evidencias/`. Reflejan verificaciones técnicas, no asistencia a clases. Para el seguimiento académico, registrar cada clase real con fecha, pregunta del docente, respuesta del equipo, evidencia revisada y próximo compromiso. No rellenar clases retrospectivas con actividades no realizadas.
