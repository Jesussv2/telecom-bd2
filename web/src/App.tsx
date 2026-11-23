import Availability from './Availability';
import DashboardView from './Dashboard';
import Login from './Login';
import Sidebar from './Sidebar';
import Select from './Select';
import { Suspense, lazy, useEffect, useRef, useState, type FormEvent } from 'react';
import {
  AlertCircle,
  ArrowDown,
  ArrowUp,
  ArrowUpDown,
  CheckCircle2,
  ChevronLeft,
  ChevronRight,
  Eye,
  LoaderCircle,
  LogOut,
  Menu,
  Pencil,
  Plus,
  RefreshCw,
  Search,
  ShieldCheck,
  Signal,
  Trash2,
  X,
} from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';

import { Dialog, DialogContent, DialogDescription, DialogTitle } from '@/components/ui/dialog';
import {
  api,
  useToken,
  human,
  lima,
  display,
  displayName,
  nested,
  type Meta,
  type Entity,
  type Row,
  type Session,
  type Page,
  type Json,
} from './api';
import Access, { PasswordForm } from './Access';
import { GeographyProvider, GeoPicker, geoPrefix, emptyGeo, type GeoSelection } from './Geography';

const RecordForm = lazy(() => import('./forms'));
const Reports = lazy(() => import('./Reports'));
const Dossier = lazy(() => import('./Dossier'));
const Audit = lazy(() => import('./Audit'));
const Integrity = lazy(() => import('./Integrity'));
const Performance = lazy(() => import('./Performance'));

