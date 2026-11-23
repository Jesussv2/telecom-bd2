"""Volumen reproducible completo; claves y referencias coherentes en las quince entidades."""

import copy
from bson import ObjectId
from app.metadata import fields
from scripts.modelo_telecom import fixture as original_fixture


def fixture(count):
    if count not in (60, 3000):
        raise ValueError("La carga admite 60 o 3000 registros por entidad.")
    source_rows, source_docs = original_fixture()
    rows, docs = {key: [] for key in source_rows}, {key: [] for key in source_docs}
    for batch in range(count // 30):
        offset = batch * 30
        for name, records in source_rows.items():
            specs = fields(name)
            columns = list(specs)
            for source in records:
                row = dict(zip(columns, copy.deepcopy(source)))
                row[columns[0]] += offset
                ident = row[columns[0]]
                for key, spec in specs.items():
                    if spec.get("ref"):
                        row[key] += offset
                for key in ("codigo", "numero_serie", "numero_operacion"):
                    if key in row:
                        row[key] = f"L{batch:04d}-{source[0]:05d}"
                if name == "CLIENTE":
                    row.update(
                        numero_documento=str(80000000 + ident)
                        if row["tipo_documento"] == "DNI"
                        else str(20990000000 + ident),
                        nombre=f"Cliente de carga {ident:05d} [DEMO]",
                        correo=f"carga.{ident}@example.test",
                        telefono_contacto=f"+519{ident:08d}",
                    )
                if name in ("PLAN_SERVICIO", "ESTACION_BASE") and batch > 0:
                    row["nombre"] = f"{row['nombre']} L{batch:03d}"
                if name == "LINEA":
                    row.update(numero=f"9{ident:08d}", iccid=f"89{ident:018d}")
                rows[name].append([row[key] for key in columns])
        for collection, (name, records) in enumerate(source_docs.items(), 1):
            for index, source in enumerate(records, 1):
                doc = copy.deepcopy(source)
                doc["_id"] = ObjectId(f"{collection:08x}{offset + index:016x}")
                for key in ("id_linea", "id_antena", "id_equipo", "id_estacion", "id_solicitud"):
                    if key in doc:
                        doc[key] += offset
                if "recursos" in doc:
                    doc["recursos"] = {
                        key: [value + offset for value in values]
                        for key, values in doc["recursos"].items()
                    }
                docs[name].append(doc)
    return rows, docs
