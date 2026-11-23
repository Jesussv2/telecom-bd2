import { useEffect, useState } from 'react';
import { AlertCircle, RefreshCw } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Dialog, DialogContent, DialogDescription, DialogTitle } from '@/components/ui/dialog';
import {
  api,
  display,
  displayName,
  human,
  lima,
  nested,
  type Entity,
  type Json,
  type Row,
} from './api';
import StatusPill from './StatusPill';

const JSON_LABELS: Record<string, string> = {
  lote: 'Lote',
  pais: 'País',
  distrito: 'Distrito',
  provincia: 'Provincia',
  departamento: 'Departamento',
  simulado: 'Simulado',
  origen: 'Origen',
  zona_horaria: 'Zona horaria',
  servicio: 'Servicio',
  fecha: 'Fecha',
  descripcion: 'Descripción',
  autor: 'Responsable',
  nombre: 'Nombre',
  ruta: 'Ruta',
  tipo: 'Tipo',
  codigo: 'Código',
  estacion: 'Estación',
  linea: 'Línea',
  tecnologia: 'Tecnología',
  apn: 'APN',
  roaming: 'Roaming',
  tipo_llamada: 'Tipo de llamada',
  canal: 'Canal',
  causa: 'Causa',
  duracion_minutos: 'Duración (min)',
  secuencia: 'Secuencia',
  metadatos: 'Metadatos',
};

function jsonKeyLabel(key: string) {
  return JSON_LABELS[key.toLowerCase()] ?? human(key);
}

function unwrapBson(value: Json): string | null {
  if (!value || typeof value !== 'object' || Array.isArray(value)) return null;
  const entries = Object.entries(value);
  if (entries.length !== 1) return null;
  const [tag, raw] = entries[0];
  if (tag === '$date' && typeof raw === 'string') return lima(raw);
  if ((tag === '$oid' || tag === '$numberDecimal' || tag === '$numberLong') && raw !== null)
    return String(raw);
  return null;
}

function JsonValue({ value, keyName }: { value: Json; keyName?: string }) {
  if (value === null || value === undefined || value === '')
    return <span className="json-empty">Sin especificar</span>;
  if (typeof value === 'boolean') return <>{value ? 'Sí' : 'No'}</>;
  if (typeof value === 'number') return <>{String(value)}</>;
  if (typeof value === 'string') {
    if (keyName === 'fecha' && /^\d{4}-\d{2}-\d{2}T/.test(value)) return <>{lima(value)}</>;
    return <>{value}</>;
  }
  const bson = unwrapBson(value);
  if (bson !== null) return <>{bson}</>;
  if (Array.isArray(value)) {
    if (!value.length) return <span className="json-empty">Sin elementos</span>;
    if (value.every((item) => item === null || typeof item !== 'object'))
      return <>{value.map((item) => String(item)).join(', ')}</>;
    return (
      <div className="json-item-list">
        {value.map((item, idx) => (
          <div className="json-item-card" key={idx}>
            <div className="json-item-title">Registro {idx + 1}</div>
            <JsonValue value={item} />
          </div>
        ))}
      </div>
    );
  }
  const entries = Object.entries(value);
  if (!entries.length) return <span className="json-empty">Sin datos adicionales</span>;
  return (
    <dl className="json-kv-grid">
      {entries.map(([k, v]) => {
        const nestedObj = v !== null && typeof v === 'object' && unwrapBson(v) === null;
        return (
          <div className={'json-kv-cell' + (nestedObj ? ' is-wide' : '')} key={k}>
            <dt>{jsonKeyLabel(k)}</dt>
            <dd>
              <JsonValue value={v} keyName={k} />
            </dd>
          </div>
        );
      })}
    </dl>
  );
}

function JsonDetail({ value }: { value: Json }) {
  const emptyObj =
    value !== null &&
    typeof value === 'object' &&
    !Array.isArray(value) &&
    Object.keys(value).length === 0;
  const emptyArr = Array.isArray(value) && value.length === 0;
  if (emptyObj || emptyArr)
    return (
      <span className="json-empty">{emptyArr ? 'Sin registros' : 'Sin datos adicionales'}</span>
    );
  return (
    <div className="json-detail">
      <JsonValue value={value} />
      <details className="json-raw">
        <summary>Ver JSON técnico</summary>
        <pre>{JSON.stringify(value, null, 2)}</pre>
      </details>
    </div>
  );
}