function useResource<T>(path: string, revision = 0) {
  const [data, setData] = useState<T>(),
    [loading, setLoading] = useState(true),
    [error, setError] = useState(''),
    [retry, setRetry] = useState(0);
  useEffect(() => {
    let active = true;
    const controller = new AbortController();
    setLoading(true);
    setError('');
    api<T>(path, { signal: controller.signal })
      .then((result) => {
        if (active) setData(result);
      })
      .catch((e) => {
        if (active) setError(e.message);
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
      controller.abort();
    };
  }, [path, revision, retry]);
  return { data, loading, error, retry: () => setRetry((v) => v + 1) };
}
function route() {
  return window.location.hash.slice(1) || '/dashboard';
}
function navigate(path: string) {
  window.location.hash = path;
}
function Loading({ text = 'Cargando información…' }: { text?: string }) {
  return (
    <div className="loading-line" role="status">
      <LoaderCircle className="spin" size={19} />
      {text}
    </div>
  );
}
function ErrorBox({ text, retry }: { text: string; retry?: () => void }) {
  return (
    <div className="error-banner" role="alert">
      <AlertCircle size={18} />
      <span>{text}</span>
      {retry && (
        <Button variant="outline" size="sm" onClick={retry}>
          Reintentar
        </Button>
      )}
    </div>
  );
}
function Status({ value }: { value: unknown }) {
  const raw = String(value ?? '');
  const good = [
    'ACTIVO',
    'ACTIVA',
    'OPERATIVA',
    'OPERATIVO',
    'EXITOSA',
    'REGISTRADO',
    'CERRADA',
    'RECUPERACION',
  ].includes(raw);
  const bad = [
    'CRITICA',
    'ALTA',
    'FALLA',
    'FALLO_ANTENA',
    'ERROR',
    'FALLIDA',
    'INTERRUMPIDA',
  ].includes(raw);
  return (
    <span className={'status-pill ' + (good ? 'good' : bad ? 'bad' : 'neutral')}>
      <i aria-hidden="true" />
      {human(raw) || 'Sin estado'}
    </span>
  );
}

function Brand() {
  return (
    <div className="brand">
      <span>
        <Signal size={23} />
      </span>
      <strong>
        telecom<span>.</span>
      </strong>
    </div>
  );
}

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

function RecordDetails({
  name,
  entity,
  row: initialRow,
  close,
}: {
  name: string;
  entity: Entity;
  row: Row;
  close: () => void;
}) {
  const resource = useResource<{ row: Row; references: Record<string, Record<string, string>> }>(
    '/entities/' + name + '/' + encodeURIComponent(String(initialRow[entity.primary])) + '/details',
  );
  const row = resource.data?.row ?? initialRow,
    references = resource.data?.references ?? {};
  function reference(key: string, value: Json) {
    const text = references[key]?.[String(value)],
      target = entity.fields[key].ref?.[0] ?? entity.fields[key].item_ref?.[0];
    return (
      <span className="detail-reference">
        {text && target ? (
          <button
            className="record-link"
            onClick={() => {
              close();
              navigate('/module/' + target + '?view=' + encodeURIComponent(String(value)));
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
                <Status value={row.estado} />
              </div>
            )}
          </div>
        </div>
        <div className="details-scroll record-details-body">
          {resource.loading ? (
            <Loading text="Consultando ficha y registros relacionados…" />
          ) : resource.error ? (
            <ErrorBox text={resource.error} retry={resource.retry} />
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
              navigate('/audit?entity=' + name + '&record=' + row[entity.primary]);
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

function Records({
  name,
  meta,
  user,
  toast,
}: {
  name: string;
  meta: Meta;
  user: Session;
  toast: (msg: string) => void;
}) {
  const entity = meta.entities[name],
    initialParams = new URLSearchParams(window.location.hash.split('?')[1] || '');
  const initialQuery = initialParams.get('q') || '';
  const candidate = initialParams.get('status') || '',
    initialStatus =
      (name === 'SOLICITUD_ATENCION' && candidate === 'PENDIENTE') ||
      (entity.filter && entity.fields[entity.filter].enum?.includes(candidate))
        ? candidate
        : '';
  const [q, setQ] = useState(initialQuery),
    [search, setSearch] = useState(initialQuery),
    [status, setStatus] = useState(initialStatus),
    [page, setPage] = useState(1),
    [sort, setSort] = useState(''),
    [desc, setDesc] = useState(false),
    [revision, setRevision] = useState(0);
  const [editing, setEditing] = useState<Row | null | undefined>(),
    [viewing, setViewing] = useState<Row>(),
    [deleting, setDeleting] = useState<Row>(),
    [deleteError, setDeleteError] = useState(''),
    [pending, setPending] = useState(false);
  const [zone, setZone] = useState<GeoSelection>(emptyGeo);
  const geo = geoPrefix(zone);
  const requestedRecord = useRef(initialParams.get('view'));
  const [detailError, setDetailError] = useState(''),
    [detailRevision, setDetailRevision] = useState(0);
  useEffect(() => {
    const update = () => {
      if (window.location.hash.split('?')[0] !== '#/module/' + name) return;
      const key = new URLSearchParams(window.location.hash.split('?')[1] || '').get('view');
      if (key !== requestedRecord.current) {
        requestedRecord.current = key;
        setDetailError('');
        if (!key) setViewing(undefined);
        setDetailRevision((value) => value + 1);
      }
    };
    window.addEventListener('hashchange', update);
    return () => window.removeEventListener('hashchange', update);
  }, [name]);
  useEffect(() => {
    const key = requestedRecord.current;
    if (!key) return;
    let active = true;
    setDetailError('');
    api<Row>('/entities/' + name + '/' + encodeURIComponent(key))
      .then((row) => {
        if (active) setViewing(row);
      })
      .catch((reason) => {
        if (active) setDetailError(reason.message);
      });
    return () => {
      active = false;
    };
  }, [name, detailRevision]);
  useEffect(() => {
    const params = new URLSearchParams(window.location.hash.split('?')[1] || '');
    if (search) params.set('q', search);
    else params.delete('q');
    if (status) params.set('status', status);
    else params.delete('status');
    window.history.replaceState(
      window.history.state,
      '',
      window.location.pathname +
        window.location.search +
        '#/module/' +
        name +
        (params.size ? '?' + params.toString() : ''),
    );
  }, [name, search, status]);
  function closeDetails() {
    setViewing(undefined);
    requestedRecord.current = null;
    const params = new URLSearchParams(window.location.hash.split('?')[1] || '');
    params.delete('view');
    window.history.replaceState(
      window.history.state,
      '',
      window.location.pathname +
        window.location.search +
        '#/module/' +
        name +
        (params.size ? '?' + params.toString() : ''),
    );
  }
  const query = new URLSearchParams({
    q: search,
    ...(geo ? { geo } : {}),
    page: String(page),
    page_size: '10',
    ...(status ? { status } : {}),
    ...(sort ? { sort, desc: String(desc) } : {}),
  });
  const resource = useResource<Page>('/entities/' + name + '?' + query, revision);
  const group = Object.entries(meta.groups).find(([, names]) => names.includes(name));
  const cell = (row: Row, col: string) => {
    const value = nested(row, col);
    const label = row[col + '_nombre'] ?? resource.data?.references?.[col]?.[String(value)];
    if (label) return displayName(String(label));
    const text = display(col, value);
    return col === 'nombre' ? displayName(text) : text;
  };
  const total = resource.data?.total ?? 0,
    actual = resource.data?.page ?? page;
  const submitSearch = (e: FormEvent) => {
    e.preventDefault();
    setSearch(q);
    setPage(1);
  };
  async function remove() {
    if (!deleting) return;
    setPending(true);
    setDeleteError('');
    try {
      await api('/entities/' + name + '/' + encodeURIComponent(String(deleting[entity.primary])), {
        method: 'DELETE',
        headers: { 'If-Match': '"' + deleting._version + '"' },
      });
      setDeleting(undefined);
      setRevision((v) => v + 1);
      toast('Registro eliminado. Su historial de cambios se conserva.');
    } catch (e) {
      setDeleteError((e as Error).message);
    } finally {
      setPending(false);
    }
  }
  function sorted(col: string) {
    if (sort === col) setDesc((v) => !v);
    else {
      setSort(col);
      setDesc(false);
    }
    setPage(1);
  }
  return (
    <>
      <div className="page-heading">
        <div>
          <span className="eyebrow">{group?.[0] ?? 'Módulo'}</span>
          <h1>{entity.label}</h1>
          <p>Consulta y gestiona la información de {entity.label.toLowerCase()}.</p>
        </div>
        {user.role === 'operator' && (
          <Button onClick={() => setEditing(null)}>
            <Plus size={17} />
            {name === 'CONTRATO' ? 'Alta de contrato y línea' : entity.create_label}
          </Button>
        )}
      </div>
      <nav className="module-tabs" aria-label="Módulos">
        {(group?.[1] ?? [name]).map((key) => (
          <button
            key={key}
            type="button"
            className={key === name ? 'active' : ''}
            aria-current={key === name ? 'page' : undefined}
            onClick={() => navigate('/module/' + key)}
          >
            {meta.entities[key]?.label ?? key}
          </button>
        ))}
      </nav>
      <section className="panel records-panel">
        <div className="records-toolbar">
          <form onSubmit={submitSearch} className="search-field">
            <Search size={18} />
            <Input
              aria-label="Buscar registros"
              placeholder="Buscar por nombre, código o identificador…"
              value={q}
              onChange={(e) => setQ(e.target.value)}
            />
            <Button type="submit" variant="ghost" size="sm">
              Buscar
            </Button>
          </form>
          <div className="filters">
            {entity.filter && (
              <Select
                aria-label={'Filtrar por ' + entity.fields[entity.filter].label}
                value={status}
                onChange={(e) => {
                  setStatus(e.target.value);
                  setPage(1);
                }}
              >
                <option value="">Todos los estados</option>
                {name === 'SOLICITUD_ATENCION' && (
                  <option value="PENDIENTE">Pendientes (abiertas o en proceso)</option>
                )}
                {entity.fields[entity.filter].enum?.map((value) => (
                  <option value={value} key={value}>
                    {human(value)}
                  </option>
                ))}
              </Select>
            )}
            <Button
              variant="outline"
              size="icon"
              aria-label="Actualizar registros"
              onClick={resource.retry}
              disabled={resource.loading}
            >
              <RefreshCw size={16} className={resource.loading ? 'spin' : ''} />
            </Button>
          </div>
        </div>
        {entity.geography_filter && (
          <div className="geo-filter">
            <GeoPicker
              prefix={name + '-filter'}
              value={zone}
              onChange={(next) => {
                setZone(next);
                setPage(1);
              }}
            />
          </div>
        )}
        {(search || status || geo) && (
          <div className="active-filters">
            <span>
              Filtros aplicados{search ? ': ' + search : ''}
              {status ? ' · ' + human(status) : ''}
            </span>
            <button
              onClick={() => {
                setQ('');
                setSearch('');
                setStatus('');
                setZone(emptyGeo);
                setPage(1);
              }}
            >
              Limpiar
              <X size={13} />
            </button>
          </div>
        )}
        {resource.error ? (
          <ErrorBox text={resource.error} retry={resource.retry} />
        ) : resource.loading && !resource.data ? (
          <Loading />
        ) : (
          <>
            <div
              className={'table-scroll ' + (resource.loading ? 'refreshing' : '')}
              aria-busy={resource.loading}
            >
              <table className="records-table">
                <thead>
                  <tr>
                    {entity.columns.map((col) => (
                      <th
                        key={col}
                        aria-sort={sort === col ? (desc ? 'descending' : 'ascending') : 'none'}
                      >
                        <button
                          disabled={entity.fields[col]?.sortable === false}
                          onClick={() => sorted(col)}
                        >
                          {entity.fields[col]?.label ?? human(col)}
                          {entity.fields[col]?.sortable === false ? null : sort === col ? (
                            desc ? (
                              <ArrowDown size={13} />
                            ) : (
                              <ArrowUp size={13} />
                            )
                          ) : (
                            <ArrowUpDown size={12} />
                          )}
                        </button>
                      </th>
                    ))}
                    <th className="actions-col">
                      <span className="sr-only">Acciones</span>
                    </th>
                  </tr>
                </thead>
                <tbody>
                  {resource.data?.rows.map((row) => (
                    <tr key={String(row[entity.primary])}>
                      {entity.columns.map((col, index) => (
                        <td key={col}>
                          {index === 0 ? (
                            <button className="record-link" onClick={() => setViewing(row)}>
                              {cell(row, col)}
                            </button>
                          ) : ['estado', 'severidad', 'resultado', 'nivel'].includes(col) ? (
                            <Status value={row[col]} />
                          ) : (
                            <span title={cell(row, col)}>{cell(row, col)}</span>
                          )}
                        </td>
                      ))}
                      <td>
                        <div className="row-actions">
                          <Button
                            variant="ghost"
                            size="icon-sm"
                            aria-label={'Ver ' + String(row[entity.primary])}
                            onClick={() => setViewing(row)}
                          >
                            <Eye size={15} />
                          </Button>
                          {user.role === 'operator' && (
                            <>
                              <Button
                                variant="ghost"
                                size="icon-sm"
                                aria-label={'Editar ' + String(row[entity.primary])}
                                onClick={() => setEditing(row)}
                              >
                                <Pencil size={15} />
                              </Button>
                              <Button
                                variant="ghost"
                                size="icon-sm"
                                className="delete-button"
                                aria-label={'Eliminar ' + String(row[entity.primary])}
                                onClick={() => {
                                  setDeleteError('');
                                  setDeleting(row);
                                }}
                              >
                                <Trash2 size={15} />
                              </Button>
                            </>
                          )}
                        </div>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            {!resource.data?.rows.length && (
              <div className="empty-state">
                <Search size={28} />
                <h3>No encontramos registros</h3>
                {search || status || geoPrefix(zone) ? (
                  <>
                    <p>Prueba con otro texto o limpia los filtros de búsqueda.</p>
                    <Button
                      variant="outline"
                      onClick={() => {
                        setQ('');
                        setSearch('');
                        setStatus('');
                        setZone(emptyGeo);
                      }}
                    >
                      Limpiar filtros
                    </Button>
                  </>
                ) : (
                  <p>Todavía no hay registros en este módulo.</p>
                )}
              </div>
            )}
            {(resource.data?.rows.length ?? 0) > 0 && (
              <div className="mobile-record-sort">
                <Select
                  aria-label="Ordenar registros"
                  value={sort || entity.primary}
                  onChange={(e) => sorted(e.target.value)}
                >
                  {!entity.columns.includes(entity.primary) && (
                    <option value={entity.primary}>Orden predeterminado</option>
                  )}
                  {entity.columns
                    .filter((col) => entity.fields[col]?.sortable !== false)
                    .map((col) => (
                      <option key={col} value={col}>
                        {entity.fields[col]?.label ?? human(col)}
                      </option>
                    ))}
                </Select>
                <Button
                  type="button"
                  variant="outline"
                  aria-label={desc ? 'Cambiar a orden ascendente' : 'Cambiar a orden descendente'}
                  onClick={() => sorted(sort || entity.primary)}
                >
                  {desc ? <ArrowDown size={18} /> : <ArrowUp size={18} />}
                </Button>
              </div>
            )}
            <div className="mobile-record-list" aria-busy={resource.loading}>
              {resource.data?.rows.map((row) => (
                <article className="mobile-record" key={String(row[entity.primary])}>
                  <button className="mobile-record-heading" onClick={() => setViewing(row)}>
                    <span>{cell(row, entity.columns[0])}</span>
                    <Eye size={20} />
                  </button>
                  <dl>
                    {entity.columns.slice(1, 4).map((col) => (
                      <div key={col}>
                        <dt>{entity.fields[col]?.label ?? human(col)}</dt>
                        <dd>
                          {['estado', 'severidad', 'resultado', 'nivel'].includes(col) ? (
                            <Status value={row[col]} />
                          ) : (
                            cell(row, col)
                          )}
                        </dd>
                      </div>
                    ))}
                  </dl>
                  <div className="mobile-record-actions">
                    <Button variant="outline" onClick={() => setViewing(row)}>
                      Ver ficha
                    </Button>
                    {user.role === 'operator' && (
                      <>
                        <Button variant="outline" onClick={() => setEditing(row)}>
                          Editar
                        </Button>
                        <Button
                          variant="outline"
                          className="delete-button"
                          onClick={() => {
                            setDeleteError('');
                            setDeleting(row);
                          }}
                        >
                          Eliminar
                        </Button>
                      </>
                    )}
                  </div>
                </article>
              ))}
            </div>
            <div className="table-footer">
              <span>
                Mostrando {total ? (actual - 1) * 10 + 1 : 0}–{Math.min(actual * 10, total)} de{' '}
                <strong>{total}</strong> registros
              </span>
              <div>
                <Button
                  size="sm"
                  variant="outline"
                  disabled={actual <= 1 || resource.loading}
                  onClick={() => setPage(actual - 1)}
                >
                  <ChevronLeft size={15} />
                  Anterior
                </Button>
                <span>
                  Página {actual} de {Math.max(1, Math.ceil(total / 10))}
                </span>
                <Button
                  size="sm"
                  variant="outline"
                  disabled={actual * 10 >= total || resource.loading}
                  onClick={() => setPage(actual + 1)}
                >
                  Siguiente
                  <ChevronRight size={15} />
                </Button>
              </div>
            </div>
          </>
        )}
      </section>
      <div className="list-note">
        <ShieldCheck size={14} />
        {user.role === 'reader'
          ? 'Sesión de consulta: puedes revisar los registros sin modificarlos.'
          : 'Las modificaciones y eliminaciones quedan registradas en el historial de cambios.'}
      </div>
      {editing !== undefined && (
        <Suspense fallback={<Loading />}>
          <RecordForm
            name={name}
            entity={entity}
            entities={meta.entities}
            row={editing ?? undefined}
            onClose={() => setEditing(undefined)}
            onSaved={(id) => {
              setEditing(undefined);
              setQ(id);
              setSearch(id);
              setStatus('');
              setZone(emptyGeo);
              setPage(1);
              setRevision((v) => v + 1);
              toast(
                name === 'CONTRATO' && !editing
                  ? 'Contrato y línea creados correctamente.'
                  : 'Registro guardado correctamente.',
              );
            }}
          />
        </Suspense>
      )}
      {detailError && (
        <ErrorBox text={detailError} retry={() => setDetailRevision((value) => value + 1)} />
      )}
      {viewing && <RecordDetails name={name} entity={entity} row={viewing} close={closeDetails} />}
      {deleting && (
        <Dialog
          open
          onOpenChange={(open) => {
            if (!open && !pending) setDeleting(undefined);
          }}
        >
          <DialogContent className="confirm-dialog">
            <div className="danger-mark">
              <Trash2 size={22} />
            </div>
            <DialogTitle>¿Eliminar {entity.singular}?</DialogTitle>
            <DialogDescription>
              Se eliminará este registro de forma permanente. Las dependencias con otros registros
              pueden impedirlo. Su historial de cambios se conservará aunque el registro se elimine.
            </DialogDescription>
            <div className="confirm-record">
              <strong>
                {String(
                  (typeof deleting.nombre === 'string'
                    ? displayName(deleting.nombre)
                    : deleting.nombre) ??
                    deleting.codigo ??
                    deleting.numero_operacion ??
                    deleting.numero_serie ??
                    deleting.numero ??
                    entity.singular,
                )}
              </strong>
              <small>ID de registro: {String(deleting[entity.primary])}</small>
            </div>
            {deleteError && <ErrorBox text={deleteError} />}
            <div className="confirm-actions">
              <Button variant="outline" disabled={pending} onClick={() => setDeleting(undefined)}>
                Cancelar
              </Button>
              <Button variant="destructive" disabled={pending} onClick={remove}>
                {pending ? <LoaderCircle className="spin" size={16} /> : null}Eliminar registro
              </Button>
            </div>
          </DialogContent>
        </Dialog>
      )}
    </>
  );
}

export default function App() {
  const [sidebarCollapsed, setSidebarCollapsed] = useState(() => {
    try {
      return localStorage.getItem('telecom.sidebar.collapsed') === 'true';
    } catch {
      return false;
    }
  });
  function toggleSidebar() {
    setSidebarCollapsed((value) => {
      const next = !value;
      try {
        localStorage.setItem('telecom.sidebar.collapsed', String(next));
      } catch {}
      return next;
    });
  }
  const [mobile, setMobile] = useState(() => window.matchMedia('(max-width:720px)').matches);
  useEffect(() => {
    const query = window.matchMedia('(max-width:720px)');
    const update = () => {
      setMobile(query.matches);
      if (!query.matches) setMenu(false);
    };
    query.addEventListener('change', update);
    return () => query.removeEventListener('change', update);
  }, []);
  const menuButton = useRef<HTMLButtonElement>(null),
    navigation = useRef<HTMLElement>(null);
  const [user, setUser] = useState<Session | null>(null),
    [boot, setBoot] = useState(true),
    [meta, setMeta] = useState<Meta>(),
    [metaError, setMetaError] = useState(''),
    [path, setPath] = useState(route),
    [menu, setMenu] = useState(false),
    [notice, setNotice] = useState(''),
    [sessionNotice, setSessionNotice] = useState('');

  useEffect(() => {
    if (!menu) return;
    const media = window.matchMedia('(max-width:720px)');
    if (!media.matches) {
      setMenu(false);
      return;
    }
    const previous = document.body.style.overflow;
    document.body.style.overflow = 'hidden';
    const targets = () =>
      Array.from(
        navigation.current?.querySelectorAll<HTMLElement>('button:not(:disabled),a[href]') ?? [],
      ).filter((el) => el.getClientRects().length > 0);
    targets()[0]?.focus();
    const keyboard = (e: KeyboardEvent) => {
      if (e.key === 'Escape') {
        e.preventDefault();
        setMenu(false);
      } else if (e.key === 'Tab') {
        const items = targets(),
          first = items[0],
          last = items[items.length - 1];
        if (e.shiftKey && document.activeElement === first) {
          e.preventDefault();
          last?.focus();
        } else if (!e.shiftKey && document.activeElement === last) {
          e.preventDefault();
          first?.focus();
        }
      }
    };
    const resize = () => {
      if (!media.matches) setMenu(false);
    };
    document.addEventListener('keydown', keyboard);
    media.addEventListener('change', resize);
    return () => {
      document.body.style.overflow = previous;
      document.removeEventListener('keydown', keyboard);
      media.removeEventListener('change', resize);
      menuButton.current?.focus({ preventScroll: true });
    };
  }, [menu]);
  useEffect(() => {
    const changed = () => {
      setPath(route());
      setMenu(false);
    };
    window.addEventListener('hashchange', changed);
    return () => window.removeEventListener('hashchange', changed);
  }, []);
  useEffect(() => {
    api<Session>('/auth/me')
      .then((s) => {
        useToken(s.csrf);
        setUser(s);
      })
      .catch(() => {})
      .finally(() => setBoot(false));
  }, []);
  useEffect(() => {
    if (!user || user.must_change) {
      setMeta(undefined);
      return;
    }
    let active = true;
    api<Meta>('/meta')
      .then((v) => {
        if (active) setMeta(v);
      })
      .catch((e) => {
        if (active) setMetaError(e.message);
      });
    return () => {
      active = false;
    };
  }, [user]);
  useEffect(() => {
    const expired = () => {
      setUser(null);
      useToken('');
      setSessionNotice(
        'Tu sesión terminó. Inicia sesión de nuevo y vuelve a consultar los datos antes de guardar o descargar.',
      );
    };
    window.addEventListener('telecom:expired', expired);
    return () => window.removeEventListener('telecom:expired', expired);
  }, []);
  useEffect(() => {
    if (!notice) return;
    const timer = setTimeout(() => setNotice(''), 5000);
    return () => clearTimeout(timer);
  }, [notice]);
  async function logout() {
    setSessionNotice('');
    try {
      await api('/auth/logout', { method: 'POST' });
    } catch {
    } finally {
      setUser(null);
      useToken('');
    }
  }
  const name = path.startsWith('/module/') ? path.slice(8).split('?')[0] : undefined;
  const title = !user
    ? 'Iniciar sesión'
    : user.must_change
      ? 'Cambio de contraseña'
      : path === '/performance'
        ? 'Rendimiento'
        : path === '/users' && user.admin
          ? 'Usuarios y accesos'
          : path === '/integrity'
            ? 'Consistencia entre motores'
            : path === '/account'
              ? 'Mi cuenta'
              : name && meta?.entities[name]
                ? meta.entities[name].label
                : path === '/dossier'
                  ? 'Expediente de línea'
                  : path === '/reports'
                    ? 'Reportes'
                    : path.startsWith('/audit')
                      ? 'Historial de cambios'
                      : 'Resumen general';
  useEffect(() => {
    document.title = `${title} · Telecom`;
  }, [title]);
  if (boot)
    return (
      <div className="boot-screen">
        <Brand />
        <Loading text="Preparando tu espacio de trabajo…" />
      </div>
    );
  if (!user)
    return (
      <Login
        notice={sessionNotice}
        onLogin={(s) => {
          setMetaError('');
          setSessionNotice('');
          setUser(s);
        }}
      />
    );
  if (user.must_change)
    return (
      <div className="password-gate">
        <Brand />
        <PasswordForm
          user={user}
          onComplete={() => {
            setUser(null);
            useToken('');
          }}
        />
        <Button variant="ghost" onClick={() => void logout()}>
          Cerrar sesión
        </Button>
      </div>
    );
  if (!meta)
    return (
      <div className="boot-screen">
        <Brand />
        {metaError ? (
          <ErrorBox text={metaError} retry={() => window.location.reload()} />
        ) : (
          <Loading />
        )}
      </div>
    );
  function go(p: string) {
    navigate(p);
    setMenu(false);
  }
  return (
    <GeographyProvider>
      <div className={'app-shell' + (sidebarCollapsed && !mobile ? ' sidebar-is-collapsed' : '')}>
        {menu && (
          <button
            className="sidebar-overlay"
            aria-label="Cerrar menú"
            onClick={() => setMenu(false)}
          />
        )}
        <aside
          id="app-navigation"
          ref={navigation}
          inert={(mobile && !menu) || undefined}
          aria-hidden={(mobile && !menu) || undefined}
          role={menu ? 'dialog' : undefined}
          aria-modal={menu || undefined}
          aria-label="Navegación principal"
          className={'sidebar ' + (menu ? 'open' : '')}
        >
          {menu && (
            <button
              className="nav-close"
              aria-label="Cerrar menú de navegación"
              onClick={() => setMenu(false)}
            >
              <X size={22} />
            </button>
          )}
          <Sidebar
            meta={meta}
            user={user}
            path={path}
            go={go}
            collapsed={sidebarCollapsed && !mobile}
            onToggleCollapse={toggleSidebar}
          />
        </aside>
        <div className="workspace" inert={(mobile && menu) || undefined}>
          <header className="topbar">
            <div className="breadcrumbs">
              <Button
                variant="ghost"
                size="icon"
                className="mobile-menu"
                ref={menuButton}
                aria-label="Abrir menú"
                aria-expanded={menu}
                aria-controls="app-navigation"
                onClick={() => setMenu(true)}
              >
                <Menu size={20} />
              </Button>
              <span>Espacio de trabajo</span>
              <ChevronRight size={14} />
              <strong>{title}</strong>
            </div>
            <div className="account">
              <Button
                variant="ghost"
                className="session-exit"
                aria-label="Cerrar sesión"
                title="Cerrar sesión"
                onClick={logout}
              >
                <LogOut size={17} aria-hidden="true" />
                <span className="session-exit-label">Cerrar sesión</span>
              </Button>
            </div>
          </header>
          <Availability />
          <main id="main-content">
            <Suspense fallback={<Loading />}>
              {path === '/users' && user.admin ? (
                <Access />
              ) : path === '/performance' ? (
                <Performance />
              ) : path === '/integrity' ? (
                <Integrity user={user} />
              ) : path === '/account' ? (
                <PasswordForm
                  user={user}
                  onComplete={() => {
                    setUser(null);
                    useToken('');
                  }}
                />
              ) : name && meta.entities[name] ? (
                <Records key={path} name={name} meta={meta} user={user} toast={setNotice} />
              ) : path === '/dossier' ? (
                <Dossier />
              ) : path.startsWith('/audit') ? (
                <Audit key={path} meta={meta} />
              ) : path === '/reports' ? (
                <Reports />
              ) : (
                <DashboardView go={go} />
              )}
            </Suspense>
            <footer className="page-footer">
              <span>Telecom · Plataforma de operaciones</span>
              <span>Oracle + MongoDB · Proyecto académico</span>
            </footer>
          </main>
        </div>
        {notice && (
          <div className="toast" role="status">
            <CheckCircle2 size={20} />
            {notice}
            <button aria-label="Cerrar aviso" onClick={() => setNotice('')}>
              <X size={15} />
            </button>
          </div>
        )}
      </div>
    </GeographyProvider>
  );
}
