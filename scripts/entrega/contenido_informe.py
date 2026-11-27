"""Contenido académico vigente del informe universitario (URP — Base de Datos II)."""

import json
import re
from pathlib import Path

from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Pt, RGBColor


def write(g):
    D, doc = g["D"], g["doc"]
    team = json.loads(Path(__file__).with_name("equipo.json").read_text(encoding="utf-8"))
    p, heading, page, table, image, shot, code, bullet, callout, toc = (
        g[n]
        for n in (
            "p",
            "heading",
            "page",
            "table",
            "image",
            "shot",
            "code",
            "bullet",
            "callout",
            "toc",
        )
    )
    out = g["OUT"]
    evidence = D["rehearsal_evidence"]
    backup = D["backup"]["manifiesto"]
    performance = D["performance"]
    cells = [cell for volume in performance["volumes"] for cell in volume["cells"]]
    requests = sum(cell["requests"] for cell in cells)
    conflicts = sum(cell["expected_conflicts"] for cell in cells)
    unexpected = sum(cell["unexpected_errors"] for cell in cells)
    teacher = team.get("teacher", "Eduardo Yauri Lozano")

    def centered(text, size=11, bold=False, color="13354B", before=0, after=4):
        para = p(text)
        para.alignment = WD_ALIGN_PARAGRAPH.CENTER
        para.paragraph_format.space_before = Pt(before)
        para.paragraph_format.space_after = Pt(after)
        for run in para.runs:
            run.font.size = Pt(size)
            run.bold = bold
            run.font.color.rgb = RGBColor.from_string(color)
        return para

    # =========================================================================
    # PORTADA INSTITUCIONAL URP
    # =========================================================================
    centered("UNIVERSIDAD RICARDO PALMA", size=16, bold=True, color="13354B", before=12, after=2)
    centered("FACULTAD DE INGENIERÍA", size=12, bold=True, color="087F7A", after=2)
    centered("Escuela Profesional de Ingeniería Informática", size=11, color="516675", after=28)

    centered(
        "PROYECTO DE LABORATORIO — BASE DE DATOS II (2026-2)",
        size=10,
        bold=True,
        color="087F7A",
        before=8,
        after=10,
    )
    title_p = doc.add_paragraph(
        "Plataforma de Operaciones de una Empresa de Telecomunicaciones", style="Title"
    )
    title_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    sub_p = doc.add_paragraph(
        "Diseño, Implementación y Validación Híbrida con Oracle Database y MongoDB",
        style="Subtitle",
    )
    sub_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    sub_p.paragraph_format.space_after = Pt(24)

    table(
        ["Dato académico", "Detalle"],
        [
            ["Asignatura", "Base de Datos II — Ciclo 2026-2"],
            [
                "Tema elegido",
                "Tema e: Plataforma de Operaciones de una Empresa de Telecomunicaciones",
            ],
            ["Docente", teacher],
            [
                "Integrantes",
                "\n".join(f"{m['name']} — Código {m['code']}" for m in team["members"]),
            ],
            ["Motores de base de datos", "Oracle Database 23ai Free y MongoDB (Replica Set bd2rs)"],
            ["Lugar y fecha", f"Lima, {team['updated_local_date']}"],
        ],
        [5.4, 11.8],
        9.5,
    )

    note_cover = centered(
        "Empresa ficticia y datos sintéticos utilizados exclusivamente con fines académicos.",
        size=9,
        color="516675",
        before=36,
        after=0,
    )
    note_cover.runs[0].italic = True

    # =========================================================================
    # ÍNDICE GENERAL AUTOMÁTICO
    # =========================================================================
    doc.add_page_break()
    toc_title = p("Índice general")
    toc_title.paragraph_format.space_before = Pt(4)
    toc_title.paragraph_format.space_after = Pt(6)
    toc_title.runs[0].bold = True
    toc_title.runs[0].font.size = Pt(16)
    toc_title.runs[0].font.color.rgb = RGBColor.from_string("13354B")
    p(
        "La tabla de contenido siguiente resume la estructura completa del informe alineada a los "
        "criterios de evaluación del enunciado del curso (Base de Datos II — 2026-2).",
        justify=True,
    )
    toc()

    # =========================================================================
    # CAPÍTULO 1: INTRODUCCIÓN
    # =========================================================================
    page("1. Introducción")

    heading("1.1 Resumen ejecutivo", 2)
    p(
        "El presente informe documenta el diseño, implementación y validación de una plataforma "
        "académica de operaciones para una empresa de telecomunicaciones en Perú, modelada de forma "
        "híbrida sobre Oracle Database (motor relacional) y MongoDB (motor documental). El sistema "
        "articula el ciclo comercial —clientes, planes, contratos, líneas, pagos y solicitudes de "
        "atención— con el inventario de red —estaciones base, antenas y equipos— y el historial "
        "técnico de operación —consumos de servicio, mediciones de señal, registros de conexión, "
        "eventos de red, fallos de antena, logs técnicos y reportes de incidencia.",
        justify=True,
    )
    p(
        "La base implementada cuenta con 60 registros en cada una de las nueve tablas de negocio de "
        "Oracle (540 filas) y en cada una de las seis colecciones de negocio de MongoDB (360 "
        "documentos), totalizando 900 registros de negocio: exactamente el doble del mínimo de 30 "
        "registros por entidad exigido en el enunciado. El diseño se complementa con tres tablas "
        "auxiliares en Oracle (UBIGEO_PERU, ESTACION_UBIGEO y AUDITORIA_WEB), la colección "
        "auditoria_web en MongoDB y un esquema independiente de identidades y operación "
        "(TELECOM_AUTH_OWNER) con siete tablas protegidas.",
        justify=True,
    )
    p(
        "Todas las operaciones CRUD, consultas integradas, reportes descargables, auditoría y "
        "control de acceso por roles se exponen mediante una aplicación web desarrollada con React, "
        "TypeScript y FastAPI, además de scripts reproducibles de consola (SQL*Plus y mongosh). "
        "Se verificaron las exportaciones nativas de ambos motores mediante restauración real, "
        "pruebas automatizadas de regresión, ensayo completo en navegador y seis escenarios de carga.",
        justify=True,
    )

    heading("1.2 Objetivos", 2)
    bullet(
        "Diseñar, implementar y validar una plataforma de operaciones de telecomunicaciones que "
        "combine persistencia relacional (Oracle) y no relacional (MongoDB), garantizando "
        "integridad de datos, seguridad por roles, auditoría y operación CRUD completa.",
        lead="Objetivo general: ",
    )
    bullet(
        "Investigar los procesos operativos de una operadora de telecomunicaciones en Perú y "
        "fundamentar técnicamente qué información corresponde almacenar en Oracle y cuál en MongoDB.",
        lead="Objetivo específico 1 (Contexto): ",
    )
    bullet(
        "Modelar el esquema relacional (ER, llaves primarias, foráneas, UNIQUE, CHECK, índices y "
        "privilegios) y el esquema documental (colecciones, subdocumentos, validadores $jsonSchema, "
        "índices y roles de seguridad).",
        lead="Objetivo específico 2 (Modelado): ",
    )
    bullet(
        "Implementar ambas bases con datos realistas adaptados a Perú (60 registros por entidad de "
        "negocio), generar exportaciones nativas y comprobar su restauración íntegra.",
        lead="Objetivo específico 3 (Implementación y exportación): ",
    )
    bullet(
        "Demostrar operaciones CRUD, control de concurrencia, seguridad, pruebas automatizadas y "
        "rendimiento tanto por scripts de motor como desde una interfaz web operativa.",
        lead="Objetivo específico 4 (Pruebas e interfaz): ",
    )

    heading("1.3 Alcance y límites de la simulación", 2)
    callout(
        "Delimitación del prototipo académico",
        "La plataforma administra registros de laboratorio con datos sintéticos adaptados al "
        "contexto peruano (DNI, RUC, CE, UBIGEO INEI, telefonía móvil y tarifas en soles). No "
        "provisiona una red celular real, no procesa pagos bancarios ni comprobantes SUNAT, no "
        "valida identidades contra RENIEC y no mide cobertura radioeléctrica física.",
    )

    heading("1.4 Correspondencia con la rúbrica del proyecto", 2)
    p(
        "La tabla siguiente vincula cada criterio del enunciado oficial (DB2_proyecto_enunciado "
        "26-2.pdf, páginas 1 a 3) con los capítulos de este informe y los entregables verificables "
        "incluidos en el paquete académico.",
        justify=True,
    )
    table(
        ["Criterio del enunciado", "Puntaje", "Capítulo / Evidencia en la entrega"],
        [
            [
                "1.e Definición del tema (Telecom)",
                "—",
                "Cap. 1 y 2 · 16 conceptos cubiertos en 9 tablas Oracle + 6 colecciones MongoDB",
            ],
            [
                "2. Definición del contexto y selección de motores",
                "3 pts",
                "Cap. 2 · Investigación OSIPTEL/3GPP, mapas 01_contexto y 02_red, matriz Oracle vs. MongoDB",
            ],
            [
                "3. Definición de bases de datos (ER, documentos, índices y seguridad)",
                "4 pts",
                "Cap. 3, Cap. 4 y Anexos A–B · Modelos PDF A3/SVG/PNG/Mermaid + DDL/MQL comentados",
            ],
            [
                "4. Implementación, ≥30 registros y exportación de ambas BD",
                "4 pts",
                "Cap. 5 · 60 registros por entidad (900 negocio), Data Pump + mongodump verificados",
            ],
            [
                "5. Pruebas, simulación CRUD y configuración de seguridad",
                "5 pts",
                "Cap. 6 · Scripts 09_demo_crud, permisos, conflicto 409, pruebas automatizadas y carga",
            ],
            [
                "6. Implementación de interfaz de uso",
                "2 pts",
                "Cap. 7 · Aplicación web React/TypeScript + FastAPI con CRUD en los 15 módulos",
            ],
            [
                "7. Retroalimentación y seguimiento en clases",
                "2 pts",
                "Cap. 8 y GUION_SUSTENTACION.md · Registro real pendiente de las sesiones con el docente",
            ],
            [
                "8. Exposición en semana 15 y entregables",
                "Sustentación",
                "Presentación editable (16 láminas), informe DOCX/PDF, scripts, exportaciones y ZIP",
            ],
        ],
        [5.6, 2.0, 9.6],
        8.4,
    )

    # =========================================================================
    # CAPÍTULO 2: DEFINICIÓN DEL CONTEXTO (3 PTS)
    # =========================================================================
    page("2. Definición del Contexto")

    heading("2.1 Operación de telecomunicaciones en el Perú", 2)
    p(
        "Una empresa operadora de telecomunicaciones coordina simultáneamente dos planos de "
        "información con comportamientos muy distintos. En el plano comercial y administrativo se "
        "gestionan clientes (personas naturales o jurídicas identificadas por DNI, CE o RUC), "
        "planes tarifarios, contratos con condiciones económicas pactadas, líneas telefónicas "
        "asociadas a un número móvil y a una tarjeta SIM (ICCID), pagos mensuales y solicitudes de "
        "atención al cliente. En este plano priman la unicidad estricta, la integridad referencial "
        "y la consistencia transaccional de los importes y estados.",
        justify=True,
    )
    p(
        "En paralelo, el plano técnico y operativo supervisa la infraestructura de red —estaciones "
        "base ubicadas geográficamente por distrito y código UBIGEO, antenas 4G/5G y equipos de "
        "transmisión o energía— junto con el gran volumen de eventos que se generan a lo largo del "
        "tiempo: consumos de datos, voz y SMS, mediciones de calidad de señal (RSRP, RSRQ, SINR), "
        "registros de sesión de conexión, alarmas o fallos de antena, logs técnicos de equipos y "
        "reportes de incidencia con diagnóstico, acciones correctivas y referencias de evidencia.",
        justify=True,
    )
    p(
        "Como referencia de la escala del sector en el país, el organismo regulador OSIPTEL informó "
        "que al cierre de 2025 existían en el Perú más de 43 millones de líneas móviles habilitadas "
        "y 38,2 millones que cursaron tráfico durante el último trimestre [S1]. Asimismo, la "
        "herramienta pública Checa tu señal de OSIPTEL diferencia la cobertura declarada por "
        "ubicación, operador y tecnología frente a las mediciones de desempeño en campo [S2]. Estos "
        "indicadores contextualizan por qué una operadora necesita separar inventario estable, "
        "ubicación geográfica y registros temporales de desempeño.",
        justify=True,
    )

    heading("2.2 Mapa conceptual de procesos y vista de red", 2)
    p(
        "El flujo operativo del sistema se organiza en tres macroprocesos encadenados: "
        "(1) Contratación y alta de servicio, (2) Prestación y monitoreo de la red, y "
        "(3) Atención y resolución de incidencias. La Figura 1 presenta el mapa conceptual que "
        "relaciona estos tres procesos con la capa relacional (Oracle) y la capa documental "
        "(MongoDB).",
        justify=True,
    )
    image(
        "01_contexto",
        "Figura 1. Mapa conceptual de procesos operativos de la operadora y su asignación a Oracle y MongoDB. Elaboración propia.",
    )
    p(
        "Desde la perspectiva técnica de red, la arquitectura estándar 3GPP/ETSI NG-RAN (TS 138 401) "
        "separa el terminal del abonado, el acceso radio, la red de transporte/núcleo y los "
        "servicios [S3]. En este proyecto, estación base, antena y equipo se modelan como recursos "
        "de inventario administrativo; la capa de transporte y señalización radioeléctrica queda "
        "fuera del alcance de la simulación, tal como ilustra la Figura 2.",
        justify=True,
    )
    image(
        "02_red",
        "Figura 2. Vista conceptual de acceso móvil y delimitación del prototipo administrativo. Esquema propio simplificado a partir de [S3].",
    )

    heading("2.2.1 Ciclo comercial, contratación y pagos", 3)
    p(
        "Todo cliente se identifica de forma única por la combinación de tipo y número de documento "
        "(DNI de 8 dígitos, CE de 9 a 12 caracteres o RUC de 11 dígitos) y por su teléfono de "
        "contacto. Al suscribir un contrato, este referencia al cliente y al plan elegido, pero "
        "copia el precio_pactado en el propio contrato para que futuras modificaciones del catálogo "
        "de planes no alteren acuerdos históricos. Cada contrato admite como máximo una línea "
        "telefónica (regla 1:0..1 reforzada por UNIQUE), y los pagos registrados se asocian al "
        "contrato con un número de operación irrepetible y periodo mensual en formato AAAA-MM.",
        justify=True,
    )

    heading("2.2.2 Infraestructura, telemetría y atención de incidencias", 3)
    p(
        "Las antenas y equipos pertenecen siempre a una estación base clasificada por departamento, "
        "provincia y distrito mediante UBIGEO. La actividad de las líneas y equipos produce "
        "consumos, conexiones, mediciones de señal, eventos de red y logs técnicos. Cuando un "
        "abonado reporta un problema, se crea una SOLICITUD_ATENCION en Oracle vinculada a su línea "
        "y el equipo de ingeniería documenta el diagnóstico, las intervenciones cronológicas y las "
        "referencias de evidencia dentro de un documento de reportes_incidencia en MongoDB.",
        justify=True,
    )

    heading("2.3 Criterios de asignación: Oracle vs. MongoDB", 2)
    p(
        "La distribución de entidades entre ambos motores responde a la naturaleza estructural y "
        "transaccional de cada conjunto de datos, siguiendo las guías oficiales de integridad "
        "relacional de Oracle [S4] y de modelado documental y validación de MongoDB [S5, S6]:",
        justify=True,
    )
    bullet(
        "Se almacenan en Oracle las entidades con identidad estable, relaciones normalizadas, "
        "restricciones declarativas (PK, FK, UNIQUE, CHECK), reglas monetarias (precios y pagos) y "
        "transacciones conjuntas como el alta simultánea de contrato y línea. De este modo el motor "
        "rechaza datos inválidos incluso si la escritura ocurre fuera de la interfaz web [S4].",
        lead="Qué va en Oracle y por qué: ",
    )
    bullet(
        "Se almacenan en MongoDB los registros técnicos de naturaleza temporal, los metadatos con "
        "campos extensibles (detalle, contexto) y los documentos compuestos que se leen como una "
        "unidad completa (métricas de señal agrupadas y reportes de incidencia con arrays embebidos "
        "de acciones, evidencias y recursos afectados), manteniendo validación estricta de tipos e "
        "índices compuestos [S5, S6].",
        lead="Qué va en MongoDB y por qué: ",
    )
    table(
        ["Conceptos del tema e", "Motor", "Entidades / Colecciones", "Justificación técnica"],
        [
            [
                "Clientes y planes contratados",
                "Oracle",
                "CLIENTE, PLAN_SERVICIO",
                "Unicidad de documento, teléfono y código/nombre de plan; catálogo maestro.",
            ],
            [
                "Contratos, líneas y pagos",
                "Oracle",
                "CONTRATO, LINEA, PAGO",
                "Integridad referencial, regla 1:0..1 contrato-línea, precio histórico e importes exactos.",
            ],
            [
                "Estaciones base, antenas y equipos",
                "Oracle",
                "ESTACION_BASE, ANTENA, EQUIPO",
                "Inventario normalizado con FK a estación, coordenadas validadas y UBIGEO.",
            ],
            [
                "Solicitudes de atención",
                "Oracle",
                "SOLICITUD_ATENCION",
                "Estados controlados y regla declarativa CHECK entre apertura y cierre.",
            ],
            [
                "Consumo de servicios y calidad de señal",
                "MongoDB",
                "consumos_servicio, mediciones_senal",
                "Registros cronológicos con Decimal128 (34 cifras) y subdocumentos de métricas/ubicación.",
            ],
            [
                "Registros de conexión, eventos, fallos y logs",
                "MongoDB",
                "registros_conexion, eventos_red, logs_tecnicos",
                "Series temporales de red con contextos técnicos flexibles (detalle/contexto) y reglas $expr.",
            ],
            [
                "Reportes de incidencias",
                "MongoDB",
                "reportes_incidencia",
                "Diagnóstico con arrays embebidos de acciones, evidencias y recursos consultados juntos.",
            ],
        ],
        [4.1, 2.0, 4.3, 6.8],
        8.2,
    )
    callout(
        "Integración lógica entre motores",
        "Las referencias desde MongoDB hacia Oracle (id_linea, id_antena, id_equipo, id_estacion, "
        "id_solicitud) son referencias lógicas, no claves foráneas distribuidas. La aplicación "
        "verifica su existencia antes de escribir (con coordinación acotada) y ejecuta un monitor "
        "periódico de consistencia con reparación auditada.",
    )

    # =========================================================================
    # CAPÍTULO 3: DISEÑO DE LA BASE DE DATOS RELACIONAL (ORACLE)
    # =========================================================================
    page("3. Diseño de la Base de Datos Relacional (Oracle)")

    heading("3.1 Modelo Entidad–Relación y reglas de negocio", 2)
    p(
        "El esquema de negocio TELECOM_OWNER comprende nueve tablas principales de telecomunicaciones "
        "y tres tablas auxiliares (UBIGEO_PERU, ESTACION_UBIGEO y AUDITORIA_WEB). La Figura 3 "
        "muestra el diagrama Entidad–Relación implementado (disponible en alta resolución en "
        "02_Modelos/Modelos_y_mapas.pdf y en formato vectorial SVG/Mermaid).",
        justify=True,
    )
    image(
        "03_ER_negocio",
        "Figura 3. Diagrama Entidad–Relación de las nueve tablas de negocio en Oracle (TELECOM_OWNER). Elaboración propia.",
    )
    table(
        ["Relación", "Cardinalidad", "Regla de negocio aplicada en Oracle"],
        [
            [
                "CLIENTE → CONTRATO",
                "1 : N",
                "Un cliente puede tener múltiples contratos; cada contrato referencia a un cliente válido.",
            ],
            [
                "PLAN_SERVICIO → CONTRATO",
                "1 : N",
                "Un plan se asocia a varios contratos; precio_pactado congela la tarifa vigente al contratar.",
            ],
            [
                "CONTRATO → LINEA",
                "1 : 0..1",
                "Restricción UNIQUE en LINEA.id_contrato impide dos líneas por contrato; el alta web crea ambos en una transacción.",
            ],
            [
                "CONTRATO → PAGO",
                "1 : N",
                "Cada pago referencia un contrato, exige numero_operacion único y periodo AAAA-MM válido.",
            ],
            [
                "LINEA → SOLICITUD_ATENCION",
                "1 : N",
                "Cada solicitud pertenece a una línea y valida coherencia entre estado y fecha_cierre.",
            ],
            [
                "ESTACION_BASE → ANTENA / EQUIPO",
                "1 : N",
                "Antenas y equipos dependen de una estación base; sus códigos y números de serie son únicos.",
            ],
            [
                "ESTACION_BASE ↔ ESTACION_UBIGEO → UBIGEO_PERU",
                "1 : 0..1 / N : 1",
                "Clasificación geográfica por catálogo INEI (1 893 distritos) con ON DELETE CASCADE desde estación.",
            ],
        ],
        [4.5, 2.0, 10.7],
        8.2,
    )
    p(
        "Todas las tablas de negocio emplean claves sustitutas GENERATED BY DEFAULT AS IDENTITY "
        "(START WITH 1000) con CHECK (> 0). Las fechas técnicas (TIMESTAMP) se persisten en UTC y "
        "se presentan en zona horaria de Lima, mientras que las fechas civiles (DATE: inicio/fin de "
        "contrato e instalación de equipo) se preservan sin desplazamiento horario.",
        justify=True,
    )

    heading("3.2 Resumen de tablas, llaves, condicionales e índices", 2)
    p(
        "La tabla consolidada siguiente resume la arquitectura completa de TELECOM_OWNER. El "
        "diccionario detallado columna por columna —extraído directamente de los metadatos del "
        "esquema vigente— se encuentra en el Anexo A.",
        justify=True,
    )
    table(
        ["Tabla Oracle", "PK / FK principales", "UNIQUE y CHECK clave", "Índices adicionales"],
        [
            [
                "CLIENTE",
                "PK id_cliente",
                "UQ(tipo_documento, numero_documento), UQ(telefono_contacto); CHECK tipo_documento y estado",
                "Índices únicos de PK y UQ",
            ],
            [
                "PLAN_SERVICIO",
                "PK id_plan",
                "UQ(codigo), UQ(nombre); CHECK cargo_mensual>0, datos_mb/minutos/sms>=0",
                "Índices únicos de PK y UQ",
            ],
            [
                "ESTACION_BASE",
                "PK id_estacion",
                "UQ(codigo), UQ(nombre); CHECK latitud [-90,90], longitud [-180,180], estado",
                "Índices únicos de PK y UQ",
            ],
            [
                "CONTRATO",
                "PK id_contrato; FK id_cliente, id_plan",
                "UQ(codigo); CHECK precio_pactado>0 y (fecha_fin IS NULL OR fecha_fin>=fecha_inicio)",
                "ix_contrato_cliente, ix_contrato_plan",
            ],
            [
                "ANTENA",
                "PK id_antena; FK id_estacion",
                "UQ(codigo); CHECK tecnologia IN ('4G','5G'), banda_mhz>0, azimut [0,360)",
                "ix_antena_estacion",
            ],
            [
                "EQUIPO",
                "PK id_equipo; FK id_estacion",
                "UQ(numero_serie); CHECK tipo IN ('ROUTER','SWITCH','RADIO','ENERGIA'), estado",
                "ix_equipo_estacion",
            ],
            [
                "LINEA",
                "PK id_linea; FK id_contrato",
                "UQ(id_contrato), UQ(numero), UQ(iccid); CHECK estado IN ('ACTIVA','SUSPENDIDA','BAJA')",
                "Índices únicos de PK y UQ",
            ],
            [
                "PAGO",
                "PK id_pago; FK id_contrato",
                "UQ(numero_operacion); CHECK monto>0, REGEXP_LIKE(periodo, AAAA-MM), medio y estado",
                "ix_pago_contrato_fecha, ix_pago_estado_fecha",
            ],
            [
                "SOLICITUD_ATENCION",
                "PK id_solicitud; FK id_linea",
                "UQ(codigo); CHECK cruzado estado='CERRADA' ↔ fecha_cierre>=fecha_apertura",
                "ix_solicitud_linea_estado, ix_solicitud_estado_apertura",
            ],
            [
                "UBIGEO_PERU / ESTACION_UBIGEO",
                "PK ubigeo / PK+FK id_estacion, FK ubigeo",
                "CHECK ubigeo 6 dígitos INEI; ON DELETE CASCADE desde ESTACION_BASE",
                "ix_estacion_ubigeo",
            ],
            [
                "AUDITORIA_WEB",
                "PK id (sin FK al registro borrado)",
                "Snapshots JSON en CLOB (antes/despues); solo SELECT e INSERT para operador",
                "ix_audit_fecha, ix_audit_registro, ix_audit_operacion, ix_audit_usuario",
            ],
        ],
        [3.4, 3.3, 6.2, 4.3],
        7.8,
    )

    heading("3.3 Fragmentos comentados de creación e indexación (DDL)", 2)
    p(
        "Los siguientes fragmentos reales de oracle/01_esquema.sql ilustran cómo Oracle impone "
        "identidad automática, unicidad simple y compuesta, expresiones regulares y reglas "
        "cruzadas entre columnas a nivel de motor:",
        justify=True,
    )
    code(
        """CREATE TABLE CLIENTE (
  id_cliente        NUMBER(10) GENERATED BY DEFAULT AS IDENTITY (START WITH 1000) PRIMARY KEY CHECK (id_cliente>0),
  tipo_documento    VARCHAR2(10) NOT NULL CHECK (tipo_documento IN ('DNI','CE','RUC')),
  numero_documento  VARCHAR2(20) NOT NULL,
  nombre            VARCHAR2(150) NOT NULL,
  correo            VARCHAR2(150),
  telefono_contacto VARCHAR2(20) UNIQUE,
  fecha_registro    TIMESTAMP DEFAULT SYS_EXTRACT_UTC(SYSTIMESTAMP) NOT NULL,
  estado            VARCHAR2(12) DEFAULT 'ACTIVO' NOT NULL CHECK (estado IN ('ACTIVO','INACTIVO')),
  CONSTRAINT uq_cliente_documento UNIQUE (tipo_documento, numero_documento)
);

CREATE TABLE SOLICITUD_ATENCION (
  id_solicitud   NUMBER(10) GENERATED BY DEFAULT AS IDENTITY (START WITH 1000) PRIMARY KEY CHECK (id_solicitud>0),
  codigo         VARCHAR2(25) NOT NULL UNIQUE,
  id_linea       NUMBER(10) NOT NULL REFERENCES LINEA(id_linea),
  categoria      VARCHAR2(30) NOT NULL CHECK (categoria IN ('SEÑAL','CONEXION','CONSUMO','PAGO','OTRO')),
  descripcion    VARCHAR2(1000) NOT NULL,
  prioridad      VARCHAR2(10) NOT NULL CHECK (prioridad IN ('BAJA','MEDIA','ALTA')),
  estado         VARCHAR2(15) NOT NULL CHECK (estado IN ('ABIERTA','EN_PROCESO','CERRADA')),
  fecha_apertura TIMESTAMP NOT NULL,
  fecha_cierre   TIMESTAMP,
  CHECK ((estado='CERRADA' AND fecha_cierre IS NOT NULL AND fecha_cierre>=fecha_apertura)
      OR (estado IN ('ABIERTA','EN_PROCESO') AND fecha_cierre IS NULL))
);""",
        title="Oracle SQL — oracle/01_esquema.sql (tablas, UNIQUE y CHECK cruzado)",
    )
    p(
        "En la tabla PAGO, la restricción CHECK con REGEXP_LIKE valida el formato mensual AAAA-MM "
        "directamente en el motor, mientras que los índices compuestos aceleran reportes y "
        "búsquedas ordenadas por fecha descendente:",
        justify=True,
    )
    code(
        """CREATE TABLE PAGO (
  id_pago          NUMBER(10) GENERATED BY DEFAULT AS IDENTITY (START WITH 1000) PRIMARY KEY CHECK (id_pago>0),
  id_contrato      NUMBER(10) NOT NULL REFERENCES CONTRATO(id_contrato),
  numero_operacion VARCHAR2(40) NOT NULL UNIQUE,
  fecha_pago       TIMESTAMP NOT NULL,
  periodo          VARCHAR2(7) NOT NULL CHECK (REGEXP_LIKE(periodo,'^[0-9]{4}-(0[1-9]|1[0-2])$')),
  monto            NUMBER(10,2) NOT NULL CHECK (monto>0),
  medio            VARCHAR2(20) NOT NULL CHECK (medio IN ('EFECTIVO','TRANSFERENCIA','TARJETA')),
  estado           VARCHAR2(12) NOT NULL CHECK (estado IN ('REGISTRADO','ANULADO'))
);

-- Índices compuestos para consultas de negocio, reportes y auditoría
CREATE INDEX ix_pago_contrato_fecha       ON PAGO (id_contrato, fecha_pago);
CREATE INDEX ix_pago_estado_fecha         ON PAGO (estado, fecha_pago DESC);
CREATE INDEX ix_solicitud_linea_estado    ON SOLICITUD_ATENCION (id_linea, estado);
CREATE INDEX ix_solicitud_estado_apertura ON SOLICITUD_ATENCION (estado, fecha_apertura DESC);
CREATE INDEX ix_audit_usuario             ON AUDITORIA_WEB (usuario, fecha DESC);""",
        title="Oracle SQL — oracle/01_esquema.sql y 08_auditoria.sql (CHECK REGEXP_LIKE e índices)",
    )

    heading("3.4 Seguridad en Oracle Database", 2)
    p(
        "La seguridad relacional aplica separación estricta de esquemas y principio de mínimo "
        "privilegio: TELECOM_OWNER es el propietario de los objetos pero permanece con su cuenta "
        "bloqueada para la operación diaria; TELECOM_APP recibe únicamente los privilegios DML "
        "requeridos sobre negocio y solo SELECT/INSERT sobre AUDITORIA_WEB (sin UPDATE ni DELETE); "
        "TELECOM_LECTOR dispone exclusivamente de SELECT; y TELECOM_AUTH_OWNER aísla las tablas de "
        "identidad y sesiones para la cuenta dedicada TELECOM_AUTH.",
        justify=True,
    )
    code(
        """-- Extracto de oracle/02_seguridad.sql (sin privilegios DBA ni contraseñas en el script)
GRANT CREATE SESSION TO TELECOM_APP;
GRANT CREATE SESSION TO TELECOM_LECTOR;
GRANT SELECT, INSERT, UPDATE, DELETE ON TELECOM_OWNER.CLIENTE            TO TELECOM_APP;
GRANT SELECT                         ON TELECOM_OWNER.CLIENTE            TO TELECOM_LECTOR;
GRANT SELECT, INSERT, UPDATE, DELETE ON TELECOM_OWNER.CONTRATO           TO TELECOM_APP;
GRANT SELECT                         ON TELECOM_OWNER.CONTRATO           TO TELECOM_LECTOR;
GRANT SELECT, INSERT, UPDATE, DELETE ON TELECOM_OWNER.PAGO               TO TELECOM_APP;
GRANT SELECT                         ON TELECOM_OWNER.PAGO               TO TELECOM_LECTOR;
-- Auditoría append-only (oracle/08_auditoria.sql): sin UPDATE ni DELETE para la aplicación
GRANT SELECT, INSERT                 ON TELECOM_OWNER.AUDITORIA_WEB      TO TELECOM_APP;
GRANT SELECT                         ON TELECOM_OWNER.AUDITORIA_WEB      TO TELECOM_LECTOR;""",
        title="Oracle SQL — oracle/02_seguridad.sql y 08_auditoria.sql (mínimo privilegio)",
    )

    # =========================================================================
    # CAPÍTULO 4: DISEÑO DE LA BASE DE DATOS NO RELACIONAL (MONGODB)
    # =========================================================================
    page("4. Diseño de la Base de Datos No Relacional (MongoDB)")

    heading("4.1 Modelo de documentos e integración lógica con Oracle", 2)
    p(
        "La base telecom_operaciones aloja seis colecciones de negocio y la colección de trazabilidad "
        "auditoria_web. Cada documento de negocio incluye _id (ObjectId) y version_esquema igual a 1 "
        "(distinto de _version, que es la huella de contenido empleada por la API para detectar "
        "ediciones concurrentes). La Figura 4 resume la estructura de las seis colecciones y sus "
        "documentos embebidos.",
        justify=True,
    )
    image(
        "04_documentos_resumen",
        "Figura 4. Modelo de documentos de las seis colecciones de negocio en MongoDB (telecom_operaciones). Elaboración propia.",
    )
    p(
        "Se optó por embeber subdocumentos y arreglos acotados cuando siempre se consultan junto al "
        "documento padre: metricas y ubicacion dentro de mediciones_senal, y los arreglos acciones, "
        "evidencias y el objeto recursos dentro de reportes_incidencia. Al mismo tiempo, los objetos "
        "detalle (en consumos_servicio y eventos_red) y contexto (en logs_tecnicos) admiten pares "
        "técnicos variables que la aplicación preserva intactos al editar otros campos. En "
        "consumos_servicio, el tipo BSON Decimal128 conserva cantidades exactas de hasta 34 cifras "
        "significativas sin pérdida por punto flotante.",
        justify=True,
    )
    image(
        "05_auxiliares",
        "Figura 5. Integración de objetos auxiliares: clasificación UBIGEO y auditoría independiente en ambos motores. Elaboración propia.",
    )

    heading("4.2 Colecciones, validadores $jsonSchema e índices", 2)
    p(
        "Todas las colecciones aplican validación estricta en el servidor (validationLevel: 'strict' "
        "y validationAction: 'error'), de modo que MongoDB rechaza documentos que incumplan tipos "
        "BSON, enumeraciones o reglas cruzadas. La tabla siguiente resume las colecciones y sus "
        "índices vigentes (el diccionario completo figura en el Anexo B).",
        justify=True,
    )
    table(
        [
            "Colección MongoDB",
            "Referencias lógicas",
            "Estructura embebida y validación",
            "Índices secundarios",
        ],
        [
            [
                "consumos_servicio",
                "id_linea → LINEA",
                "detalle{}; regla $or: DATOS→MB, VOZ→MIN, SMS→SMS (entero); Decimal128",
                "(id_linea, fecha DESC)",
            ],
            [
                "mediciones_senal",
                "id_antena → ANTENA",
                "metricas{rsrp_dbm, rsrq_db, sinr_db} y ubicacion{latitud, longitud}",
                "(id_antena, fecha DESC)",
            ],
            [
                "registros_conexion",
                "id_linea, id_antena",
                "$expr fin>=inicio; si resultado!=EXITOSA exige motivo obligatorio",
                "(id_linea, inicio DESC); (id_antena, inicio DESC)",
            ],
            [
                "eventos_red",
                "id_estacion, id_antena, id_equipo",
                "detalle{}; regla cruzada: FALLO_ANTENA exige id_antena",
                "(id_antena, fecha DESC); (severidad, fecha DESC); (id_estacion, fecha DESC); (id_equipo, fecha DESC)",
            ],
            [
                "logs_tecnicos",
                "id_equipo → EQUIPO",
                "contexto{} extensible; nivel IN (INFO, WARN, ERROR)",
                "(id_equipo, fecha DESC)",
            ],
            [
                "reportes_incidencia",
                "id_solicitud; recursos.id_antena[], id_equipo[]",
                "Arrays embebidos acciones[] y evidencias[] con campos obligatorios",
                "(id_solicitud, fecha DESC); multikey (recursos.id_antena) y (recursos.id_equipo)",
            ],
            [
                "auditoria_web",
                "registro (string sin FK)",
                "Snapshots antes/despues, usuario, operación y versión; solo find e insert",
                "(fecha DESC, _id DESC); (entidad, registro, fecha DESC); (operacion)",
            ],
        ],
        [3.3, 3.3, 5.5, 5.1],
        7.8,
    )

    heading("4.3 Fragmentos comentados de validación e índices (MQL)", 2)
    p(
        "Los dos fragmentos siguientes de mongodb/01_colecciones.js muestran cómo MongoDB combina "
        "$jsonSchema con operadores lógicos ($and, $or, $expr) para exigir reglas de negocio "
        "equivalentes a restricciones CHECK relacionales:",
        justify=True,
    )
    code(
        """// Extracto formateado de mongodb/01_colecciones.js — consumos_servicio
base.createCollection("consumos_servicio", {
  validator: {
    $and: [
      {
        $jsonSchema: {
          bsonType: "object",
          required: ["version_esquema","id_linea","fecha","servicio","cantidad","unidad","origen"],
          properties: {
            version_esquema: { bsonType: ["int","long"], enum: [1] },
            id_linea:        { bsonType: ["int","long"], minimum: 1, maximum: 9999999999 },
            fecha:           { bsonType: "date" },
            servicio:        { bsonType: "string", enum: ["DATOS","VOZ","SMS"] },
            cantidad:        { bsonType: ["int","long","double","decimal"], minimum: 0 },
            unidad:          { bsonType: "string", enum: ["MB","MIN","SMS"] },
            detalle:         { bsonType: "object" }
          }
        }
      },
      {
        $or: [
          { servicio: "DATOS", unidad: "MB" },
          { servicio: "VOZ",   unidad: "MIN" },
          { servicio: "SMS",   unidad: "SMS", cantidad: { $type: ["int","long"] } }
        ]
      }
    ]
  },
  validationLevel: "strict",
  validationAction: "error"
});""",
        title="MongoDB MQL — mongodb/01_colecciones.js ($jsonSchema + regla cruzada servicio↔unidad)",
    )
    code(
        """// Extracto formateado de mongodb/01_colecciones.js — registros_conexion
base.createCollection("registros_conexion", {
  validator: {
    $and: [
      { $jsonSchema: { bsonType: "object",
          required: ["version_esquema","id_linea","id_antena","inicio","tecnologia","resultado"],
          properties: { /* inicio/fin: date, resultado: EXITOSA|FALLIDA|INTERRUMPIDA, motivo: string */ } } },
      { $and: [
          { $or: [{ fin: { $exists: false } }, { $expr: { $gte: ["$fin", "$inicio"] } }] },
          { $or: [{ resultado: "EXITOSA" },    { motivo: { $exists: true } }] }
      ] }
    ]
  },
  validationLevel: "strict", validationAction: "error"
});""",
        title="MongoDB MQL — mongodb/01_colecciones.js (reglas cruzadas $expr y motivo obligatorio)",
    )
    p(
        "Para respaldar tanto las consultas del expediente y reportes como la eliminación dirigida "
        "o detección de referencias huérfanas, mongodb/02_indices.js define doce índices "
        "secundarios (compuestos descendentes por fecha y multikey sobre arreglos de recursos):",
        justify=True,
    )
    code(
        """const base = db.getSiblingDB("telecom_operaciones");
base.getCollection("consumos_servicio").createIndex({ id_linea: 1, fecha: -1 });
base.getCollection("mediciones_senal").createIndex({ id_antena: 1, fecha: -1 });
base.getCollection("registros_conexion").createIndex({ id_linea: 1, inicio: -1 });
base.getCollection("registros_conexion").createIndex({ id_antena: 1, inicio: -1 });
base.getCollection("eventos_red").createIndex({ id_antena: 1, fecha: -1 });
base.getCollection("eventos_red").createIndex({ severidad: 1, fecha: -1 });
base.getCollection("eventos_red").createIndex({ id_estacion: 1, fecha: -1 });
base.getCollection("eventos_red").createIndex({ id_equipo: 1, fecha: -1 });
base.getCollection("logs_tecnicos").createIndex({ id_equipo: 1, fecha: -1 });
base.getCollection("reportes_incidencia").createIndex({ id_solicitud: 1, fecha: -1 });
base.getCollection("reportes_incidencia").createIndex({ "recursos.id_antena": 1 });
base.getCollection("reportes_incidencia").createIndex({ "recursos.id_equipo": 1 });""",
        title="MongoDB MQL — mongodb/02_indices.js (12 índices compuestos y multikey)",
    )

    heading("4.4 Seguridad y transacciones en MongoDB", 2)
    p(
        "MongoDB opera con autenticación SCRAM habilitada y conformado como replica set (bd2rs) "
        "protegido por archivo keyfile interno. La topología de replica set habilita transacciones "
        "ACID multi-documento con ReadConcern('majority') y WriteConcern('majority'), garantizando "
        "que cada escritura de negocio y su registro en auditoria_web se confirmen o reviertan de "
        "manera atómica [S7]. La seguridad de cuentas separa al administrador de dos roles "
        "dedicados: telecom_app (find, insert, update, remove en las seis colecciones de negocio y "
        "únicamente find e insert en auditoria_web) y telecom_lector (exclusivamente find).",
        justify=True,
    )

    # =========================================================================
    # CAPÍTULO 5: IMPLEMENTACIÓN, IDENTIDADES Y EXPORTACIÓN (4 PTS)
    # =========================================================================
    page("5. Implementación, Identidades y Exportación")

    heading("5.1 Poblamiento de datos adaptados a Perú (900 registros de negocio)", 2)
    p(
        "Se implementaron íntegramente ambos esquemas y se poblaron con datos sintéticos "
        "coherentes con Perú (documentos DNI/CE/RUC, celulares +51 9XXXXXXXX, ICCID de 20 dígitos, "
        "distritos y coordenadas peruanas). La semilla base genera 30 registros por entidad y la "
        "ampliación operativa vigente duplica el volumen a 60 registros por cada una de las quince "
        "entidades de negocio (540 filas en Oracle + 360 documentos en MongoDB = 900 registros), "
        "conservando las muestras originales y asignando identificadores nuevos mediante secuencias "
        "identity sin presuponer numeración continua.",
        justify=True,
    )
    table(
        ["Grupo de objetos", "Motor", "Detalle de volumen vigente", "Criterio académico"],
        [
            [
                "9 tablas de negocio",
                "Oracle",
                "60 filas × 9 tablas = 540 filas",
                "Duplica el mínimo de 30 por tabla",
            ],
            [
                "6 colecciones de negocio",
                "MongoDB",
                "60 documentos × 6 colecciones = 360 documentos",
                "Duplica el mínimo de 30 por colección",
            ],
            [
                "UBIGEO_PERU y ESTACION_UBIGEO",
                "Oracle",
                "1 893 códigos INEI y 60 clasificaciones vigentes",
                "Catálogo oficial sin rellenado artificial [S10]",
            ],
            [
                "AUDITORIA_WEB y auditoria_web",
                "Ambos",
                "Eventos reales generados durante la operación",
                "Historial append-only sin registros inventados",
            ],
            [
                "TELECOM_AUTH_OWNER (7 tablas)",
                "Oracle",
                "Cuentas individuales, sesiones y eventos de acceso",
                "Aislado y excluido de la exportación pública",
            ],
        ],
        [4.2, 2.0, 5.8, 5.2],
        8.3,
    )

    heading("5.2 Esquema de identidades (TELECOM_AUTH_OWNER) y seguridad web", 2)
    p(
        "El control de acceso de la plataforma reside en el esquema separado TELECOM_AUTH_OWNER "
        "(Figura 6), cuyo propietario permanece bloqueado y al que solo accede la cuenta técnica "
        "TELECOM_AUTH con permisos restringidos. El rol administrativo de la aplicación web es "
        "independiente del rol de datos (operator o reader) y nunca concede privilegios DBA ni SYS.",
        justify=True,
    )
    image(
        "06_identidades",
        "Figura 6. Esquema aislado de identidades, sesiones persistentes y control de intentos (TELECOM_AUTH_OWNER). Elaboración propia.",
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
        auth_rows.append([name, ", ".join(fields)])
    table(
        ["Tabla en TELECOM_AUTH_OWNER", "Columnas y tipos implementados"],
        auth_rows,
        [4.5, 12.7],
        8.0,
    )
    p(
        "Las contraseñas se almacenan con scrypt (N=16384, r=8, p=5, dklen=64) y sal aleatoria "
        "individual, verificando perfiles previos y actualizando el hash tras un acceso válido. "
        "Las sesiones persisten en AUTH_SESSIONS mediante huella SHA-256 del token, con cookies "
        "HttpOnly/SameSite, validación de origen y CSRF obligatorio en toda escritura. Los intentos "
        "fallidos se limitan en AUTH_ATTEMPTS por cuenta (10/min), cuenta+origen (10/min) y origen "
        "(100/min en hosts remotos y 200/min en loopback) para mitigar ataques de denegación de "
        "servicio sobre scrypt. Además, el esquema incluye cinco índices operativos sobre "
        "expiración, última actividad y marcas temporales, junto con la utilidad administrativa "
        "scripts/retencion_auditoria.py para archivar con cifrado y purgar eventos antiguos.",
        justify=True,
    )
    p(
        "Estado real de cuentas: el 10 de noviembre Jesús Cordova completó su cambio inicial de "
        "contraseña (jesus.cordova) y se desactivaron las cuentas compartidas operador y consulta "
        "(retornan 401 sin sesiones activas). Se creó la cuenta individual fabrizio.castillo para "
        "Fabrizio Castillo Jorge (202311375), con rol operador y cambio inicial obligatorio "
        "pendiente. La cuenta Lucía Torres Vega [DEMO] es ficticia y solo se utiliza en pruebas.",
        justify=True,
    )

    heading("5.3 Exportaciones nativas y recuperación verificada", 2)
    p(
        "El proyecto distingue claramente entre la exportación académica pública (incluida en el "
        "paquete de entrega para el docente) y el respaldo operativo privado (cifrado con "
        "AES-256-GCM y clave protegida con Windows DPAPI, excluido de Git y del ZIP académico). "
        "Ambos utilizan utilidades nativas oficiales: Oracle Data Pump [S8] y mongodump / "
        "mongorestore [S9].",
        justify=True,
    )
    table(
        ["Aspecto", "Exportación académica (pública)", "Respaldo operativo privado"],
        [
            [
                "Contenido",
                "12 tablas Oracle (telecom.dmp) y 7 colecciones MongoDB (telecom.archive.gz)",
                "19 tablas Oracle, 7 colecciones, identidades, configuración y código",
            ],
            [
                "Muestras de negocio",
                "540 filas Oracle y 360 documentos MongoDB (900 registros)",
                "Los mismos 900 registros del corte vigente",
            ],
            [
                "Identidades y claves",
                "Excluidas por completo (0 verificadores, 0 contraseñas)",
                "Protegidas dentro de paquete cifrado AES-256-GCM + clave separada",
            ],
            [
                "Verificación real",
                "Restauración en destinos temporales, contraste de datos/índices/FK y limpieza",
                "Recuperación integral en destinos separados, 27 API + 14 denegaciones",
            ],
            [
                "Distribución",
                "Incluida en 05_Exportaciones/ del ZIP académico",
                "Conservada fuera de Git y fuera de la entrega del curso",
            ],
        ],
        [3.4, 6.9, 6.9],
        8.2,
    )
    p(
        "La captura académica bloquea escrituras durante la ventana de extracción y fija un SCN "
        "coherente en Oracle. El corte vigente corresponde a "
        + D["backup_path"]
        + " (estado: "
        + backup["estado"]
        + ", SCN Oracle: "
        + str(backup["oracle_scn"])
        + "), con restauración verificada en destinos aislados y posterior eliminación de las "
        "copias temporales sin alterar el origen.",
        justify=True,
    )

    heading("5.4 Operación, supervisión y despliegue reproducible (Docker Compose)", 2)
    p(
        "El servidor cuenta con un supervisor de procesos con reinicio acotado, cierre cooperativo "
        "y endpoints de salud (/api/health, /api/ready y /api/status saneados sin exponer topología "
        "interna). El instalador en Windows realiza una verificación previa de disco libre (mínimo "
        "3 GB) y dimensiona el oplog de MongoDB (128 MB). Como complemento portátil para evaluación "
        "y desarrollo multiplataforma, se incorporaron Dockerfile, docker-compose.yml y la guía "
        "docs/DOCKER.md, además de INSTALAR_DESDE_GITHUB.md para instalación local asistida.",
        justify=True,
    )

    # =========================================================================
    # CAPÍTULO 6: PRUEBAS, SIMULACIÓN CRUD, SEGURIDAD Y RENDIMIENTO (5 PTS)
    # =========================================================================
    page("6. Pruebas, Simulación CRUD, Seguridad y Rendimiento")

    heading("6.1 Conexión y operaciones CRUD comentadas en consolas", 2)
    p(
        "Para demostrar operaciones CRUD directas sobre ambos motores sin alterar las muestras de "
        "producción, se implementaron scripts ejecutables desde SQL*Plus (oracle/09_demo_crud.sql) "
        "y mongosh (mongodb/09_demo_crud.js). Ambos validan que la sesión apunte únicamente a una "
        "copia restaurada, ejecutan el ciclo completo Crear–Leer–Actualizar–Eliminar y revierten "
        "sus cambios al finalizar:",
        justify=True,
    )
    code(
        """-- oracle/09_demo_crud.sql (ejecutado sobre esquema restaurado BD2_R_*)
DECLARE
  v_schema VARCHAR2(128) := SYS_CONTEXT('USERENV','CURRENT_SCHEMA');
  v_id NUMBER; v_count NUMBER; v_name VARCHAR2(150);
BEGIN
  IF NOT REGEXP_LIKE(v_schema,'^BD2_R_[A-F0-9]{12}$') THEN
    RAISE_APPLICATION_ERROR(-20001,'Use exclusivamente un esquema restaurado BD2_R_IDENTIFICADOR');
  END IF;
  SAVEPOINT demo_crud;
  INSERT INTO CLIENTE(tipo_documento,numero_documento,nombre,estado)
  VALUES ('DNI',TO_CHAR(TRUNC(DBMS_RANDOM.VALUE(80000000,89999999))),'Demostracion temporal','ACTIVO')
  RETURNING id_cliente INTO v_id;
  SELECT COUNT(*) INTO v_count FROM CLIENTE WHERE id_cliente=v_id;
  UPDATE CLIENTE SET nombre='Demostracion editada' WHERE id_cliente=v_id;
  SELECT nombre INTO v_name FROM CLIENTE WHERE id_cliente=v_id;
  DELETE FROM CLIENTE WHERE id_cliente=v_id;
  ROLLBACK TO demo_crud;
  DBMS_OUTPUT.PUT_LINE('CRUD ORACLE OK EN '||v_schema||' SIN FILAS TEMPORALES');
END;
/""",
        title="Oracle SQL*Plus — oracle/09_demo_crud.sql (ciclo CRUD transaccional con SAVEPOINT)",
    )
    code(
        """// mongodb/09_demo_crud.js (ejecutado sobre base restaurada telecom_restore_*)
const demoSession = db.getMongo().startSession();
demoSession.startTransaction();
try {
  const coll = demoSession.getDatabase(DB2_DEMO_DB).logs_tecnicos;
  const sample = coll.findOne();
  sample._id = new ObjectId();
  coll.insertOne(sample);                                               // CREATE
  if (!coll.findOne({ _id: sample._id })) throw new Error("Fallo READ"); // READ
  coll.updateOne({ _id: sample._id }, { $set: { mensaje: "Demostracion editada" } }); // UPDATE
  coll.deleteOne({ _id: sample._id });                                  // DELETE
  print("CRUD MONGODB OK EN " + DB2_DEMO_DB + " SIN DOCUMENTOS TEMPORALES");
} finally {
  try { demoSession.abortTransaction(); } finally { demoSession.endSession(); }
}""",
        title="MongoDB mongosh — mongodb/09_demo_crud.js (ciclo CRUD en transacción de replica set)",
    )

    heading("6.2 Verificación de seguridad y control de concurrencia", 2)
    p(
        "El modelo de permisos se aplica de forma coherente desde la interfaz hasta las cuentas de "
        "base de datos, de modo que un usuario de solo consulta no dispone de controles de edición "
        "y recibe HTTP 403 si intenta invocar un endpoint de escritura, mientras que su conexión "
        "subyacente (TELECOM_LECTOR / telecom_lector) carece de privilegios DML:",
        justify=True,
    )
    table(
        ["Capa del sistema", "Rol Operador", "Rol Consulta (Lector)"],
        [
            [
                "Interfaz web y API",
                "CRUD autorizado, validaciones, reportes y auditoría",
                "Solo lectura sin botones de escritura; API responde HTTP 403",
            ],
            [
                "Oracle negocio (TELECOM_OWNER)",
                "SELECT, INSERT, UPDATE, DELETE por tabla",
                "Exclusivamente SELECT",
            ],
            [
                "Oracle auditoría y UBIGEO",
                "AUDITORIA_WEB: SELECT e INSERT; UBIGEO_PERU: SELECT",
                "Exclusivamente SELECT",
            ],
            [
                "MongoDB negocio (telecom_operaciones)",
                "find, insert, update, remove en las 6 colecciones",
                "Exclusivamente find",
            ],
            [
                "MongoDB auditoría (auditoria_web)",
                "find e insert (append-only dentro de transacción)",
                "Exclusivamente find",
            ],
        ],
        [4.5, 6.7, 6.0],
        8.2,
    )
    p(
        "Para evitar pérdidas silenciosas por ediciones simultáneas, las operaciones PUT y DELETE "
        "exigen la cabecera If-Match con la huella de contenido (_version): su ausencia devuelve "
        "HTTP 428 y una versión desactualizada devuelve HTTP 409 mostrando las diferencias campo "
        "por campo y permitiendo conservar el borrador para reintentar (Figura 7). En operaciones "
        "que involucran ambos motores, el backend coordina bloqueos acotados en Oracle "
        "(FOR UPDATE WAIT 5) con ventanas máximas de confirmación en MongoDB "
        "(max_commit_time_ms=7000).",
        justify=True,
    )
    shot(
        evidence + "/06-conflicto-detalle.png",
        "Figura 7. Evidencia real de conflicto HTTP 409 entre dos sesiones concurrentes y preservación del borrador en entorno aislado.",
    )

    heading("6.3 Cobertura de pruebas automatizadas y ensayo aislado", 2)
    p(
        "La validación del proyecto combina pruebas unitarias offline (ejecutadas en integración "
        "continua con GitHub Actions), regresiones de integración sobre bases efímeras aisladas "
        "y recorridos automatizados de extremo a extremo con Playwright:",
        justify=True,
    )
    table(
        ["Suite / Verificación", "Resultado comprobado", "Evidencia / Ubicación"],
        [
            [
                "Pruebas unitarias Python (CI)",
                "14 suites offline (106+ pruebas de seguridad, reglas, API y concurrencia)",
                ".github/workflows/validacion.yml · tests/ y tests_web/",
            ],
            [
                "Pruebas unitarias Frontend",
                "9 pruebas (formatos Perú, Decimal128, initial y reglas cruzadas validate)",
                "tests_web/unit/forms.test.mjs",
            ],
            [
                "Regresión aislada (30 y 60 por entidad)",
                "121 y 122 pruebas web + servicio aprobadas sin alterar el origen",
                "06_Evidencias/correcciones_rendimiento/verificacion/",
            ],
            [
                "Ensayo E2E en navegador (Playwright)",
                "10 recorridos: 15 módulos, CRUD, ObjectEditor, expediente, auditoría, consistencia y rol lector",
                "tests_web/browser_isolated.cjs · 06_Evidencias/ensayo_actual/",
            ],
            [
                "Protocolo de recuperación y seguridad",
                "15 pruebas de protocolo, 27 peticiones API y 14 denegaciones verificadas",
                "06_Evidencias/correcciones_recuperacion/resultado.json",
            ],
            [
                "Restauración académica nativa",
                "900 registros, restricciones, validadores e índices verificados",
                "05_Exportaciones/verificacion/restauracion.json",
            ],
            [
                "Accesibilidad operativa (H13)",
                "3 recorridos validados con Narrador (ficha, errores y selector de línea)",
                "06_Evidencias/cierre_h08_h13/h13.json",
            ],
        ],
        [4.7, 6.7, 5.8],
        8.0,
    )

    heading("6.4 Resultados de pruebas de rendimiento y carga", 2)
    request_label = f"{requests:,}".replace(",", " ")
    conflict_label = f"{conflicts:,}".replace(",", " ")
    p(
        f"Se ejecutaron seis escenarios HTTP reales con 60 y 3 000 registros por entidad y "
        f"concurrencia de 1, 5 y 10 usuarios virtuales (20 s de calentamiento y al menos 300 s de "
        f"medición por escenario). Se completaron {request_label} peticiones con {unexpected} "
        f"errores inesperados y {conflict_label} conflictos 409 previstos, cumpliendo todas las "
        f"metas p95 definidas antes de medir:",
        justify=True,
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
            "Registros/entidad",
            "Usuarios",
            "Peticiones",
            "p95 acceso (ms)",
            "p95 PDF (ms)",
            "Errores",
        ],
        metrics,
        [3.1, 2.0, 2.7, 3.3, 3.3, 2.8],
        8.8,
    )
    p(
        "En el escenario más exigente (3 000 registros por entidad y 10 usuarios concurrentes), el "
        "percentil p95 de generación de PDF fue de 2016,76 ms frente a la meta de 5000 ms (entorno "
        "local de 6 núcleos físicos / 15,65 GiB RAM; contenedor Oracle limitado a 2 CPU y 3 GiB). "
        "Esta prueba de carga cerrada con pausa de 150 ms por acción acredita estabilidad en "
        "laboratorio y no constituye una promesa de saturación en producción.",
        justify=True,
    )

    # =========================================================================
    # CAPÍTULO 7: INTERFAZ DE USO (APLICACIÓN WEB — 2 PTS)
    # =========================================================================
    page("7. Interfaz de Uso (Aplicación Web)")

    heading("7.1 Arquitectura de la aplicación", 2)
    p(
        "La interfaz de usuario se implementó como una aplicación web moderna de origen único "
        "(Figura 8): el frontend está construido con React 19, TypeScript en modo estricto "
        "(strict, noUnusedLocals, noFallthroughCasesInSwitch), Vite, Tailwind CSS y componentes "
        "accesibles de shadcn/ui, incorporando carga diferida por ruta (React.lazy), límite de "
        "errores (ErrorBoundary) y modularización de validación y editores JSON (bundle inicial "
        "de 309,5 kB JS y 83,5 kB CSS). El backend en FastAPI sirve tanto los activos compilados "
        "como la API REST sobre python-oracledb y PyMongo, aislando la generación de PDF con "
        "control de concurrencia por usuario (HTTP 429 ante solicitudes simultáneas excesivas).",
        justify=True,
    )
    image(
        "07_arquitectura",
        "Figura 8. Arquitectura técnica de la plataforma web y separación de capas hacia Oracle y MongoDB. Elaboración propia.",
    )

    heading("7.2 Módulos CRUD, formularios inteligentes y fichas de consulta", 2)
    p(
        "El panel principal presenta indicadores combinados de atención comercial e infraestructura "
        "técnica (Figura 9) y da acceso a los 15 módulos de negocio con búsqueda en servidor, "
        "filtros por estado o ubicación UBIGEO, ordenamiento y paginación.",
        justify=True,
    )
    shot(
        evidence + "/02-resumen.png",
        "Figura 9. Panel principal de la aplicación web con indicadores de atención e infraestructura (entorno aislado).",
    )
    p(
        "Los formularios aplican validaciones cruzadas sincronizadas con las reglas del motor "
        "(por ejemplo, coherencia de fechas, correspondencia servicio↔unidad y cantidades enteras "
        "para SMS), selectores paginados que buscan referencias por datos legibles, un editor dual "
        "para metadatos técnicos (ObjectEditor con vista de pares campo/valor y Modo JSON con "
        "preservación de tipos) y un editor estructurado (ArrayEditor) para acciones y evidencias "
        "en reportes de incidencia. La vista de ficha separa la consulta de solo lectura de la "
        "edición y enlaza directamente al historial de auditoría del registro (Figura 10).",
        justify=True,
    )
    shot(
        evidence + "/04-ficha-cliente-detalle.png",
        "Figura 10. Ficha detallada de cliente con agrupación de identidad, contacto, estado y acceso al historial.",
    )

    heading("7.3 Expediente integrado de línea y reportes operativos", 2)
    p(
        "El módulo Expediente de línea consolida en una sola vista la información comercial de "
        "Oracle (cliente, plan, contrato, línea, pagos y solicitudes) junto con los registros "
        "técnicos de MongoDB (consumos y conexiones) asociados al identificador lógico de la línea. "
        "Por su parte, la sección de Reportes (Figura 11) ofrece cuatro informes filtrables por "
        "mes calendario en hora de Lima —pagos (excluyendo anulados del ingreso neto), consumos "
        "agrupados por servicio y unidad, solicitudes y eventos de red— con exportación directa a "
        "CSV y PDF hasta 5 000 filas por consulta.",
        justify=True,
    )
    shot(
        evidence + "/08-reportes.png",
        "Figura 11. Módulo de reportes operativos con filtros por periodo y exportación a CSV y PDF.",
    )

    # =========================================================================
    # CAPÍTULO 8: CONCLUSIONES Y TRABAJO PENDIENTE
    # =========================================================================
    page("8. Conclusiones y Trabajo Pendiente")

    heading("8.1 Conclusiones", 2)
    bullet(
        "La separación de responsabilidades entre Oracle Database (entidades comerciales, "
        "inventario normalizado y reglas monetarias) y MongoDB (series técnicas, contextos "
        "flexibles y reportes con arreglos embebidos) resuelve los 16 conceptos del tema e sin "
        "forzar un único paradigma de almacenamiento.",
        lead="1. Pertinencia del diseño híbrido: ",
    )
    bullet(
        "Las reglas críticas —unicidad de documentos/teléfonos/códigos, expresiones regulares de "
        "periodo, coherencia de fechas, relación servicio↔unidad y precisión Decimal128— se "
        "exigen directamente en los motores mediante CHECK, UNIQUE y $jsonSchema/$expr, y se "
        "complementan con doce índices secundarios en MongoDB y trece índices operativos en Oracle.",
        lead="2. Integridad reforzada a nivel de motor: ",
    )
    bullet(
        "La separación de esquemas y roles (TELECOM_OWNER, TELECOM_APP, TELECOM_LECTOR, "
        "TELECOM_AUTH_OWNER), la autenticación con scrypt y sesiones persistentes, las cuotas por "
        "cuenta y origen, el control optimista If-Match/409 y las exportaciones nativas con "
        "restauración verificada garantizan trazabilidad y recuperabilidad real en laboratorio.",
        lead="3. Seguridad, concurrencia y recuperación comprobadas: ",
    )
    bullet(
        "La interfaz web React/TypeScript + FastAPI junto con los scripts de consola, las suites "
        "automatizadas (Python, 9 pruebas unitarias FE y 10 recorridos E2E Playwright) y las "
        "mediciones de carga (99 885 peticiones, 0 errores inesperados) acreditan un prototipo "
        "completo, reproducible y listo para sustentación.",
        lead="4. Interfaz operativa y validación integral: ",
    )

    heading("8.2 Pendientes reales y preparación de sustentación (Semana 15)", 2)
    p(
        "Con transparencia académica, se distinguen los productos técnicos ya verificados de las "
        "actividades presenciales o externas que aún corresponde completar al equipo:",
        justify=True,
    )
    table(
        ["Actividad pendiente", "Condición para completarla"],
        [
            [
                "Primer ingreso de Fabrizio",
                "Cambiar la contraseña inicial de fabrizio.castillo en privado y verificar acceso individual.",
            ],
            [
                "Seguimiento en clases (2 pts)",
                "Registrar las preguntas y avances reales consultados por el docente en las sesiones restantes.",
            ],
            [
                "Exposición en Semana 15",
                "Ensayo oral conjunto del equipo (12 a 15 min según GUION_SUSTENTACION.md) y presentación final.",
            ],
            [
                "Validación en segundo equipo (H15)",
                "Acreditar instalación limpia y recuperación completa en una máquina independiente.",
            ],
            [
                "Resguardo físico externo",
                "Trasladar el respaldo operativo cifrado y su clave transferible a medios físicos separados.",
            ],
        ],
        [5.2, 12.0],
        8.4,
    )

    # =========================================================================
    # CAPÍTULO 9: REFERENCIAS BIBLIOGRÁFICAS Y TRAZABILIDAD
    # =========================================================================
    page("9. Referencias Bibliográficas y Trazabilidad")
    p(
        "Documento base de requisitos: Enunciado del Proyecto de Laboratorio — Base de Datos II "
        "(2026-2), Universidad Ricardo Palma, Facultad de Ingeniería, Escuela Profesional de "
        "Ingeniería Informática (DB2_proyecto_enunciado 26-2.pdf; SHA-256 registrado en "
        "MATRIZ_REQUISITOS.md).",
        justify=True,
    )
    heading("9.1 Fuentes técnicas y normativas", 2)
    for sid, org, title, date, url in g["SOURCES"]:
        reference = p(f"[{sid}] {org}. {title}. {date}.")
        reference.paragraph_format.space_after = Pt(1)
        link = p(url)
        link.paragraph_format.space_after = Pt(6)
        for run in link.runs:
            run.font.size = Pt(8.8)
            run.font.color.rgb = RGBColor.from_string("087F7A")

    heading("9.2 Trazabilidad de archivos y entregables", 2)
    p(
        "Fuentes de implementación: scripts/modelo_telecom.py, oracle/, mongodb/, app/, web_api/ y "
        "web/src/. Los diccionarios de los Anexos A y B se generan directamente desde los metadatos "
        "exportados de Oracle y los validadores vigentes de MongoDB. Las capturas corresponden al "
        "entorno aislado de ensayo y el paquete ZIP académico incluye manifiesto SHA-256 excluyendo "
        "entornos virtuales, node_modules, perfiles DPAPI, verificadores de contraseña y claves.",
        justify=True,
    )

    # =========================================================================
    # ANEXO A: DICCIONARIO DETALLADO DE TABLAS ORACLE (TELECOM_OWNER)
    # =========================================================================
    page("Anexo A. Diccionario Detallado de Tablas Oracle")
    p(
        "Diccionario técnico completo de las doce tablas de TELECOM_OWNER extraído automáticamente "
        "de los metadatos del esquema vigente.",
        justify=True,
    )
    for name in D["oracle_meta"]["tablas"]:
        heading(f"Tabla {name}", 2)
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
                    ", ".join(flags) or "—",
                ]
            )
        table(
            ["Columna", "Tipo Oracle", "Oblig.", "Claves y relaciones"],
            rows,
            [4.5, 4.0, 1.8, 6.9],
            8.0,
        )
        checks = [
            rule[2].strip()
            for rule in rules
            if rule[1] == "C"
            and rule[2]
            and not re.fullmatch(r'"?\w+"?\s+IS\s+NOT\s+NULL', rule[2].strip(), re.I)
        ]
        if checks:
            chk_p = p("Condicionales CHECK: " + " | ".join(checks))
            chk_p.runs[0].font.size = Pt(8.3)
            chk_p.paragraph_format.space_after = Pt(2)
        indexes = [i for i in D["oracle_meta"]["indices"] if i[0] == name]
        if name == "AUDITORIA_WEB":
            idx_text = (
                "Índices: (fecha DESC, id DESC); (entidad, registro, fecha DESC); "
                "(operacion); (usuario, fecha DESC); PK única id."
            )
        else:
            idx_text = (
                "Índices: "
                + "; ".join(
                    ", ".join(c[0] + (" DESC" if c[1] == "DESC" else "") for c in idx[4])
                    + (" [único]" if idx[1] == "UNIQUE" else "")
                    for idx in indexes
                )
                + "."
            )
        idx_p = p(idx_text)
        idx_p.runs[0].font.size = Pt(8.3)
        idx_p.runs[0].font.color.rgb = RGBColor.from_string("516675")
        idx_p.paragraph_format.space_after = Pt(8)

    # =========================================================================
    # ANEXO B: DICCIONARIO DETALLADO DE COLECCIONES MONGODB
    # =========================================================================
    page("Anexo B. Diccionario Detallado de Colecciones MongoDB")
    p(
        "Diccionario técnico completo de las seis colecciones de negocio de telecom_operaciones, "
        "contrastado con los validadores $jsonSchema y los índices vigentes.",
        justify=True,
    )
    notes = {
        "consumos_servicio": "DATOS usa MB, VOZ usa MIN y SMS usa unidades enteras. Decimal128 conserva hasta 34 cifras significativas.",
        "mediciones_senal": "Métricas RSRP/RSRQ/SINR y coordenadas geográficas agrupadas en subdocumentos validados.",
        "registros_conexion": "Regla $expr exige fin >= inicio; conexiones FALLIDA o INTERRUMPIDA exigen motivo.",
        "eventos_red": "FALLO_ANTENA exige id_antena; detalle admite atributos técnicos adicionales.",
        "logs_tecnicos": "Niveles INFO, WARN y ERROR; contexto admite metadatos variables preservados al editar.",
        "reportes_incidencia": "Diagnóstico con arrays embebidos acciones[] y evidencias[], más recursos afectados con índices multikey.",
    }
    for name, spec in D["collections"].items():
        heading(f"Colección {name}", 2)
        rows = [["_id", "objectId", "Sí", "Identificador único del documento"]]
        for key, field in D["fields"][name].items():
            detail = field.get("spec", {})
            kind = detail.get("bsonType", field["kind"])
            if isinstance(kind, list):
                kind = "/".join(kind)
            rules = []
            if field.get("enum"):
                rules.append("Valores: " + ", ".join(map(str, field["enum"])))
            for value, label in (("minimum", "Mín."), ("maximum", "Máx.")):
                if value in detail:
                    rules.append(f"{label} {detail[value]}")
            if key.startswith("id_"):
                rules.append("Referencia lógica a Oracle")
            if kind == "array":
                rules.append("Elementos: " + str(detail.get("items", {}).get("bsonType", "")))
            rows.append(
                [
                    key,
                    kind,
                    "Sí" if field["required"] else "No",
                    "; ".join(rules) or "Validado por $jsonSchema",
                ]
            )
        table(
            ["Campo o ruta", "Tipo BSON", "Oblig.", "Regla de validación"],
            rows,
            [4.5, 3.6, 1.8, 7.3],
            8.0,
        )
        idx_p = p(
            "Índices: "
            + "; ".join(
                ", ".join(k + (" DESC" if order == -1 else " ASC") for k, order in idx)
                for idx in spec["indexes"]
            )
            + "; índice automático _id. Nota: "
            + notes[name]
        )
        idx_p.runs[0].font.size = Pt(8.3)
        idx_p.runs[0].font.color.rgb = RGBColor.from_string("516675")
        idx_p.paragraph_format.space_after = Pt(8)

    # =========================================================================
    # GUARDADO DE ARTEFACTOS
    # =========================================================================
    doc.save(out / "Informe_implementacion.docx")
    (out / "documentos_ejemplo.json").write_text(
        json.dumps(D["examples"], ensure_ascii=False, indent=2), encoding="utf-8"
    )
    (out / "fuentes.json").write_text(
        json.dumps(g["SOURCES"], ensure_ascii=False, indent=2), encoding="utf-8"
    )
