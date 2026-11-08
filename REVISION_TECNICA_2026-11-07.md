# Revisión integral de Telecom

Fecha de revisión: 7 de noviembre de 2026 · Entorno local Windows · Proyecto de Base de Datos II.

## Dictamen

**Es un prototipo académico avanzado con capacidades reales, pero todavía no es una versión final coherente ni un sistema listo para operación profesional.** La separación Oracle/MongoDB, los controles de escritura web y la interfaz aportan valor. Los problemas principales están en la conservación de datos, las reglas de negocio, la coexistencia con el escritorio, la recuperación y la reproducibilidad de la entrega. Cambiar de lenguaje, agregar más pantallas o seguir duplicando registros no resolvería esos puntos.

La implementación visual tiene una identidad coherente para una plataforma de telecomunicaciones: navegación por operaciones, atención e infraestructura, vocabulario del dominio y formatos locales. Supera ese criterio de coherencia; no supera todavía la revisión funcional completa. Hay defectos verificables detrás de una presentación visual relativamente madura.

Se registran **21 hallazgos: 7 P1 y 14 P2**. P1 significa resolver antes de declarar estable el siguiente corte; P2 significa consolidación necesaria con una alternativa de uso o exposición limitada en el entorno actual. Estas prioridades son de ingeniería del proyecto, no una clasificación CVSS ni una nota académica. No se acreditó un incidente de seguridad ni pérdida de registros existentes de la muestra.

## Alcance y resultados comprobados

Se inspeccionaron aplicación de escritorio, frontend, API, servicios compartidos, esquemas y validadores de ambos motores, identidades, concurrencia, auditoría, consistencia, reportes, scripts de operación, respaldos, pruebas y paquete académico. Se leyó el PDF original del enunciado y el informe de entrega. La revisión combina lectura de código, pruebas ejecutadas, consultas de solo lectura, reproducciones temporales y comprobaciones de navegador.

- **Datos:** 9 tablas Oracle y 6 colecciones MongoDB de negocio, con 60 registros cada una: **900 en total**. El conteo excluye UBIGEO, relaciones auxiliares, identidades y auditorías.
- **Consistencia actual:** la comprobación de 360 documentos y 660 referencias terminó CLEAN, sin referencias huérfanas. Tampoco se observaron las contradicciones contrato/línea en la muestra existente. Esto describe el estado consultado; no demuestra que todas las operaciones futuras preserven las reglas.
- **Pruebas web:** 48 aprobadas y 5 fallidas de 53; **escritorio:** 10 aprobadas y 1 fallida de 11. Total: **58/64 aprobadas y 6 fallidas**. Los seis fallos corresponden a expectativas obsoletas del volumen y de la paginación; son defectos de verificación, no seis caídas de la aplicación.
- **Compilación web:** TypeScript/Vite completaron la construcción. JavaScript principal: 435,99 kB, 135,92 kB comprimido; CSS: 87,75 kB, 17,18 kB comprimido. El tamaño por sí solo no permite afirmar un problema de experiencia ni buenos tiempos de carga.
- **Dependencias:** npm audit devolvió cero vulnerabilidades reportadas para el árbol consultado de 181 dependencias. pip check no encontró incompatibilidades. No se ejecutó una auditoría de vulnerabilidades Python; ninguno de estos resultados certifica la seguridad del sistema.
- **Navegador:** recorrido por 21 rutas a 1440 px y 8 rutas representativas a 390 px, en Chrome automatizado. No se registraron excepciones de página ni peticiones fallidas en esos recorridos; no se observó desbordamiento horizontal global. Las tablas anchas mantienen desplazamiento propio. Esto no equivale a una prueba en un teléfono físico.
- **Accesibilidad:** ocho estados examinados con axe-core 4.14. Se confirmó una clase de defecto en nombres accesibles; los casos incompletos de contraste, foco y ARIA requieren inspección manual. El detector de patrones de código no emitió hallazgos, pero sí hubo fallos en el comportamiento renderizado.
- **Escritorio preservado:** los 13 archivos de la referencia anterior coinciden por hash. Conservar el código original cumple la intención de comparación, pero requiere decidir sobre qué datos puede escribir.
- **Servicios:** aplicación, Oracle y MongoDB se observaron escuchando en 127.0.0.1. La evaluación de exposición se limita a ese uso local; no se ha acreditado una configuración pública.

## Lo que está bien resuelto y conviene conservar

1. **La elección de tecnologías es razonable.** Oracle concentra relaciones, restricciones y transacciones comerciales; MongoDB permite documentos técnicos con estructuras diferentes. React/TypeScript y la API Python son adecuados para esta aplicación. El PDF permite cualquier lenguaje y no obliga a usar Tkinter ni a cambiar a otra plataforma.
2. **La web tiene controles de concurrencia reales.** Solicita versión previa para modificar, distingue versión ausente y conflicto, bloquea las filas Oracle necesarias y audita dentro de la transacción correspondiente. MongoDB utiliza transacciones para la modificación y su auditoría. Las pruebas cubren conflictos, permisos y reversión ante errores. Estas garantías tienen el alcance de las rutas web, no de cualquier cliente de base de datos.
3. **Hay separación de permisos y consultas parametrizadas.** El código revisado usa parámetros y listas de entidades admitidas; las cuentas de consulta y operación no tienen el mismo alcance. Las identidades y sesiones persistentes ya existen, por lo que sería incorrecto seguir presentándolas como una función pendiente de implementar.
4. **Hay defensas útiles de sesión y exportación.** Tokens de sesión aleatorios almacenados mediante hash, cookies HttpOnly y SameSite, comprobación CSRF, caducidad absoluta e inactividad, protección de CSV frente a fórmulas y escape de contenido en PDF. No se probaron todos los ataques posibles.
5. **Existe trabajo verificable de recuperación y contexto peruano.** Hay exportaciones nativas y un certificado histórico de restauración; no son solo JSON. UBIGEO, moneda y formatos locales están incorporados. El problema es actualizar y ampliar el alcance del respaldo, no empezar esa función desde cero.

