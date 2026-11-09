"""Contenido académico vigente, apoyado en metadatos y resultados identificados."""

import json
import re

from docx.shared import Pt


def write(g):
    D, doc = g["D"], g["doc"]
    p, heading, page, table, image, shot = (
        g[n] for n in ("p", "heading", "page", "table", "image", "shot")
    )
    out = g["OUT"]
    evidence = D["rehearsal_evidence"]
    backup = D["backup"]["manifiesto"]
    performance = D["performance"]
    cells = [cell for volume in performance["volumes"] for cell in volume["cells"]]
    requests = sum(cell["requests"] for cell in cells)
    conflicts = sum(cell["expected_conflicts"] for cell in cells)
    unexpected = sum(cell["unexpected_errors"] for cell in cells)

    p("UNIVERSIDAD RICARDO PALMA")
    p("Facultad de Ingeniería")
    p("Escuela Profesional de Ingeniería Informática")
    p("")
    doc.add_paragraph("Plataforma de operaciones de telecomunicaciones", style="Title")
    doc.add_paragraph("Informe de implementación con Oracle y MongoDB", style="Subtitle")
    p("Base de Datos II 2026 2")
    p("Proyecto de laboratorio Tema e")
    p("")
    table(
        ["Integrante", "Código"],
        [
            ["Jesús Cordova Cornejo", "202212095"],
            ["Segundo integrante pendiente de confirmar", "Pendiente"],
        ],
        [12, 5.2],
        10,
    )
    p("Docente pendiente de confirmar")
    p("Sección pendiente de confirmar")
    p("Lima, 9 de noviembre de 2026")
    p(
        "Empresa ficticia y datos sintéticos. Completar los datos académicos pendientes con información real antes de presentar."
    )

    page("Resumen de la implementación")
    p(
        "Se implementó una plataforma académica que relaciona contratación, atención e infraestructura de una empresa de telecomunicaciones en Perú. Oracle conserva entidades comerciales y recursos con claves y restricciones. MongoDB conserva registros técnicos y documentos anidados. La interfaz web permite CRUD, consultas integradas, reportes, auditoría y control de acceso."
    )
    p(
        "La muestra operativa vigente contiene 60 registros en cada una de nueve tablas Oracle y seis colecciones MongoDB: 900 registros de negocio. Se añaden tres tablas auxiliares de geografía y auditoría, una colección de auditoría y siete tablas Oracle de identidades y operación. Estas últimas pertenecen a un esquema separado y no se distribuyen con sus verificadores de contraseña."
    )
    p(
        "Se verificó una exportación académica nativa de los 900 registros y su recuperación en destinos nuevos. El respaldo operativo privado incluye además identidades y configuración, está cifrado y también fue recuperado y comprobado. Las pruebas funcionales, el ensayo automatizado y las mediciones de carga tienen evidencia identificable; no acreditan asistencia a clases, exposición real ni instalación en otro equipo."
    )
    heading("Objetivo general", 2)
    p(
        "Diseñar, implementar y verificar una plataforma que combine integridad relacional y documentos técnicos anidados, con operaciones CRUD, seguridad diferenciada e interfaces que permitan demostrar los procesos del tema e."
    )
    heading("Alcance de la simulación", 2)
    p(
        "La plataforma administra registros de laboratorio. No provisiona una red móvil, realiza pagos bancarios, emite facturas tributarias, verifica identidades estatales ni mide cobertura física. Los precios, números, abonados y ubicaciones no representan contratos o infraestructura reales."
    )
    heading("Organización del informe", 2)
    p(
        "Las secciones siguientes desarrollan el contexto y la selección de motores; describen los modelos y diccionarios; explican seguridad, arquitectura y operación; y relacionan pruebas, rendimiento y recuperación con los entregables del enunciado. Los modelos se acompañan en PDF A3, SVG, PNG y Mermaid para permitir su lectura ampliada."
    )

    page("Correspondencia con el enunciado")
    p(
        "El tema e figura en la página 1 del PDF proporcionado. Las especificaciones y entregables se encuentran en las páginas 2 y 3; la página 4 solo contiene el encabezado institucional. El PDF solicita Oracle y MongoDB y admite el lenguaje de interfaz elegido por el grupo. No exige Tkinter ni fija nueve tablas o seis colecciones: esas son decisiones del diseño implementado."
    )
    table(
        ["Requisito y puntaje", "Producto y evidencia", "Alcance comprobado"],
        [
            [
                "Contexto 3 puntos",
                "Investigación citada, mapas de procesos y justificación de ambos motores",
                "Secciones de contexto y modelos",
            ],
            [
                "Bases de datos 4 puntos",
                "ER, documentos, campos, claves, condiciones, índices y seguridad",
                "Metadatos del esquema vigente y scripts",
            ],
            [
                "Implementación 4 puntos",
                "Oracle y MongoDB, muestras y archivos exportados",
                "60 por entidad de negocio y restauración nativa",
            ],
            [
                "Pruebas 5 puntos",
                "CRUD y configuración de seguridad en ambos motores",
                "Regresiones, ensayo y resultados fechados",
            ],
            [
                "Interfaz 2 puntos",
                "Aplicativo de uso con operaciones CRUD",
                "Web actual y escritorio de comparación aislado",
            ],
            [
                "Seguimiento 2 puntos",
                "Respuestas a consultas de avance durante las clases",
                "Registro real del equipo todavía por completar",
            ],
            [
                "Exposición semana 15",
                "Presentación y demostración de resultados",
                "Diapositivas y guion preparados; exposición real pendiente",
            ],
        ],
        [4.0, 8.2, 5.0],
    )
    p(
        "El mínimo de 30 se cumple con 60 registros por cada entidad de negocio. Los objetos auxiliares no se rellenan artificialmente: el catálogo tiene 1893 códigos, la clasificación vigente tiene 60 estaciones y los historiales contienen los eventos que realmente se generaron. El esquema de identidades tiene cuatro cuentas, no treinta personas inventadas. Esta distinción se explica al docente junto con la función de cada objeto."
    )
    p(
        "Las ponderaciones del enunciado suman 20 puntos, pero el informe no asigna una calificación. La evaluación, el seguimiento y la participación corresponden al equipo y al docente."
    )

    page("Contexto de las telecomunicaciones en Perú")
    p(
        "Una operadora debe relacionar quién contrata un servicio, las condiciones aceptadas, la línea que lo utiliza y la infraestructura que lo presta. Los pagos y solicitudes requieren información estable; el funcionamiento de la red produce registros temporales con detalles variables. La plataforma elegida conecta ambas perspectivas mediante identificadores y consultas de expediente."
    )
    p(
        "OSIPTEL informó que al cierre de 2025 había más de 43 millones de líneas móviles habilitadas y 38,2 millones que cursaron tráfico durante el último trimestre. Son indicadores distintos y corresponden a un periodo definido; no describen el tamaño ni la capacidad de este prototipo. La referencia fue publicada el 27 de febrero de 2026 y se utiliza como contexto, no como afirmación del total actual. [S1]"
    )
    image(
        "02_red",
        "Figura 1. Acceso móvil y alcance administrativo del prototipo. Esquema propio simplificado a partir de [S3].",
    )
    p(
        "La arquitectura NG RAN distingue funciones e interfaces de acceso. En este proyecto, estación, antena y equipo son recursos de inventario; no implementan nodos, protocolos ni interfaces radio. El esquema conceptual permite ubicar las mediciones y conexiones sin confundir la simulación administrativa con una red desplegada. [S3]"
    )

    page("Procesos de la empresa")
    image(
        "01_contexto",
        "Figura 2. Contratación, servicio y atención con los datos asociados. Elaboración propia.",
    )
    heading("Contratación y pagos", 2)
    p(
        "El cliente se identifica mediante tipo y número de documento. El contrato referencia un plan y conserva el precio pactado, de modo que cambiar el catálogo no modifica acuerdos anteriores. Cada contrato admite como máximo una línea en esta implementación. Los pagos se relacionan con el contrato y tienen un número de operación único; no se modela una pasarela bancaria."
    )
    heading("Infraestructura y atención", 2)
    p(
        "Las antenas y equipos pertenecen a estaciones base. La actividad de una línea genera consumos y conexiones; las mediciones describen señal y los eventos registran incidentes de red. Una solicitud pertenece a una línea y puede complementarse con un reporte documental que contiene diagnóstico, acciones y referencias de evidencia. Los fallos de antena identifican el recurso afectado."
    )
    p(
        "Checa tu señal permite consultar cobertura declarada por ubicación, operador y tecnología. La información de cobertura y una medición de desempeño describen aspectos diferentes; por eso el diseño separa ubicación de infraestructura y métricas de señal. Las coordenadas y mediciones del proyecto son ficticias y no sustituyen datos de supervisión. [S2]"
    )

    page("Asignación de información a cada motor")
    p(
        "Oracle concentra datos con identidad estable, dependencias y reglas monetarias o temporales. Las PK, FK, UNIQUE y CHECK permiten que el motor rechace violaciones aun cuando una escritura provenga de una herramienta diferente de la interfaz. [S4]"
    )
    p(
        "MongoDB concentra registros técnicos con contextos variables y conjuntos acotados de subdocumentos. Diagnóstico, acciones y evidencias se consultan como parte del mismo reporte; las identidades de líneas y recursos permanecen en Oracle y se referencian por identificador. El modelo flexible sigue utilizando validación de tipos e índices. [S5, S6]"
    )
    table(
        ["Información", "Destino", "Justificación aplicada"],
        [
            [
                "Clientes, planes y contratos",
                "Oracle",
                "Unicidad, dependencias y precio histórico",
            ],
            [
                "Líneas, pagos y atención",
                "Oracle",
                "Importes, estados y relaciones declarativas",
            ],
            [
                "Estaciones, antenas y equipos",
                "Oracle",
                "Inventario relacionado por FK",
            ],
            [
                "Consumos, señal y conexiones",
                "MongoDB",
                "Registros por fecha y métricas agrupadas",
            ],
            [
                "Eventos, fallos y logs",
                "MongoDB",
                "Contexto técnico de estructura variable",
            ],
            [
                "Reportes de incidencias",
                "MongoDB",
                "Diagnóstico con acciones y evidencias embebidas",
            ],
        ],
        [5.3, 2.4, 9.5],
    )
    p(
        "Esta distribución no demuestra que un motor sea más rápido que el otro. No se hizo una comparación equivalente entre productos ni se configuró particionamiento o una colección time series. Las referencias entre motores son lógicas y no constituyen FK distribuidas."
    )

    page("Modelo relacional y reglas de negocio")
    p(
        "El modelo principal contiene nueve tablas de negocio. Geografía y auditoría agregan tres tablas en TELECOM_OWNER. El esquema TELECOM_AUTH_OWNER agrega siete tablas de identidad y operación. Los propietarios y las conexiones de aplicación están separados. Los diccionarios siguientes se obtienen de los metadatos del esquema exportado."
    )
    table(
        ["Relación", "Cardinalidad y regla"],
        [
            [
                "CLIENTE con CONTRATO",
                "Un cliente puede tener varios contratos; cada contrato pertenece a uno.",
            ],
            [
                "PLAN_SERVICIO con CONTRATO",
                "Un plan puede utilizarse en varios contratos. El contrato conserva su precio.",
            ],
            [
                "CONTRATO con LINEA",
                "Un contrato admite cero o una línea por UNIQUE. El alta web confirma ambos registros juntos.",
            ],
            [
                "CONTRATO con PAGO",
                "Un contrato puede tener varios pagos; cada pago pertenece a uno.",
            ],
            [
                "LINEA con SOLICITUD_ATENCION",
                "Una línea puede tener varias solicitudes.",
            ],
            [
                "ESTACION_BASE con ANTENA y EQUIPO",
                "Una estación puede tener varios recursos; cada recurso pertenece a una estación.",
            ],
        ],
        [5.7, 11.5],
    )
    p(
        "Las reglas de estado se aplican también al alta, edición, reasignación y borrado. Las transacciones web protegen contrato con línea y el registro con su auditoría. Un pago o un recurso no puede apuntar a un padre inexistente. Las pruebas de concurrencia comprueban que una decisión no se tome solo con una lectura anterior al bloqueo."
    )
    p(
        "La semilla inicial utiliza identificadores del 1 al 30 y las copias usan identificadores nuevos. No se presupone una numeración continua hasta 60. Las columnas identity generan las altas y su avance se comprueba después de restaurar. Las fechas técnicas se almacenan como instantes UTC y se muestran en Lima; las fechas civiles no se desplazan como instantes. Los formatos de DNI, RUC y teléfono no verifican identidad ni asignación real."
    )

    for name in D["oracle_meta"]["tablas"]:
        page("Diccionario de " + name.lower().replace("_", " "))
        columns = [r for r in D["oracle_meta"]["columnas"] if r[0] == name]
        rules = [r for r in D["oracle_meta"]["restricciones"] if r[0] == name]
        rows = []
        for (
            _,
            col,
            kind,
            length,
            precision,
            scale,
            nullable,
            charused,
            charlen,
            identity,
        ) in columns:
            if kind == "VARCHAR2":
                kind += f"({charlen})"
            elif kind == "NUMBER" and precision:
                kind += f"({precision}" + (f",{scale}" if scale else "") + ")"
            flags = []
            for rule in rules:
                if col in rule[3]:
                    if rule[1] in ("P", "U"):
                        flags.append(
                            "PK" if rule[1] == "P" else "UQ compuesto" if len(rule[3]) > 1 else "UQ"
                        )
                    if rule[1] == "R":
                        flags.append("FK " + rule[4] + "." + ", ".join(rule[5]))
            if identity == "YES":
                flags.append("Identity")
            rows.append(
                [
                    col.lower(),
                    kind,
                    "Sí" if nullable == "N" else "No",
                    ", ".join(flags) or "Ver reglas",
                ]
            )
        table(
            ["Campo", "Tipo Oracle", "Obligatorio", "Claves y relación"],
            rows,
            [4.6, 4.0, 2.1, 6.5],
        )
        heading("Restricciones e índices", 2)
        for rule in rules:
            condition = rule[2]
            if (
                rule[1] == "C"
                and condition
                and not re.fullmatch(r'"?\w+"?\s+IS\s+NOT\s+NULL', condition.strip(), re.I)
            ):
                p(condition)
        indexes = [i for i in D["oracle_meta"]["indices"] if i[0] == name]
        if name == "AUDITORIA_WEB":
            p(
                "Índices lógicos: (fecha DESC, id DESC); (entidad, registro, fecha DESC); (operacion) y PK única id. Los índices descendentes pueden usar columnas internas. El operador agrega y consulta eventos, pero no los edita ni elimina. No hay FK al registro auditado: su historial permanece tras borrarlo."
            )
        else:
            p(
                "Índices: "
                + "; ".join(
                    ", ".join(c[0] + (" DESC" if c[1] == "DESC" else "") for c in idx[4])
                    + (" único" if idx[1] == "UNIQUE" else "")
                    for idx in indexes
                )
                + "."
            )
        if name == "UBIGEO_PERU":
            p(
                "Catálogo local de 1893 códigos, con procedencia y hash registrados. Conserva ceros iniciales y es de solo lectura para el operador. No se presenta como una actualización administrativa permanente. [S10]"
            )
        if name == "ESTACION_UBIGEO":
            p(
                "La PK es también FK hacia la estación con ON DELETE CASCADE. La web confirma estación y clasificación dentro de la misma transacción. Las estaciones sin asociación se muestran como Sin clasificar."
            )

    page("Modelo documental e integración")
    p(
        "telecom_operaciones contiene seis colecciones de negocio y auditoria_web. Cada documento de negocio tiene _id ObjectId y version_esquema igual a 1. Esta versión de estructura es distinta de _version, la huella de contenido usada por la API para detectar ediciones obsoletas."
    )
    image(
        "04_documentos_resumen",
        "Figura 3. Colecciones de negocio y formas de agrupación. El modelo completo se acompaña en PDF A3 y SVG.",
    )
    p(
        "Métricas y ubicación agrupan componentes de una medición. Los arrays acciones y evidencias pertenecen al reporte. Las rutas de evidencia son referencias y no equivalen a almacenar o servir archivos binarios. Los campos contexto y detalle permiten extensiones técnicas; la aplicación conserva los campos que un formulario no edita."
    )
    p(
        "Las referencias a Oracle se verifican antes de escribir y se revisan periódicamente. La reparación exige permisos, justificación y la versión examinada. Puede reasignar referencias o retirar un documento tras confirmación. No crea una transacción distribuida ni garantiza la ausencia de inconsistencias ante escritores externos; las dos bases confirman sus transacciones por separado."
    )

    for name, spec in D["collections"].items():
        page("Diccionario de " + name.replace("_", " "))
        rows = [["_id", "objectId", "Sí", "Identidad del documento"]]
        for key, field in D["fields"][name].items():
            detail = field.get("spec", {})
            kind = detail.get("bsonType", field["kind"])
            if isinstance(kind, list):
                kind = "/".join(kind)
            rules = []
            if field.get("enum"):
                rules.append("Valores " + ", ".join(map(str, field["enum"])))
            for value, label in (("minimum", "Mínimo"), ("maximum", "Máximo")):
                if value in detail:
                    rules.append(f"{label} {detail[value]}")
            if key.startswith("id_"):
                rules.append("Referencia lógica a Oracle")
            if kind == "array":
                rules.append("Elementos " + str(detail.get("items", {}).get("bsonType", "")))
            rows.append(
                [
                    key,
                    kind,
                    "Sí" if field["required"] else "No",
                    "; ".join(rules) or "Ver validador completo",
                ]
            )
        table(
            ["Campo o ruta", "Tipo BSON", "Obligatorio", "Regla"],
            rows,
            [4.6, 3.7, 2.1, 6.8],
            8.8,
        )
        p(
            "Índices de consulta: "
            + "; ".join(
                ", ".join(k + (" DESC" if order == -1 else " ASC") for k, order in idx)
                for idx in spec["indexes"]
            )
            + ". Se añade el índice automático de _id."
        )
        notes = {
            "consumos_servicio": "La unidad depende del servicio: DATOS usa MB, VOZ usa MIN y SMS usa unidades. Decimal128 permite conservar cantidades de hasta 34 cifras significativas; la API evita convertirlas a float durante la edición y el total.",
            "mediciones_senal": "Los tipos, rangos de métricas y componentes geográficos se validan según el esquema. Una medición simulada no es una certificación física de señal.",
            "registros_conexion": "El inicio y el fin delimitan una conexión. El resultado y los recursos referenciados deben ser coherentes con las reglas de aplicación.",
            "eventos_red": "Los fallos de antena identifican la antena y su estación. La ubicación geográfica de un evento se obtiene del inventario actual y no representa una localización histórica del abonado.",
            "logs_tecnicos": "El mensaje y nivel describen el registro; contexto admite información adicional que debe conservarse al editar campos conocidos.",
            "reportes_incidencia": "Diagnóstico, acciones y evidencias se embeben por su consulta conjunta. Los errores anidados se asocian a la ruta del campo y el formulario conserva el borrador.",
        }
        p(notes[name])
    page("Auditoría y objetos auxiliares")
    image(
        "05_auxiliares",
        "Figura 4. Clasificación geográfica y auditoría independiente del registro eliminado.",
    )
    p(
        "auditoria_web en MongoDB utiliza identificadores string, fecha BSON date, usuario, entidad, registro, acción y operación; conserva antes y después como snapshots o null y huellas de versión. Sus índices cubren fecha e id, entidad y registro, y operación. Documento y evento se confirman dentro de una misma transacción del replica set bd2rs."
    )
    p(
        "En Oracle, AUDITORIA_WEB conserva una estructura equivalente y snapshots JSON en CLOB. Los roles de aplicación no pueden modificar ni borrar eventos. Esta protección no convierte el historial en un archivo firmado resistente a un administrador comprometido."
    )

    page("Identidades y sesiones persistentes")
    p(
        "TELECOM_AUTH_OWNER separa la identidad de las entidades comerciales. Su propietario permanece bloqueado y TELECOM_AUTH recibe únicamente los permisos requeridos por el almacén. La función de administrador de la aplicación es independiente del rol operator o reader y no otorga privilegios SYS."
    )
    auth_rows = []
    for name in D["auth_meta"]["tablas"]:
        fields = []
        for row in D["auth_meta"]["columnas"]:
            if row[0] != name:
                continue
            _, col, kind, length, precision, scale, nullable, used, chars, identity = row
            if kind == "VARCHAR2":
                kind += f"({chars})"
            fields.append(col.lower() + " " + kind + (" NOT NULL" if nullable == "N" else ""))
        auth_rows.append([name, "\n".join(fields)])
    table(
        ["Tabla de identidad", "Campos y tipos implementados"],
        auth_rows,
        [4.4, 12.8],
        8.6,
    )
    p(
        "AUTH_USERS tiene PK username; AUTH_SESSIONS referencia al usuario. AUTH_MUTEX coordina escrituras entre procesos. Eventos y ejecuciones son agregables y consultables por la API, sin permisos DELETE. Los campos salt y password_hash se documentan por su nombre y tipo, sin publicar sus valores. El modelo gráfico y los scripts detallan índices y claves."
    )
    p(
        "Las contraseñas nuevas usan scrypt con N=16384, r=8, p=5, dklen=64 y sal aleatoria individual. Los metadatos permiten verificar perfiles anteriores y actualizar al autenticar. Las sesiones se conservan en Oracle, usan un hash del token y pueden revocarse al cambiar contraseña, deshabilitar una cuenta o cambiar su rol. Los intentos de acceso se limitan con estado persistente por cuenta y origen."
    )
    p(
        "Existen cuatro cuentas en el corte: operador y consulta compartidas, la cuenta individual de Jesús pendiente de su cambio personal inicial, y una cuenta ficticia marcada DEMO. La infraestructura permite atribución por persona; H08 sigue pendiente mientras el titular no cambie su clave y se retire el uso cotidiano de las cuentas compartidas. El equipo académico sigue teniendo un solo integrante confirmado."
    )

    page("Seguridad y concurrencia")
    table(
        ["Capa", "Operador", "Consulta"],
        [
            [
                "Interfaz y API",
                "CRUD autorizado y validaciones",
                "Consulta sin controles de edición; API rechaza escrituras",
            ],
            ["Oracle negocio", "SELECT INSERT UPDATE DELETE según objeto", "SELECT"],
            [
                "Oracle auditoría y UBIGEO",
                "Auditoría SELECT e INSERT; catálogo SELECT",
                "SELECT",
            ],
            [
                "MongoDB negocio",
                "find insert update remove en colecciones permitidas",
                "find en colecciones permitidas",
            ],
            ["MongoDB auditoría", "find e insert", "find"],
        ],
        [4.0, 7.0, 6.2],
    )
    p(
        "El navegador no recibe credenciales de las bases. Usa cookie HttpOnly y SameSite, validación de origen y CSRF en las escrituras. Las conexiones técnicas del servidor se separan por función. Los secretos locales usan Windows DPAPI y se excluyen del paquete académico. El despliegue comprobado es local, sin una exposición pública HTTPS acreditada."
    )
    p(
        "PUT y DELETE requieren If-Match: ausencia de versión produce 428 y una versión antigua produce 409. Oracle bloquea y vuelve a leer el registro; MongoDB compara dentro de la transacción. Registro y auditoría se confirman juntos en cada motor. Dos formularios abiertos sobre una versión producen un guardado y un conflicto; el segundo conserva su borrador. La huella describe contenido, no un contador monotónico."
    )
    page("Evidencia de una edición concurrente")
    p(
        "Dos pestañas abren el mismo cliente temporal antes del primer guardado. La primera confirma el cambio y la segunda recibe 409. Consultar la versión actual permite comparar lo guardado con el borrador antes de decidir si se reemplaza lo escrito. La captura corresponde a esa comprobación, realizada exclusivamente sobre la copia de ensayo."
    )
    shot(
        evidence + "/06-conflicto-detalle.png",
        "Figura 5. Conflicto real entre dos pestañas y conservación del borrador en el entorno aislado de ensayo.",
    )

    page("Arquitectura e interfaz de uso")
    p(
        "La web utiliza React, TypeScript, Vite, Tailwind y componentes de shadcn ui. FastAPI sirve la API y la interfaz compilada en el mismo origen. Los drivers python oracledb y PyMongo realizan las conexiones. El servidor separa rutas, servicios, autorización, identidad, operación y generación de reportes; el PDF se procesa con trabajadores separados."
    )
    shot(
        evidence + "/02-resumen.png",
        "Figura 6. Resumen mixto de atención e infraestructura de la interfaz actual, con datos sintéticos de ensayo.",
    )
    p(
        "Los 15 módulos permiten listado, búsqueda, filtros y CRUD por rol. Los selectores buscan referencias por datos legibles. Las fichas agrupan identidad, contacto y estado; los errores se asocian al campo y se conserva el borrador. La consulta integrada recupera datos de ambos motores mediante identificadores y presenta atención, consumo y conexiones."
    )
    page("Fichas de cliente")
    p(
        "La ficha identifica al cliente y su estado antes de presentar documento, contacto y registro. El identificador interno se separa del nombre, y el historial puede consultarse desde la misma ficha. El formulario de edición no se confunde con esta vista de consulta."
    )
    shot(
        evidence + "/04-ficha-cliente-detalle.png",
        "Figura 7. Ficha de cliente con jerarquía y grupos de información. Registro de la copia de ensayo.",
    )
    p(
        "Los campos y grupos provienen de la definición de cada entidad. Las referencias se buscan por datos legibles; departamento, provincia y distrito se vinculan al catálogo. Los errores indican el campo que debe corregirse y las estructuras documentales adicionales se conservan al editar."
    )
    page("Reportes y consulta integrada")
    shot(
        evidence + "/08-reportes.png",
        "Figura 8. Reporte con filtros y exportación, generado desde la misma versión de interfaz.",
    )
    p(
        "Los reportes incluyen pagos, consumos, solicitudes y eventos. El mes se interpreta con límites de Lima; los pagos anulados no se cuentan como ingresos y los consumos se separan por servicio y unidad. Se exporta CSV y PDF, hasta 5000 filas por consulta. La consulta de expediente no es un JOIN distribuido ni cambia los datos originales."
    )
    page("Operación y versión de escritorio")
    p(
        "El supervisor controla solo su árbol de procesos, limita reinicios y permite cierre cooperativo. La disponibilidad comprueba identidad y las conexiones Oracle y MongoDB de operador y lector. Los registros de operación contienen códigos y correlación, sin cuerpos de petición ni contraseñas. Un proceso periódico revisa referencias; la retención de eventos y ejecuciones es una operación administrativa explícita que archiva y verifica una copia cifrada antes de purgar."
    )
    p(
        "El escritorio con Python, Tkinter y ttk se conserva para comparar. La versión activa comparte servicios de negocio corregidos, pero utiliza un esquema y una base independientes de la web. Un archivo con los trece archivos originales y sus hashes conserva la referencia inicial. No se afirma que ambas interfaces escriban actualmente sobre la misma base ni que todas las garantías de sesión de la web correspondan al escritorio."
    )
    p(
        "INSTALACION_WINDOWS.md describe preparación, instalación y comprobación en un perfil nuevo. Se verificaron perfiles y claves independientes; todavía no se acredita una instalación completa y recuperación en un segundo equipo. La dependencia de drivers, motores y cuentas impide describir el paquete como ejecutable portátil sin preparación."
    )

    page("Pruebas funcionales y ensayo")
    p(
        "Los resultados son ejecuciones técnicas identificadas y no asistencia a clases. Las regresiones anteriores conservan la versión y fecha a la que corresponden; el ensayo final utiliza el código actual, 60 registros por entidad y cuentas sintéticas en destinos efímeros. Los datos, auditorías, identidades, permisos y secuencias del origen se comparan antes y después."
    )
    table(
        ["Verificación", "Resultado", "Evidencia"],
        [
            [
                "Regresión aislada con 30 por entidad",
                "121 web y 21 escritorio aprobadas",
                "06_Evidencias/correcciones_rendimiento/verificacion/regresion_30",
            ],
            [
                "Regresión aislada con 60 por entidad",
                "122 web y 21 escritorio aprobadas",
                "06_Evidencias/correcciones_rendimiento/verificacion/regresion_60",
            ],
            [
                "Protocolo de recuperación",
                "15 pruebas aprobadas y fallo controlado",
                "06_Evidencias/correcciones_recuperacion/verificacion/protocolo.txt",
            ],
            [
                "Ensayo actual de navegador",
                "Primer acceso individual, 15 módulos, CRUD y consulta",
                "06_Evidencias/ensayo_actual/navegador.json",
            ],
            [
                "Recorrido para la exposición",
                "Conflicto, auditoría, reportes y consistencia",
                "06_Evidencias/ensayo_actual/ensayo_navegador.json",
            ],
            [
                "Restauración académica",
                "900 registros, restricciones e índices iguales",
                "05_Exportaciones/verificacion/restauracion.json",
            ],
            [
                "Recuperación privada",
                "27 peticiones API y 14 operaciones prohibidas rechazadas",
                "06_Evidencias/correcciones_recuperacion/resultado.json",
            ],
        ],
        [5.1, 5.9, 6.2],
        8.8,
    )
    p(
        "Los conteos de regresión no se suman como casos únicos: pertenecen a cohortes y versiones de la suite distintas. El ensayo crea, modifica y elimina registros solo en la copia; comprueba el historial después de la baja y el rechazo de escrituras del lector. El navegador no registró errores de página en los recorridos aprobados. La comprobación auditiva con un lector de pantalla permanece pendiente en H13."
    )

    page("Resultados de rendimiento")
    request_label = f"{requests:,}".replace(",", " ")
    conflict_label = f"{conflicts:,}".replace(",", " ")
    p(
        f"Se midieron seis escenarios HTTP reales: 60 y 3000 registros por cada una de las quince entidades, con 1, 5 y 10 usuarios. Cada escenario incluyó calentamiento de 20 segundos y al menos 300 segundos de admisión. Se registraron {request_label} peticiones, {unexpected} errores inesperados y {conflict_label} conflictos 409 esperados. Los objetivos de p95 definidos antes de medir se cumplieron en las operaciones evaluadas."
    )
    metrics = []
    for cell in cells:
        ops = {r["operation"]: r for r in cell["operations"]}
        metrics.append(
            [
                cell["records_per_entity"],
                cell["users"],
                cell["requests"],
                f"{ops['acceso']['p95_ms']:.2f}",
                f"{ops['pdf']['p95_ms']:.2f}",
                cell["unexpected_errors"],
            ]
        )
    table(
        [
            "Por entidad",
            "Usuarios",
            "Peticiones",
            "p95 acceso ms",
            "p95 PDF ms",
            "Errores",
        ],
        metrics,
        [2.7, 2.0, 2.7, 3.4, 3.4, 3.0],
        9.2,
    )
    p(
        "El escenario de 3000 registros y 10 usuarios obtuvo p95 PDF de 2016,76 ms, frente al objetivo de 5000 ms. El entorno incluyó seis núcleos físicos, doce lógicos y 15,65 GiB de RAM; Oracle tuvo dos CPU y 3 GiB asignados al contenedor. Se usó carga cerrada con pausa de 150 ms por acción; no es una medición de saturación máxima ni una promesa de capacidad de producción."
    )
    p(
        "RENDIMIENTO_PROTOCOLO.md, RENDIMIENTO_RESULTADOS.md y el índice de evidencias conservan muestras, percentiles, recursos y alcance. El calentamiento se clasifica por finalización y las acciones admitidas pueden completar peticiones durante el drenaje. No se modificaron datos originales y los destinos de carga se eliminaron."
    )

    page("Exportaciones y recuperación")
    p(
        "La entrega académica y el respaldo operativo cumplen finalidades diferentes. La primera permite al docente revisar esquema y muestras sin distribuir identidades con verificadores. El segundo permite recuperar cuentas y configuración y permanece cifrado y privado. Ambos tienen una restauración real comprobada en destinos separados dentro de los motores locales. [S8, S9]"
    )
    table(
        ["Aspecto", "Exportación académica", "Respaldo operativo privado"],
        [
            [
                "Contenido",
                "12 tablas Oracle y 7 colecciones MongoDB",
                "19 tablas Oracle, 7 colecciones, configuración y código",
            ],
            [
                "Muestras de negocio",
                "540 filas y 360 documentos",
                "Las mismas 900 muestras del corte",
            ],
            [
                "Identidades y claves",
                "Sin tablas de verificación ni contraseñas",
                "Cuentas, permisos y configuración dentro de AES-256-GCM",
            ],
            [
                "Recuperación",
                "Datos, índices, validadores, FK y CRUD verificados",
                "Aplicación desde código recuperado, permisos y sesiones verificados",
            ],
            [
                "Distribución",
                "Incluida en el paquete académico",
                "Excluida del ZIP académico y de Git",
            ],
        ],
        [3.6, 6.8, 6.8],
    )
    p(
        "La captura utiliza bloqueos de escritura y un SCN Oracle dentro de un intervalo estable; no combina exportaciones independientes para afirmar una transacción global. Los datos recuperados, sus restricciones y los permisos del origen se contrastan mediante comparación completa y hashes. Las copias de prueba se eliminan tras verificar y los archivos exportados se conservan."
    )
    p(
        "En una recuperación privada se invalidan sesiones, intentos y leases solo en el destino. Las contraseñas técnicas se generan de nuevo y se conservan las cuentas de las personas. Se probó el rechazo de una cookie sintética anterior y la persistencia de una sesión nueva al reabrir el almacén. La clave transferible está separada del paquete y fuera de OneDrive; su descifrado local no acredita un traslado físico ni recuperación en otro equipo."
    )
    p(
        "Paquete académico: "
        + D["backup_path"]
        + ". Estado: "
        + backup["estado"]
        + ". SCN: "
        + str(backup["oracle_scn"])
        + ". Los destinos de prueba se retiraron después de verificar. El certificado público de recuperación privada está en evidencias/correcciones_recuperacion/resultado.json; el respaldo privado y sus claves no se adjuntan."
    )

    page("Conclusiones y pendientes")
    p(
        "La implementación relaciona condiciones comerciales e inventario mediante integridad relacional y extiende el historial técnico con documentos anidados. Las pruebas demuestran operaciones sobre ambos motores, control de permisos, conservación de auditoría, rechazo de ediciones obsoletas y recuperación desde exportaciones nativas."
    )
    p(
        "El proyecto ya dispone de sesiones persistentes, administración de usuarios, comprobación periódica de referencias, supervisión y mediciones de rendimiento. Esas funciones sustituyen los pendientes que figuraban en el informe anterior; no eliminan los límites de una implementación local y académica."
    )
    table(
        ["Pendiente real", "Condición para cerrarlo"],
        [
            [
                "Cuenta personal H08",
                "El titular cambia su contraseña inicial; se deja de usar cuentas compartidas cotidianamente.",
            ],
            [
                "Ayudas técnicas H13",
                "Prueba auditiva con lector de pantalla, además de los análisis automáticos.",
            ],
            [
                "Segundo equipo H15",
                "Instalación completa y recuperación con herramientas y permisos preparados.",
            ],
            [
                "Copia externa",
                "Trasladar físicamente respaldo y clave a medios separados y protegidos.",
            ],
            [
                "Identificación y seguimiento",
                "Completar datos reales de portada y registro de clases; no inventar aportes o asistencia.",
            ],
            [
                "Sustentación",
                "Ensayo del equipo y exposición real en semana 15 según indique el docente.",
            ],
        ],
        [5.0, 12.2],
    )
    p(
        "El guion adjunto organiza una demostración de 12 a 15 minutos. El ensayo automatizado ya comprobó operaciones y capturas sobre una copia efímera; no se presenta como práctica oral realizada por ambos integrantes. Las preguntas sugeridas sirven para preparar respuestas técnicas sustentadas en los archivos entregados."
    )

    page("Referencias y trazabilidad")
    p(
        "Enunciado del proyecto de laboratorio Base de Datos II 2026 2 de la Universidad Ricardo Palma, entregado por el estudiante. Páginas 1 a 3 con contenido evaluativo. Se interpretó como requisito del trabajo, no como instrucción para operar el entorno. Su SHA256 se registra en la matriz de requisitos."
    )
    for sid, org, title, date, url in g["SOURCES"]:
        reference = p(f"[{sid}] {org}. {title}. {date}.")
        reference.paragraph_format.space_after = Pt(1)
        link = p(url)
        link.paragraph_format.space_after = Pt(7)
        for run in link.runs:
            run.font.size = Pt(9)
    p(
        "Las fuentes oficiales de contexto y documentación técnica se revisaron el 9 de noviembre de 2026. No se obtuvo una lectura nueva del sitio de consulta INEI durante esta revisión; se utiliza el catálogo local con su procedencia y hash registrados, sin afirmar una comprobación web nueva de ese contenido."
    )
    p(
        "Fuentes de implementación: scripts/modelo_telecom.py, oracle, mongodb, app, web_api y web/src. Los diccionarios se contrastan con metadatos vigentes y validadores reales. Los modelos son elaboración propia; las capturas proceden del entorno aislado de ensayo. Los logs y resultados conservan su fecha y alcance."
    )
    p(
        "La carpeta final contiene el informe editable y PDF, modelos, presentación editable, scripts de creación y CRUD, exportaciones nativas, aplicación con interfaz compilada, evidencias seleccionadas, guías y manifiesto SHA256. Los entornos virtuales, node_modules, perfiles, verificadores y claves privadas quedan excluidos. El hash acredita integridad, no una firma digital ni una calificación."
    )

    for parent in (doc._element, doc.styles.element):
        for border in list(parent.xpath(".//w:pBdr")):
            border.getparent().remove(border)
    for name in ("Title", "Subtitle", "Heading 1", "Heading 2", "Heading 3"):
        from docx.shared import RGBColor

        doc.styles[name].font.color.rgb = RGBColor(0, 0, 0)
    doc.save(out / "Informe_implementacion.docx")
    (out / "documentos_ejemplo.json").write_text(
        json.dumps(D["examples"], ensure_ascii=False, indent=2), encoding="utf-8"
    )
    (out / "fuentes.json").write_text(
        json.dumps(g["SOURCES"], ensure_ascii=False, indent=2), encoding="utf-8"
    )
