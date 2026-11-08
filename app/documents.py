"""Actualización de formularios sobre documentos extensibles.

Los campos declarados son el formulario completo: omitir uno opcional lo elimina.
Los campos adicionales del documento se conservan en objetos estructurados.
Las listas y objetos JSON libres son valores completos, sin unión por posición.
"""
from copy import deepcopy
from app.metadata import mongo_schema


def updated_document(name, before, values):
    def merge(previous, incoming, spec):
        properties = spec.get('properties')
        if spec.get('bsonType') != 'object' or not properties:
            return deepcopy(incoming)
        previous = previous if isinstance(previous, dict) else {}
        result = {key: deepcopy(value) for key, value in previous.items() if key not in properties}
        for key, child_spec in properties.items():
            if key in incoming:
                result[key] = merge(previous.get(key), incoming[key], child_spec)
            elif child_spec.get('bsonType') == 'object' and child_spec.get('properties') and isinstance(previous.get(key), dict):
                # Una sección sin campos conocidos puede contener metadatos válidos.
                # Vaciar los campos visibles no debe borrar esas propiedades ajenas.
                retained = merge(previous[key], {}, child_spec)
                if retained and all(required in retained for required in child_spec.get('required', [])):
                    result[key] = retained
        return result

    return merge(before or {}, values, mongo_schema(name))