## Hallazgos priorizados

Cada hallazgo distingue evidencia, consecuencia, corrección propuesta y criterio de aceptación. Las correcciones siguientes son recomendaciones; no se aplicaron a la aplicación durante esta revisión.

### H01 · P1 · Editar un documento elimina campos adicionales válidos

**Área:** Integridad. **Ubicación:** [web_api/changes.py](<C:/Users/Jesus/OneDrive/Desktop/BD2 - PROJECT/web_api/changes.py:161>).

**Evidencia:** En un consumo temporal se agregó external_metadata, permitido por el esquema MongoDB. Al editar únicamente cantidad mediante el servicio web, external_metadata desapareció. La auditoría conserva el valor anterior, pero el documento operativo lo pierde. Reproducción: reglas.json.

**Consecuencia:** Una ampliación del esquema o una importación puede perder información al pasar por el formulario actual. La misma reconstrucción se utiliza al corregir referencias.

**Corrección propuesta:** Definir el contrato de actualización: preservar campos no editables o aplicar cambios explícitos sobre el documento leído dentro de la transacción; distinguir la eliminación intencional de la omisión. Mantener comprobación de versión y auditoría.

**Aceptación:** Una edición y una reparación de referencias conservan campos adicionales, incluidos los anidados. La eliminación explícita de campos opcionales sigue funcionando.

