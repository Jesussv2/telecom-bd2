"""Muestra controlada; los clones conservan relaciones y tienen claves distintas."""
import copy
import os
from bson import ObjectId
from app.metadata import fields
from scripts.modelo_telecom import fixture as base_fixture


def fixture():
    originals, documents = base_fixture()
    rows, docs = copy.deepcopy(originals), copy.deepcopy(documents)
    copies = int(os.environ.get('BD2_TEST_COPIES', '1'))
    if copies not in (1, 2):
        raise ValueError('El ejecutor admite una o dos copias de la muestra controlada.')
    if copies == 2:
        for name, records in originals.items():
            columns = list(fields(name))
            for source in records:
                row = dict(zip(columns, source))
                row[columns[0]] += 30
                for key, spec in fields(name).items():
                    if spec.get('ref'):
                        row[key] += 30
                for key in ['codigo', 'numero_serie', 'numero_operacion']:
                    if key in row:
                        row[key] = 'T2-' + str(source[0]).zfill(4)
                for key in ['numero_documento', 'numero', 'iccid']:
                    if key in row:
                        row[key] = str(int(row[key]) + 1000).zfill(len(row[key]))
                if name == 'CLIENTE' and row.get('telefono_contacto'):
                    digits = ''.join(ch for ch in str(row['telefono_contacto']) if ch.isdigit())[-9:]
                    row['telefono_contacto'] = '+51' + str(int(digits) + 1000).zfill(9)
                if name in ('PLAN_SERVICIO', 'ESTACION_BASE') and row.get('nombre'):
                    row['nombre'] = f"{row['nombre']} (T2)"
                rows[name].append([row[key] for key in columns])
        for name, records in documents.items():
            for source in records:
                doc = copy.deepcopy(source)
                doc['_id'] = ObjectId('ff' + str(source['_id'])[2:])
                for key in ['id_linea', 'id_antena', 'id_equipo', 'id_estacion', 'id_solicitud']:
                    if key in doc:
                        doc[key] += 30
                if 'recursos' in doc:
                    doc['recursos'] = {key: [value + 30 for value in values] for key, values in doc['recursos'].items()}
                docs[name].append(doc)
    return rows, docs