export default function RecordDetails({
  name,
  entity,
  row: initialRow,
  close,
  onNavigate,
}: {
  name: string;
  entity: Entity;
  row: Row;
  close: () => void;
  onNavigate: (path: string) => void;
}) {
  const [data, setData] = useState<{
      row: Row;
      references: Record<string, Record<string, string>>;
    }>(),
    [loading, setLoading] = useState(true),
    [error, setError] = useState(''),
    [retryCount, setRetryCount] = useState(0);
  const endpoint =
    '/entities/' + name + '/' + encodeURIComponent(String(initialRow[entity.primary])) + '/details';
  useEffect(() => {
    let active = true;
    const controller = new AbortController();
    setLoading(true);
    setError('');
    api<{ row: Row; references: Record<string, Record<string, string>> }>(endpoint, {
      signal: controller.signal,
    })
      .then((result) => {
        if (active) setData(result);
      })
      .catch((e) => {
        if (active) setError((e as Error).message);
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
      controller.abort();
    };
  }, [endpoint, retryCount]);
  const row = data?.row ?? initialRow,
    references = data?.references ?? {};
  function reference(key: string, value: Json) {
    const text = references[key]?.[String(value)],
      target = entity.fields[key].ref?.[0] ?? entity.fields[key].item_ref?.[0];
    return (
      <span className="detail-reference">
        {text && target ? (
          <button
            type="button"
            className="record-link"
            onClick={() => {
              close();
              onNavigate('/module/' + target + '?view=' + encodeURIComponent(String(value)));
            }}
          >
            {displayName(text)}
          </button>
        ) : (
          <span>Referencia no disponible</span>
        )}
        <small>ID {String(value)}</small>
      </span>
    );
  }
  const identityKey = ['nombre', 'codigo', 'numero_operacion', 'numero_serie', 'numero'].find(
    (key) =>
      entity.fields[key] && typeof nested(row, key) === 'string' && String(nested(row, key)).trim(),
  );
  const stateKey =
    entity.fields.estado && row.estado != null && row.estado !== '' ? 'estado' : undefined;
  const used = new Set<string>([
    entity.primary,
    ...(identityKey ? [identityKey] : []),
    ...(stateKey ? [stateKey] : []),
    'version_esquema',
  ]);
  const groups = entity.sections
    .map(([title, keys]) => {
      const included = keys.filter((key) => entity.fields[key] && !used.has(key));
      included.forEach((key) => used.add(key));
      return { title, keys: included };
    })
    .filter((group) => group.keys.length);
  const remaining = Object.keys(entity.fields).filter((key) => !used.has(key));
  if (remaining.length)
    groups.push({ title: groups.length ? 'Otros datos' : 'Datos del registro', keys: remaining });
  return (
    <Dialog
      open
      onOpenChange={(open) => {
        if (!open) close();
      }}
    >
      <DialogContent className="record-dialog record-details">
        <div className="record-details-header">
          <DialogTitle>Ficha de {entity.singular}</DialogTitle>
          {identityKey && (
            <p className="record-details-identity">
              {identityKey === 'nombre'
                ? displayName(String(row.nombre))
                : display(identityKey, nested(row, identityKey))}
            </p>
          )}
          <div className="record-details-meta">
            <DialogDescription>ID de registro: {String(row[entity.primary])}</DialogDescription>
            {stateKey && (
              <div className="record-details-status">
                <span>{entity.fields.estado.label}:</span>
                <StatusPill value={row.estado} />
              </div>
            )}
          </div>
        </div>
        <div className="details-scroll record-details-body">
          {loading ? (
            <div className="loading-line" role="status" aria-live="polite">
              <span>Consultando ficha y registros relacionados…</span>
            </div>
          ) : error ? (
            <div className="error-box" role="alert">
              <AlertCircle size={19} />
              <span>{error}</span>
              <Button variant="outline" onClick={() => setRetryCount((v) => v + 1)}>
                <RefreshCw size={15} />
                Reintentar
              </Button>
            </div>
          ) : (
            groups.map((group) => (
              <section className="record-details-section" key={group.title}>
                <h3>{group.title}</h3>
                <dl className="details-grid">
                  {group.keys.map((key) => {
                    const f = entity.fields[key],
                      value = nested(row, key);
                    return (
                      <div key={key} className={f.kind === 'json' ? 'wide' : ''}>
                        <dt>{f.label}</dt>
                        <dd>
                          {value === null || value === undefined || value === '' ? (
                            'Sin especificar'
                          ) : f.item_ref && Array.isArray(value) ? (
                            value.length ? (
                              <ul className="detail-reference-list">
                                {value.map((id, index) => (
                                  <li key={index}>{reference(key, id)}</li>
                                ))}
                              </ul>
                            ) : (
                              'Sin recursos relacionados'
                            )
                          ) : f.ref ? (
                            reference(key, value)
                          ) : f.kind === 'json' ? (
                            <JsonDetail value={value} />
                          ) : row[key + '_nombre'] ? (
                            displayName(String(row[key + '_nombre']))
                          ) : key === 'nombre' ? (
                            displayName(display(key, value))
                          ) : (
                            display(key, value)
                          )}
                        </dd>
                      </div>
                    );
                  })}
                </dl>
              </section>
            ))
          )}
        </div>
        <div className="dialog-actions record-details-actions">
          <Button
            variant="outline"
            onClick={() => {
              close();
              onNavigate(
                '/audit?entity=' +
                  encodeURIComponent(name) +
                  '&record=' +
                  encodeURIComponent(String(row[entity.primary])),
              );
            }}
          >
            Ver historial
          </Button>
          <Button variant="outline" onClick={close}>
            Cerrar
          </Button>
        </div>
      </DialogContent>
    </Dialog>
  );
}