La semántica de reemplazo completo está documentada por [MongoDB](https://www.mongodb.com/docs/v8.3/reference/method/db.collection.replaceone/); el defecto se confirmó con una reproducción local, no solo por lectura de esa documentación.


### H02 · P1 · El ciclo de contrato y línea permite estados contradictorios

**Área:** Negocio. **Ubicación:** [app/service.py](<C:/Users/Jesus/OneDrive/Desktop/BD2 - PROJECT/app/service.py:160>).

**Evidencia:** Con un contrato y una línea temporales, cancelar el contrato dejó la línea ACTIVA. Después de reactivar el contrato, eliminar su única línea dejó el contrato ACTIVO sin línea. El código exige línea para activar un contrato, pero no protege la condición al borrar la línea. Reproducción: reglas.json. Los datos de muestra actuales no contienen estos casos.

**Consecuencia:** Las pantallas pueden indicar un servicio activo que no tiene línea, o una línea activa cuyo contrato está cancelado.

**Corrección propuesta:** Acordar transiciones válidas entre contrato y línea, centralizarlas y ejecutarlas en una transacción Oracle. Rechazar la eliminación o realizar una baja coordinada cuando corresponda.

**Aceptación:** Crear, activar, cancelar, reasignar y eliminar respetan las mismas invariantes, también con solicitudes concurrentes.


### H03 · P1 · El respaldo certificado no recupera la versión actual completa

**Área:** Recuperación. **Ubicación:** [scripts/respaldos.py](<C:/Users/Jesus/OneDrive/Desktop/BD2 - PROJECT/scripts/respaldos.py:200>).

**Evidencia:** El último respaldo certificado es del 4 de noviembre: 270 filas Oracle y 180 documentos MongoDB de negocio, frente a 900 registros actuales. Sus hashes siguen siendo válidos. El exportador fija TELECOM_OWNER y excluye TELECOM_AUTH_OWNER, donde residen cuentas, sesiones y eventos de seguridad.

**Consecuencia:** Recuperar únicamente ese paquete devuelve una muestra anterior y no recupera las identidades ni sus cambios. Una exportación nueva con el mismo script seguiría omitiendo identidades.

**Corrección propuesta:** Separar la entrega académica sin secretos de un respaldo operativo privado que incluya identidades y configuración recuperable. Actualizar el corte y probar recuperación completa en destinos aislados; definir conservación y copia independiente.

**Aceptación:** Una restauración recupera el corte vigente, permisos y cuentas de forma documentada, invalida sesiones antiguas cuando corresponda y conserva el origen. No se incluyen hashes de contraseñas en el ZIP académico.


### H04 · P1 · El paquete académico y el informe describen otra versión

**Área:** Entrega. **Ubicación:** [ENTREGA_ACADEMICA.md](<C:/Users/Jesus/OneDrive/Desktop/BD2 - PROJECT/ENTREGA_ACADEMICA.md:1>).

**Evidencia:** En las carpetas de código comparadas, la copia de entrega tiene 17 archivos diferentes y carece de 35 archivos actuales. El informe de 33 páginas todavía habla de 450 registros, sesiones en memoria y reconciliación pendiente. Faltan el segundo integrante, su código, docente y sección.

**Consecuencia:** El docente podría evaluar y ejecutar una versión distinta de la demostrada. Los documentos no acreditan las funciones nuevas.

**Corrección propuesta:** Preparar un corte coherente de código, datos, diagramas, informe, presentación y evidencia. Actualizar generadores y empaquetado, no solo los archivos finales. Completar datos académicos con información real.

**Aceptación:** El ZIP se genera en una carpeta nueva, tiene manifiesto verificable y coincide con la versión presentada; cada requisito del PDF tiene una evidencia vigente.


### H05 · P1 · La verificación completa está en rojo y depende de la muestra viva

**Área:** Pruebas. **Ubicación:** [tests_web/test_reports.py](<C:/Users/Jesus/OneDrive/Desktop/BD2 - PROJECT/tests_web/test_reports.py:69>).

**Evidencia:** Ejecución actual: 48/53 pruebas web aprobadas y 10/11 de escritorio. Fallan cinco aserciones web y una de escritorio por supuestos del conjunto de 30 registros y de solo dos páginas. La suite crea y limpia filas en las bases de demostración; quedan eventos de auditoría de las pruebas.

**Consecuencia:** No existe una señal fiable de regresión al cambiar el volumen. La demostración y las pruebas comparten estado e historial.

**Corrección propuesta:** Ejecutar integración contra esquemas/bases de prueba aislados con fixtures controlados. Probar paginación para varios volúmenes y evitar cambiar simplemente los números esperados de 30 a 60. Unificar el comando de pruebas Python y navegador.

**Aceptación:** Todas las pruebas pasan en un entorno limpio y también tras ampliar la muestra; ejecutar la suite no cambia datos, secuencias ni auditoría del entorno de demostración.


### H06 · P1 · El escritorio escribe en las mismas bases sin las garantías web

**Área:** Auditoría. **Ubicación:** [app/service.py](<C:/Users/Jesus/OneDrive/Desktop/BD2 - PROJECT/app/service.py:191>).

**Evidencia:** Service.save y Service.delete realizan escrituras directas sin auditoría web, identidad personal ni precondición de versión. La web protege sus propias escrituras; los 13 archivos originales de escritorio siguen intactos. test_external_desktop_style_writes_invalidate_web_version verifica que una escritura externa invalida la versión web, pero no impide que el escritorio sobrescriba un cambio web.

**Consecuencia:** No puede afirmarse trazabilidad completa ni protección uniforme frente a sobrescrituras mientras ambas interfaces sean escritoras sobre el mismo origen.

**Corrección propuesta:** Conservar el escritorio como comparación en lectura o en una copia de datos; si debe operar sobre el origen, hacer que use la misma API o incorporar controles equivalentes de forma explícita.

**Aceptación:** Todas las vías autorizadas de escritura atribuyen un actor y rechazan versiones obsoletas, o la versión antigua queda aislada de la base operativa.


### H13 · P1 · El nombre accesible no coincide con el texto visible de varios controles

**Área:** Accesibilidad. **Ubicación:** [web/src/Sidebar.tsx](<C:/Users/Jesus/OneDrive/Desktop/BD2 - PROJECT/web/src/Sidebar.tsx:27>).

**Evidencia:** axe-core 4.14 detectó label-content-name-mismatch en el botón de cuenta: se ve Operador y su nombre accesible es Mi cuenta. También marcó tres botones de inventario del dashboard con texto y orden distintos. Se revisaron ocho estados; los resultados incomplete se mantienen como pendientes, no como infracciones confirmadas.

**Consecuencia:** El control por voz y el anuncio del lector pueden no corresponder a lo que se ve. El botón de cuenta incumple la expectativa de Label in Name, WCAG 2.5.3.

**Corrección propuesta:** Incluir el texto visible en el nombre accesible, preferiblemente en el mismo orden. Revisar manualmente los tres casos de inventario y los resultados incompletos de contraste, foco y ARIA.

**Aceptación:** No quedan discrepancias verificadas en esos controles y se completa una prueba de teclado y lector de pantalla. Un escaneo automático limpio no se presenta como certificación WCAG.

Criterio aplicable: [W3C, WCAG 2.5.3 Label in Name, nivel A](https://www.w3.org/WAI/WCAG22/Understanding/label-in-name.html). No se convierte un resultado automatizado incompleto en una infracción confirmada.


### H07 · P2 · El límite de intentos puede reiniciarse y falta registrar los fallos

**Área:** Seguridad. **Ubicación:** [web_api/identity.py](<C:/Users/Jesus/OneDrive/Desktop/BD2 - PROJECT/web_api/identity.py:96>).

**Evidencia:** El contador se identifica solo por host y cualquier acceso correcto lo elimina. En SQLite aislado se realizaron 12 accesos fallidos intercalados con accesos válidos de otra cuenta desde el mismo host: todos devolvieron 401, ninguno 429. Los fallos no generaron auth_events. En loopback todos los usuarios comparten además la misma IP.

**Consecuencia:** Una cuenta válida permite evitar el límite al probar otra cuenta; los intentos de una persona también pueden bloquear a otras. El historial de seguridad no permite atribuir los fallos.

**Corrección propuesta:** Combinar límites por cuenta y origen, sin reiniciar el contador ajeno, y registrar fallos y bloqueos sin almacenar contraseñas. Aplicar retrasos acotados y comprobar abuso concurrente.

**Aceptación:** El acceso correcto de A no reinicia los fallos de B. Hay evidencia persistente de fallos y bloqueos y no se bloquea indiscriminadamente a todos los usuarios locales.

La recomendación de limitar intentos asociados a la cuenta se apoya en [OWASP Authentication Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Authentication_Cheat_Sheet.html). La evasión descrita se reprodujo únicamente en un almacén de prueba aislado.


### H08 · P2 · La identidad personal existe, pero su adopción está pendiente

**Área:** Seguridad. **Ubicación:** [OPERACION_WEB.md](<C:/Users/Jesus/OneDrive/Desktop/BD2 - PROJECT/OPERACION_WEB.md:5>).

**Evidencia:** Oracle contiene tres cuentas activas: operador, consulta y jesus.cordova. La cuenta personal todavía tiene must_change=true; las cuentas compartidas siguen habilitadas. No se cambió ninguna contraseña ni se desactivó una cuenta durante la revisión.

**Consecuencia:** Mientras se utilice operador, el historial identifica una cuenta compartida y no a la persona responsable.

**Corrección propuesta:** Completar el primer acceso personal, crear una cuenta para el otro integrante cuando se confirme y reservar o desactivar las cuentas de demostración según el uso acordado.

**Aceptación:** Una operación de cada integrante queda atribuida a su usuario individual y el equipo sabe qué acceso usar durante la exposición.


### H09 · P2 · El selector de contratos oculta resultados válidos

**Área:** UX. **Ubicación:** [web/src/ReferenceSelect.tsx](<C:/Users/Jesus/OneDrive/Desktop/BD2 - PROJECT/web/src/ReferenceSelect.tsx:26>).

**Evidencia:** En Nuevo pago, buscar María devuelve cuatro contratos desde /api/choices/CONTRATO. La interfaz muestra No encontramos coincidencias porque vuelve a filtrar solo por código e ID, que no contienen el nombre del cliente. Confirmado en Chrome y en interfaz.json.

**Consecuencia:** Una búsqueda ofrecida por el formulario falla aunque existan coincidencias. El usuario debe conocer el código del contrato para continuar.

**Corrección propuesta:** Evitar el segundo filtro incompatible o devolver información de búsqueda coherente; enriquecer la etiqueta del contrato con cliente y línea. Informar si solo se muestran los primeros 50 resultados.

**Aceptación:** Buscar por cliente, documento y código muestra los mismos contratos que devuelve el servidor, con selección por teclado y sin resultados falsamente vacíos.


### H10 · P2 · Las fichas pierden las etiquetas de los registros relacionados

**Área:** UX. **Ubicación:** [web/src/App.tsx](<C:/Users/Jesus/OneDrive/Desktop/BD2 - PROJECT/web/src/App.tsx:35>).

**Evidencia:** La ficha de contrato muestra Cliente: 1 y Plan: 1. El listado dispone de references para resolver nombres, pero RecordDetails no recibe ni consulta ese mapa. Captura ficha-contrato.png.

**Consecuencia:** El operador debe cerrar la ficha y consultar otros módulos para entender a quién pertenece el contrato y qué servicio tiene.

**Corrección propuesta:** Reutilizar la resolución de referencias en fichas y enlaces directos. Mantener el ID como dato secundario y mostrar nombre, documento o código de negocio como principal.

**Aceptación:** La ficha abierta desde la tabla y desde un enlace directo identifica cliente, plan y recursos sin exigir memorizar IDs.


### H11 · P2 · Los campos anidados no reciben la misma validación y asociación de errores

**Área:** Formularios. **Ubicación:** [web/src/forms.tsx](<C:/Users/Jesus/OneDrive/Desktop/BD2 - PROJECT/web/src/forms.tsx:41>).

**Evidencia:** ArrayEditor no recibe los IDs, aria-describedby ni los errores construidos por Fields. Se observaron cuatro label[for] sin destino en el formulario de incidencias. Los campos internos tienen required, pero el formulario usa noValidate y la función validate no recorre los objetos de los arrays.

**Consecuencia:** Una intervención incompleta puede llegar hasta el rechazo del validador MongoDB con un mensaje general; el usuario no obtiene el mismo foco y error por campo que en los datos simples. Esto no implica que todos los inputs carezcan de nombre: varios tienen etiquetas envolventes válidas.

**Corrección propuesta:** Validar rutas anidadas por elemento y devolver errores como acciones.0.autor. Usar agrupaciones semánticas, IDs únicos y asociación de ayuda/error para cada control.

**Aceptación:** Una intervención o evidencia incompleta marca el campo preciso antes de guardar; el servidor devuelve el mismo detalle si se omite el cliente web.


### H12 · P2 · Las descargas manejan de forma distinta una sesión vencida

**Área:** UX. **Ubicación:** [web/src/Reports.tsx](<C:/Users/Jesus/OneDrive/Desktop/BD2 - PROJECT/web/src/Reports.tsx:23>).

**Evidencia:** Al simular una respuesta 401 únicamente para Descargar CSV, la página permanece en reportes y ofrece Reintentar. La descarga usa fetch directo; api.ts sí emite telecom:expired para los demás endpoints. Reproducción aislada del navegador: interfaz.json.

**Consecuencia:** El usuario recibe la orden de iniciar sesión sin llegar al login y puede repetir una descarga que seguirá fallando.

**Corrección propuesta:** Centralizar respuestas autenticadas de JSON y archivos, incluyendo 401, abortos y errores de descarga. Indicar cómo recuperar el trabajo al volver a ingresar.

**Aceptación:** CSV y PDF redirigen al acceso cuando vence la sesión, sin bucles de reintento ni falsas descargas exitosas.


### H14 · P2 · El esquema admite Decimal128, pero la API no lo serializa

**Área:** Integridad. **Ubicación:** [web_api/changes.py](<C:/Users/Jesus/OneDrive/Desktop/BD2 - PROJECT/web_api/changes.py:46>).

**Evidencia:** El validador de consumo permite BSON decimal. Con un documento sintético en memoria que usa Decimal128('1.25'), version lanza TypeError y jsonable_encoder(safe(...)) lanza ValueError. No se insertó este caso en la base operativa. Evidencia: bson_decimal.json.

**Consecuencia:** Datos válidos importados por consola o por otro productor pueden romper el listado y el cálculo de versiones. Las muestras actuales usan tipos que sí funcionan.

**Corrección propuesta:** Dar soporte explícito y consistente a Decimal128 en versión, auditoría, API y reportes; definir cómo preservar la precisión. Alternativamente restringir el esquema con una migración documentada si ese tipo no se admite.

**Aceptación:** Todo tipo numérico admitido por el esquema puede leerse, editarse y exportarse sin excepciones ni pérdidas de precisión inadvertidas.


### H15 · P2 · La instalación depende de un entorno externo ya preparado

**Área:** Operación. **Ubicación:** [scripts/Entorno.ps1](<C:/Users/Jesus/OneDrive/Desktop/BD2 - PROJECT/scripts/Entorno.ps1:3>).

**Evidencia:** Los lanzadores requieren BD2-Tools, credentials.xml y entornos virtuales fuera del proyecto. Iniciar-Entorno usa una ruta concreta de MongoDB 8.3; la exportación PDF usa fuentes C:/Windows/Fonts. Hay documentación de la instalación existente, pero no se acreditó una reconstrucción desde cero en otro equipo.

**Consecuencia:** Copiar el ZIP no basta para ejecutar la aplicación en el equipo de exposición o recuperarla tras perder este perfil de Windows.

**Corrección propuesta:** Definir una instalación soportada, documentar y automatizar sus prerrequisitos, parametrizar rutas y preparar secretos nuevos por equipo. Ensayar el paquete en un entorno limpio.

**Aceptación:** Una segunda máquina puede instalar, restaurar y ejecutar la versión entregada siguiendo exclusivamente la guía y los artefactos distribuidos.


### H16 · P2 · Faltan señales de disponibilidad y recuperación del proceso

**Área:** Operación. **Ubicación:** [web_api/server.py](<C:/Users/Jesus/OneDrive/Desktop/BD2 - PROJECT/web_api/server.py:306>).

**Evidencia:** /api/health devuelve siempre running sin consultar motores ni identidades; Abrir-Web interpreta ese resultado como aplicación lista. El trabajo periódico descarta excepciones externas con except Exception: pass. Los lanzadores abren un proceso oculto, sin supervisor de reinicio. auth_runs y auth_events crecen sin política de depuración en el código revisado.

**Consecuencia:** Un proceso vivo puede ocultar bases caídas o revisiones que dejaron de persistir. El diagnóstico y la recuperación requieren intervención manual.

**Corrección propuesta:** Separar liveness y readiness, registrar errores con correlación y último éxito de consistencia, agregar supervisión adecuada al entorno y definir retención para sesiones, revisiones y eventos.

**Aceptación:** Una caída simulada en un entorno aislado aparece como degradación y permite identificar la causa; la recuperación se verifica y los datos operativos tienen una política de conservación.


### H17 · P2 · La medición existente no acredita la carga de trabajo completa

**Área:** Rendimiento. **Ubicación:** [scripts/medir_rendimiento.py](<C:/Users/Jesus/OneDrive/Desktop/BD2 - PROJECT/scripts/medir_rendimiento.py:25>).

**Evidencia:** La medición del 4 de noviembre cubre dos consultas, 1/5/10 usuarios, con ráfagas de segundos. Los 10 000 registros se probaron con TestClient en proceso, no con HTTP real. No hay evidencia equivalente para escrituras, reportes, búsquedas de referencias o carga sostenida. Store.db serializa accesos con RLock y las escrituras usan una fila mutex global.

**Consecuencia:** Los buenos tiempos registrados no permiten concluir capacidad multiusuario general. Las rutas de búsqueda, agregación y autenticación pueden tener costes distintos.

**Corrección propuesta:** Medir escenarios representativos mediante HTTP y datos aislados, incluyendo login, escrituras y consultas combinadas. Inspeccionar planes de consulta y bloqueos antes de añadir índices o cambiar arquitectura.

**Aceptación:** Resultados reproducibles con volumen, duración, p50/p95/p99, errores y consumo de recursos; objetivos definidos por operación. Evitar comparar directamente transportes diferentes.


### H18 · P2 · La estructura dificulta cambios y revisiones seguras

**Área:** Mantenimiento. **Ubicación:** [web_api/server.py](<C:/Users/Jesus/OneDrive/Desktop/BD2 - PROJECT/web_api/server.py:43>).

**Evidencia:** server.py reúne servicio, consultas, modelos de entrada, identidad, middleware y rutas. App.tsx conserva listado, ficha, eliminación y estructura global. Muchos bloques completos están comprimidos en una sola línea; index.css mantiene reglas antiguas de sidebar además de las actuales. TypeScript strict está activado, pero package.json no define lint ni test.

**Consecuencia:** Es fácil introducir diferencias entre pantallas y vías de escritura; revisar cambios pequeños exige leer bloques extensos y se duplican comportamientos como el tratamiento de 401.

**Corrección propuesta:** Aplicar formato consistente y controles automáticos; separar rutas, casos de uso y acceso a datos por responsabilidad. Extraer componentes y depurar reglas CSS comprobando visualmente cada paso.

**Aceptación:** Cambios acotados tienen diffs legibles, un comando de validación uniforme y pruebas de las invariantes compartidas sin duplicar reglas de negocio.


### H19 · P2 · Esta copia de trabajo no tiene historial Git

**Área:** Mantenimiento. **Ubicación:** [.gitignore](<C:/Users/Jesus/OneDrive/Desktop/BD2 - PROJECT/.gitignore:1>).

**Evidencia:** git status en la raíz devuelve que no es un repositorio; no existe .git en esta copia, aunque sí .gitignore. Las carpetas de copia y los hashes son útiles, pero no registran una secuencia de cambios de código. No se infiere si existen copias o repositorios en otros lugares.

**Consecuencia:** Cuesta recuperar un cambio concreto, comparar versiones y vincular código, pruebas y entregables a un mismo corte.

**Corrección propuesta:** Versionar el proyecto con exclusiones revisadas y mantener una copia independiente. Etiquetar los cortes académicos y conservar la evidencia correspondiente a cada uno.

**Aceptación:** La versión entregada se identifica mediante una revisión concreta y se puede volver a ella sin depender de nombres de carpetas o de OneDrive.


### H20 · P2 · La confirmación de eliminación promete una conservación más amplia que la real

**Área:** UX. **Ubicación:** [web/src/App.tsx](<C:/Users/Jesus/OneDrive/Desktop/BD2 - PROJECT/web/src/App.tsx:80>).

**Evidencia:** El modal dice que si hay historial asociado el sistema conservará el registro. La implementación bloquea dependencias concretas, pero permite borrar un registro que ya tiene eventos de auditoría; su historial de cambios permanece. La suite lo comprueba expresamente.

**Consecuencia:** El operador puede interpretar que tener historial de cambios impide el borrado, cuando no es así.

**Corrección propuesta:** Precisar la diferencia entre registro y auditoría: identificar el elemento que se elimina y explicar que las dependencias pueden bloquear la operación y que el historial de cambios se conserva.

**Aceptación:** El texto coincide con el resultado para un registro con auditoría y sin dependencias, y para otro con dependencias que impiden eliminarlo.


### H21 · P2 · El coste del hash de contraseñas necesita actualización y versionado

**Área:** Seguridad. **Ubicación:** [web_api/identity.py](<C:/Users/Jesus/OneDrive/Desktop/BD2 - PROJECT/web_api/identity.py:30>).

**Evidencia:** digest usa scrypt N=16384, r=8, p=1. OWASP publica como alternativa con N=16384 y r=8 un p=5. auth_users almacena sal y hash, pero no un identificador del algoritmo ni sus parámetros por usuario.

**Consecuencia:** El coste actual es menor que las configuraciones mínimas publicadas consultadas. Cambiar las constantes directamente impediría verificar hashes anteriores. No se ha demostrado recuperación de ninguna contraseña.

**Corrección propuesta:** Elegir parámetros mediante mediciones o adoptar Argon2id; almacenar algoritmo y parámetros y migrar progresivamente al autenticar. Mantener sal individual y comparación de tiempo constante.

**Aceptación:** Los hashes nuevos usan una configuración documentada; los existentes se verifican y migran sin cerrar el acceso a todas las cuentas ni degradar excesivamente el login.

Referencia de configuración: [OWASP Password Storage Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Password_Storage_Cheat_Sheet.html), consultada durante la revisión. Una configuración inferior no demuestra que una contraseña haya sido descubierta.

## Revisión frente al PDF del curso

El documento pide una plataforma del contexto elegido, investigación, justificación de motores, modelos, implementación, seguridad y CRUD, exportaciones y exposición. No exige desplegar en internet ni una arquitectura de microservicios. La preparación para operación profesional se evalúa por separado de los requisitos académicos.

- **Contexto y justificación de motores — 3 puntos:** existen investigación y explicación en el informe. Hay que revisar su correspondencia con el diseño vigente, conservar las fuentes y comprobar que mapas e imágenes entregados tengan referencia y relación con el contexto. Esta revisión no verificó individualmente la autenticidad de todas las fuentes bibliográficas del informe.
- **Modelos relacional/documental, claves, restricciones, índices y seguridad — 4 puntos:** existen modelos y scripts. Debe actualizarse la representación de identidades, auditoría y relaciones entre motores. Las restricciones de documentos y los tipos admitidos tienen que coincidir con los soportados por la API; H14 demuestra una diferencia concreta. No basta con que el diagrama sea visualmente correcto.
- **Implementación, mínimo de 30 registros por entidad y exportaciones — 4 puntos:** la muestra actual de 60 por entidad supera el mínimo para las 15 entidades de negocio. El respaldo histórico contiene 30 por entidad y acredita un corte anterior, pero no representa los 900 registros actuales. Se necesita una exportación final consistente con la demostración y evidencia de su recuperación.
- **CRUD y seguridad — 5 puntos:** están implementados y hay pruebas de permisos, transacciones, auditoría y concurrencia. Deben cerrarse H01/H02/H06 y actualizar las capturas y evidencias. Conviene demostrar tanto una operación válida como un rechazo por permisos, conflicto de versión y dependencia.
- **Interfaz — 2 puntos:** existen escritorio y web. La web puede ser la interfaz principal de exposición y el escritorio mantenerse para comparación con datos aislados o en lectura. No hace falta seguir ampliando ambas interfaces al mismo ritmo.
- **Seguimiento en clase — 2 puntos:** no se puede certificar desde el código. Requiere la evidencia o evaluación del docente.
- **Entrega y exposición:** el PDF incluye modelos, scripts de creación/configuración/CRUD, exportaciones, informe, presentación y aplicación cuando se desarrolla; señala exposición en la semana 15. Los materiales existen, pero el conjunto final no está sincronizado. La portada identifica a Jesús Cordova Cornejo, código 202212095; el otro integrante, su código, docente y sección siguen pendientes y no deben inventarse.

**Conclusión académica:** el volumen de datos es suficiente y la funcionalidad cubre gran parte del objetivo. El riesgo de entrega es la falta de correspondencia entre lo que se muestra, lo que se explica y lo que se entrega. No es posible asignar una nota del curso a partir de esta revisión.

## Evaluación de la interfaz

La apariencia es consistente y la organización general es comprensible. Los fallos más relevantes de UI/UX afectan al significado de los datos y a la finalización de tareas: referencias que desaparecen al buscar, fichas con IDs, validación desigual en listas de objetos y descarga con sesión caducada. El trabajo prioritario es corregir esos recorridos antes de otra renovación visual.

Valoración orientativa de cinco dimensiones, de 0 a 4, basada en lo inspeccionado: **11/20, aceptable con trabajo significativo pendiente**. Es una rúbrica de esta revisión de interfaz, no una certificación ni una nota del proyecto:

- **Accesibilidad: 2/4.** Hay controles y diálogos semánticos, pero nombres accesibles incorrectos y asociaciones de campos por completar. Faltan pruebas manuales con lector de pantalla.
- **Rendimiento de interfaz: 2/4, provisional.** La compilación y los recorridos funcionan; no se hizo perfilado de interacción ni medición de experiencia de carga. La nota refleja evidencia parcial, no una lentitud demostrada.
- **Sistema visual: 2/4.** Hay tokens semánticos y estilos especializados, pero se mezclan con colores y reglas duplicadas en hojas antiguas. No se exige agregar un tema oscuro para aprobar el proyecto.
- **Adaptación de pantalla: 3/4.** Los anchos inspeccionados mantienen su estructura y tablas desplazables. No se verificaron todos los tamaños, gestos físicos ni ampliación al 200 %.
- **Coherencia de implementación: 2/4.** La identidad visual es consistente; los errores de referencias, mensajes de eliminación y sesión muestran diferencias funcionales entre componentes.

No se enumeran como fallos confirmados los avisos incompletos de axe ni se deduce compatibilidad táctil a partir de una captura móvil. Las pruebas automáticas deben complementarse con teclado, lector de pantalla y revisión de foco, contraste y errores.

## Patrones que explican varios hallazgos

**Las reglas dependen demasiado de la vía de entrada.** Web, escritorio, MongoDB y formularios no siempre comparten el mismo contrato. Eso explica tanto la auditoría incompleta por escrituras externas como los tipos BSON admitidos pero no serializables. Las invariantes deben residir en un servicio común y apoyarse en restricciones de cada motor cuando sea posible.

**Se actualiza la aplicación con más frecuencia que la evidencia.** Los datos se duplicaron y se agregaron identidades, pero pruebas, respaldo e informe conservaron supuestos anteriores. Cada corte necesita un manifiesto que vincule código, esquema, muestra, pruebas y documentación.

**Los buenos resultados locales tienen un alcance concreto.** Cero referencias huérfanas no significa atomicidad distribuida; cero vulnerabilidades npm reportadas no significa seguridad total; una restauración antigua no acredita la recuperación de la versión actual; unos segundos de consultas no representan una jornada multiusuario.

## Orden recomendado de trabajo

1. **Asegurar los datos y las reglas.** Corregir H01/H02/H14 y definir el uso seguro de la versión de escritorio H06. Añadir pruebas de regresión que reproduzcan esos casos y comprueben la conservación de datos y el rechazo de versiones obsoletas.
2. **Hacer fiable la verificación.** Aislar fixtures y bases de pruebas, resolver H05 y reunir un comando de comprobación. No sustituir todas las constantes 30 por 60: probar varios tamaños, páginas y ausencia de resultados.
3. **Cerrar identidad y tareas de interfaz.** Activar el uso personal de cuentas; corregir el contador, su registro y la migración del coste de hash. Resolver búsquedas, referencias, errores anidados, caducidad de descargas, nombres accesibles y texto de eliminación. El acabado visual debe ser el último paso de esta fase.
4. **Preparar un corte recuperable y entregable.** Actualizar exportación, prueba de recuperación y paquete académico. Mantener separadas la copia operativa privada y la entrega sin secretos. Completar la portada y verificar el conjunto en otro entorno.
5. **Consolidar mantenimiento y capacidad.** Introducir historial versionado, formato y validación automática, separación gradual de responsabilidades, señales de disponibilidad, supervisión y retención. Medir carga representativa sobre datos aislados y fijar objetivos antes de optimizar.

Criterios para declarar listo el siguiente corte: las 64 pruebas actuales pasan en un entorno aislado; los defectos reproducidos tienen pruebas de regresión; todas las vías autorizadas de escritura respetan auditoría y versión; la exportación final se restaura y coincide con su manifiesto; la aplicación, el informe y la presentación describen ese mismo corte; los recorridos principales y la accesibilidad señalada se verifican de nuevo.

## Límites y efectos de esta revisión

No se realizó pentesting externo, recuperación desde cero en una máquina nueva, carga sostenida, prueba de todos los navegadores ni auditoría completa WCAG. No se repitió la restauración nativa: se verificaron la integridad de los archivos y el certificado histórico del 4 de noviembre. Las mediciones de rendimiento citadas son históricas: dos consultas, ráfagas breves y hasta 10 usuarios; la variante de 10 000 registros usa TestClient y no debe compararse directamente con HTTP.

Las pruebas de autenticación abusiva usaron SQLite aislado. La incompatibilidad Decimal128 se reprodujo en memoria. La respuesta 401 de una descarga se simuló en el navegador. Las reproducciones de reglas y preservación de campos usaron registros temporales en los motores locales y se limpiaron. El control final confirma 900 registros de negocio y los mismos hashes de contenido que la instantánea tomada durante la revisión, después de la suite web. Las pruebas sí generan auditoría, eventos de sesión y avances de secuencias; no se borró ese historial para ocultar su ejecución.

No se modificó el código fuente de la aplicación para corregir hallazgos. Se reconstruyeron los archivos compilados del frontend y se añadieron los instrumentos, evidencias y este informe de revisión. La cuenta personal no se activó mediante un cambio de contraseña ni se deshabilitaron cuentas compartidas.

## Evidencia reproducible
- Registro estructurado de los 21 hallazgos: [hallazgos.json](<C:/Users/Jesus/OneDrive/Desktop/BD2 - PROJECT/evidencias/revision_20261107/hallazgos.json>).
- Ejecución de 53 pruebas web y los cinco fallos: [pruebas_web.log](<C:/Users/Jesus/OneDrive/Desktop/BD2 - PROJECT/evidencias/revision_20261107/pruebas_web.log>).
- Ejecución de 11 pruebas de escritorio y el fallo de paginación: [pruebas_escritorio.log](<C:/Users/Jesus/OneDrive/Desktop/BD2 - PROJECT/evidencias/revision_20261107/pruebas_escritorio.log>).
- Conteos, consistencia, usuarios, hashes, respaldo, divergencia de entrega y prueba de límite de acceso: [datos_revision.json](<C:/Users/Jesus/OneDrive/Desktop/BD2 - PROJECT/evidencias/revision_20261107/datos_revision.json>).
- Reproducciones de contrato/línea y pérdida de campo adicional: [reglas.json](<C:/Users/Jesus/OneDrive/Desktop/BD2 - PROJECT/evidencias/revision_20261107/reglas.json>).
- Incompatibilidad de Decimal128 en memoria: [bson_decimal.json](<C:/Users/Jesus/OneDrive/Desktop/BD2 - PROJECT/evidencias/revision_20261107/bson_decimal.json>).
- Recorridos y reproducciones de búsqueda, ficha y descarga: [interfaz.json](<C:/Users/Jesus/OneDrive/Desktop/BD2 - PROJECT/evidencias/revision_20261107/interfaz.json>).
- Resultados completos de axe, incluidos los incompletos: [accesibilidad.json](<C:/Users/Jesus/OneDrive/Desktop/BD2 - PROJECT/evidencias/revision_20261107/accesibilidad.json>).
- Detector de patrones de implementación: [detector.json](<C:/Users/Jesus/OneDrive/Desktop/BD2 - PROJECT/evidencias/revision_20261107/detector.json>).
- Resultado de dependencias JavaScript en la fecha de revisión: [npm_audit.json](<C:/Users/Jesus/OneDrive/Desktop/BD2 - PROJECT/evidencias/revision_20261107/npm_audit.json>).
- Conteos y comparación final de hashes de negocio: [cierre.json](<C:/Users/Jesus/OneDrive/Desktop/BD2 - PROJECT/evidencias/revision_20261107/cierre.json>).
- Texto del informe académico inspeccionado: [informe_extraido.txt](<C:/Users/Jesus/OneDrive/Desktop/BD2 - PROJECT/evidencias/revision_20261107/informe_extraido.txt>).
- Captura de búsqueda válida que muestra cero resultados: [busqueda-contrato-sin-resultados.png](<C:/Users/Jesus/OneDrive/Desktop/BD2 - PROJECT/evidencias/revision_20261107/busqueda-contrato-sin-resultados.png>).
- Captura de ficha con referencias numéricas: [ficha-contrato.png](<C:/Users/Jesus/OneDrive/Desktop/BD2 - PROJECT/evidencias/revision_20261107/ficha-contrato.png>).
- Reportes en escritorio: [reportes-escritorio.png](<C:/Users/Jesus/OneDrive/Desktop/BD2 - PROJECT/evidencias/revision_20261107/reportes-escritorio.png>).
- Reportes en ancho móvil emulado: [reportes-movil.png](<C:/Users/Jesus/OneDrive/Desktop/BD2 - PROJECT/evidencias/revision_20261107/reportes-movil.png>).

Enunciado de referencia: [DB2_proyecto_enunciado 26-2.pdf](<C:/Users/Jesus/Downloads/DB2_proyecto_enunciado 26-2.pdf>).
