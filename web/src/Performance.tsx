import { useEffect, useMemo, useRef, useState } from 'react';
import { Activity, AlertCircle, AlertTriangle, CheckCircle2, Gauge, RefreshCw } from 'lucide-react';
import Select from './Select';
import { Button } from '@/components/ui/button';
import { api } from './api';

type Operation = {
  operation: string;
  samples: number;
  p50_ms: number;
  p95_ms: number;
  p99_ms: number;
  max_ms: number;
  unexpected: number;
  expected_409: number;
  target_p95_ms: number;
  passed: boolean;
};

type Cell = {
  users: number;
  records_per_entity: number;
  requests: number;
  unexpected_errors: number;
  expected_conflicts: number;
  requests_per_second: number;
  measured_seconds: number;
  warmup_seconds: number;
  admission_seconds: number;
  operations: Operation[];
  audit_exact: boolean;
  business_unchanged: boolean;
  passed: boolean;
  resources: {
    samples: number;
    host_cpu_percent: { p95: number };
    roles: Record<string, { rss_mib: { max: number } }>;
  };
};

type Result = {
  schema_version: number;
  state: string;
  certification: boolean;
  started_at: string;
  finished_at: string;
  source_unchanged: boolean;
  targets_passed: boolean;
  matrix_complete?: boolean;
  volumes: {
    records_per_entity: number;
    total_records: number;
    preparation_seconds: number;
    destinations_cleaned: boolean;
    cells: Cell[];
  }[];
  environment: { os: string; cpu_physical: number; cpu_logical: number; memory_gib: number };
};

const names: Record<string, string> = {
  acceso: 'Inicio de sesión',
  listado_oracle: 'Listado comercial',
  listado_mongo: 'Listado técnico',
  busqueda: 'Búsqueda de línea',
  ficha: 'Ficha de registro',
  expediente: 'Expediente de línea',
  alta_oracle: 'Crear cliente',
  edicion_oracle: 'Editar cliente',
  baja_oracle: 'Eliminar cliente',
  alta_mongo: 'Crear log técnico',
  edicion_mongo: 'Editar log técnico',
  baja_mongo: 'Eliminar log técnico',
  conflicto_oracle: 'Conflicto de cliente',
  conflicto_mongo: 'Conflicto de log',
  reporte: 'Reporte mensual',
  csv: 'Descargar CSV',
  pdf: 'Descargar PDF',
  sesion: 'Cerrar sesión de prueba',
};

const number = (value: number) => value.toLocaleString('es-PE', { maximumFractionDigits: 2 });

function formatDateTime(iso: string) {
  const date = new Date(iso);
  return Number.isNaN(date.getTime())
    ? iso
    : new Intl.DateTimeFormat('es-PE', {
        dateStyle: 'medium',
        timeStyle: 'short',
        timeZone: 'America/Lima',
      }).format(date);
}

export default function Performance() {
  const [data, setData] = useState<Result>(),
    [error, setError] = useState(''),
    [loading, setLoading] = useState(true),
    [volume, setVolume] = useState(60),
    [users, setUsers] = useState(10);

  const activeFetch = useRef<AbortController | null>(null);

  async function load() {
    activeFetch.current?.abort();
    const controller = new AbortController();
    activeFetch.current = controller;
    setLoading(true);
    setError('');
    try {
      const result = await api<Result>('/performance', { signal: controller.signal });
      if (!controller.signal.aborted) setData(result);
    } catch (e) {
      if (!controller.signal.aborted) {
        setError((e as Error).message || 'No se pudo consultar la medición.');
      }
    } finally {
      if (activeFetch.current === controller) activeFetch.current = null;
      if (!controller.signal.aborted) setLoading(false);
    }
  }

  useEffect(() => {
    void load();
    return () => activeFetch.current?.abort();
  }, []);

  const cells = useMemo(
    () => (data?.schema_version === 2 ? data.volumes.flatMap((v) => v.cells) : []),
    [data],
  );

  const selected = useMemo(
    () => cells.find((c) => c.records_per_entity === volume && c.users === users) ?? cells[0],
    [cells, volume, users],
  );

  const summary = useMemo(() => {
    if (!cells.length) return null;
    let totalRequests = 0;
    let totalUnexpected = 0;
    let passedCount = 0;
    for (const c of cells) {
      totalRequests += c.requests;
      totalUnexpected += c.unexpected_errors;
      if (c.passed) passedCount++;
    }
    return { totalRequests, totalUnexpected, passedCount };
  }, [cells]);

  const userCounts = useMemo(() => [...new Set(cells.map((c) => c.users))], [cells]);

  const verdict = useMemo(() => {
    if (!data || data.schema_version !== 2) {
      return { tone: 'empty' as const, heading: 'Sin medición vigente' };
    }
    if (!data.certification) {
      return { tone: 'warn' as const, heading: 'Calibración de recorridos' };
    }
    if (!data.matrix_complete) {
      return { tone: 'warn' as const, heading: 'Medición parcial' };
    }
    if (data.targets_passed) {
      return { tone: 'pass' as const, heading: 'Objetivos locales cumplidos' };
    }
    return { tone: 'fail' as const, heading: 'Resultados para revisión' };
  }, [data]);

  const allCleaned = Boolean(
    data?.schema_version === 2 && data.volumes.every((v) => v.destinations_cleaned),
  );

  return (
    <div className="perf-view">
      <header className="perf-heading">
        <div>
          <h1>Rendimiento de la aplicación</h1>
          <p className="perf-heading-lead">
            Tiempo de respuesta, concurrencia y conservación de datos.
          </p>
          {data?.schema_version === 2 && (
            <p className="perf-meta-line">
              Medición del <time dateTime={data.started_at}>{formatDateTime(data.started_at)}</time>{' '}
              al <time dateTime={data.finished_at}>{formatDateTime(data.finished_at)}</time> · Hora
              de Lima
            </p>
          )}
        </div>
        <Button type="button" variant="outline" disabled={loading} onClick={() => void load()}>
          <RefreshCw size={16} className={loading ? 'spin' : ''} aria-hidden="true" />
          {loading && data ? 'Actualizando…' : 'Actualizar resultados'}
        </Button>
      </header>

      {error && (
        <div className="perf-error" role="alert">
          <AlertCircle size={20} aria-hidden="true" />
          <div>
            <strong>
              {data
                ? 'No se pudieron actualizar los resultados'
                : 'No se pudo cargar la medición de rendimiento'}
            </strong>
            <p>{error}</p>
            {data && <p>Se conservan los resultados de la última consulta correcta.</p>}
          </div>
          <Button type="button" variant="outline" disabled={loading} onClick={() => void load()}>
            Reintentar
          </Button>
        </div>
      )}

      <div aria-busy={loading}>
        {loading && !data ? (
          <div className="perf-skeleton-panel" role="status" aria-label="Cargando resultados">
            <div className="perf-skeleton-bar" aria-hidden="true" />
            <div className="perf-skeleton-grid" aria-hidden="true">
              <div className="perf-skeleton-cell" />
              <div className="perf-skeleton-cell" />
              <div className="perf-skeleton-cell" />
            </div>
          </div>
        ) : data?.schema_version !== 2 ? (
          <section
            className="panel operation-card perf-overview"
            aria-labelledby="perf-verdict-title"
          >
            <div className="perf-verdict">
              <div className="perf-verdict-mark is-empty" aria-hidden="true">
                <Gauge size={20} />
              </div>
              <div className="perf-verdict-copy">
                <h2 id="perf-verdict-title">Sin medición vigente</h2>
                <p>
                  Las mediciones históricas no cubren la carga sostenida actual. Aquí aparecerán los
                  resultados de la nueva validación cuando termine.
                </p>
              </div>
            </div>
          </section>
        ) : (
          <>
            <section
              className="panel operation-card perf-overview"
              aria-labelledby="perf-verdict-title"
            >
              <div className="perf-verdict">
                <div className={`perf-verdict-mark is-${verdict.tone}`} aria-hidden="true">
                  {verdict.tone === 'pass' ? (
                    <CheckCircle2 size={20} />
                  ) : verdict.tone === 'warn' ? (
                    <Activity size={20} />
                  ) : (
                    <AlertTriangle size={20} />
                  )}
                </div>
                <div className="perf-verdict-copy">
                  <h2 id="perf-verdict-title">{verdict.heading}</h2>
                  <p>
                    {!data.certification || !data.matrix_complete
                      ? 'Este resultado todavía no acredita la matriz completa de carga sostenida. '
                      : ''}
                    HTTP real con cuentas individuales y datos temporales, excluyendo el
                    calentamiento.{' '}
                    {data.source_unchanged
                      ? 'Origen conservado sin cambios'
                      : 'Origen requiere revisión'}
                    {allCleaned ? ' y destinos temporales retirados.' : '.'}
                  </p>
                </div>
              </div>

              {summary && (
                <dl className="perf-stats">
                  <div className="perf-stat">
                    <dt>Escenarios aprobados</dt>
                    <dd className={summary.passedCount === cells.length ? 'is-pass' : 'is-fail'}>
                      {summary.passedCount} / {cells.length}
                    </dd>
                  </div>
                  <div className="perf-stat">
                    <dt>Peticiones HTTP medidas</dt>
                    <dd>{number(summary.totalRequests)}</dd>
                  </div>
                  <div className="perf-stat">
                    <dt>Errores inesperados</dt>
                    <dd className={summary.totalUnexpected === 0 ? 'is-pass' : 'is-fail'}>
                      {number(summary.totalUnexpected)}
                    </dd>
                  </div>
                </dl>
              )}
            </section>

            <section
              className="panel operation-card perf-section"
              aria-labelledby="perf-scenarios-title"
            >
              <div className="perf-section-header">
                <div>
                  <h2 id="perf-scenarios-title">Comparación de escenarios</h2>
                  <p>Haz clic en una fila para ver sus operaciones debajo.</p>
                </div>
              </div>

              <div className="perf-table-container">
                <div
                  className="perf-desktop-table"
                  tabIndex={0}
                  role="region"
                  aria-labelledby="perf-scenarios-title"
                >
                  <table className="perf-table">
                    <caption>Comparación de escenarios de carga sostenida</caption>
                    <thead>
                      <tr>
                        <th scope="col">Registros por entidad</th>
                        <th scope="col" className="perf-col-num">
                          Usuarios
                        </th>
                        <th scope="col" className="perf-col-num">
                          Duración medida
                        </th>
                        <th scope="col" className="perf-col-num">
                          Peticiones
                        </th>
                        <th scope="col" className="perf-col-num">
                          Errores inesperados
                        </th>
                        <th scope="col" className="perf-col-num">
                          Conflictos previstos
                        </th>
                        <th scope="col" className="perf-col-num">
                          Peticiones/s
                        </th>
                        <th scope="col" className="perf-col-state">
                          Objetivos
                        </th>
                      </tr>
                    </thead>
                    <tbody>
                      {cells.map((c) => {
                        const isSelected =
                          selected?.records_per_entity === c.records_per_entity &&
                          selected?.users === c.users;
                        return (
                          <tr
                            key={`${c.records_per_entity}-${c.users}`}
                            className={'perf-scenario-row' + (isSelected ? ' is-selected' : '')}
                            onClick={() => {
                              setVolume(c.records_per_entity);
                              setUsers(c.users);
                            }}
                          >
                            <td>
                              <button
                                type="button"
                                className="perf-scenario-btn"
                                aria-pressed={isSelected}
                                onClick={(e) => {
                                  e.stopPropagation();
                                  setVolume(c.records_per_entity);
                                  setUsers(c.users);
                                }}
                              >
                                {number(c.records_per_entity)}
                                <span className="sr-only">
                                  {' '}
                                  registros con {c.users} {c.users === 1 ? 'usuario' : 'usuarios'}
                                </span>
                              </button>
                            </td>
                            <td className="perf-col-num">{c.users}</td>
                            <td className="perf-col-num perf-muted-cell">
                              {number(c.measured_seconds)} s
                            </td>
                            <td className="perf-col-num">{number(c.requests)}</td>
                            <td className="perf-col-num perf-muted-cell">{c.unexpected_errors}</td>
                            <td className="perf-col-num perf-muted-cell">
                              {number(c.expected_conflicts)}
                            </td>
                            <td className="perf-col-num perf-rps-strong">
                              {number(c.requests_per_second)}
                            </td>
                            <td className="perf-col-state">
                              <span
                                className={'perf-status-text ' + (c.passed ? 'is-pass' : 'is-fail')}
                              >
                                {!c.passed && <AlertTriangle size={14} aria-hidden="true" />}
                                {c.passed ? 'Cumple' : 'Revisar'}
                              </span>
                            </td>
                          </tr>
                        );
                      })}
                    </tbody>
                  </table>
                </div>

                <ul className="perf-mobile-list" role="list">
                  {cells.map((c) => {
                    const isSelected =
                      selected?.records_per_entity === c.records_per_entity &&
                      selected?.users === c.users;
                    return (
                      <li
                        key={`${c.records_per_entity}-${c.users}`}
                        className={'perf-mobile-item' + (isSelected ? ' is-selected' : '')}
                      >
                        <div className="perf-mobile-top">
                          <span className="perf-mobile-title">
                            {number(c.records_per_entity)} registros · {c.users}{' '}
                            {c.users === 1 ? 'usuario' : 'usuarios'}
                          </span>
                          <span
                            className={'perf-status-text ' + (c.passed ? 'is-pass' : 'is-fail')}
                          >
                            {!c.passed && <AlertTriangle size={14} aria-hidden="true" />}
                            {c.passed ? 'Cumple' : 'Revisar'}
                          </span>
                        </div>
                        <dl className="perf-mobile-dl">
                          <div>
                            <dt>Peticiones/s</dt>
                            <dd>{number(c.requests_per_second)}</dd>
                          </div>
                          <div>
                            <dt>Peticiones</dt>
                            <dd>{number(c.requests)}</dd>
                          </div>
                          <div>
                            <dt>Errores inesperados</dt>
                            <dd>{c.unexpected_errors}</dd>
                          </div>
                          <div>
                            <dt>Conflictos previstos</dt>
                            <dd>{number(c.expected_conflicts)}</dd>
                          </div>
                        </dl>
                        {!isSelected && (
                          <Button
                            type="button"
                            variant="outline"
                            size="sm"
                            className="perf-mobile-select-btn"
                            onClick={() => {
                              setVolume(c.records_per_entity);
                              setUsers(c.users);
                            }}
                          >
                            Ver detalle
                          </Button>
                        )}
                      </li>
                    );
                  })}
                </ul>
              </div>
            </section>

            {selected && (
              <section
                className="panel operation-card perf-section"
                aria-labelledby="perf-detail-title"
              >
                <div className="perf-section-header">
                  <div>
                    <h2 id="perf-detail-title">Detalle por operación</h2>
                    <p>
                      {number(selected.admission_seconds)} s medidos · {selected.warmup_seconds} s
                      calentamiento
                      {selected.resources?.host_cpu_percent?.p95 !== undefined
                        ? ` · CPU p95 ${number(selected.resources.host_cpu_percent.p95)} %`
                        : ''}
                      {' · '}
                      {selected.audit_exact ? 'Auditoría exacta' : 'Auditoría por revisar'}
                      {' · '}
                      {selected.business_unchanged ? 'Datos conservados' : 'Datos por revisar'}
                    </p>
                  </div>
                  <div className="perf-selects">
                    <div className="perf-select-field">
                      <label htmlFor="performance-volume">Volumen</label>
                      <Select
                        id="performance-volume"
                        value={selected.records_per_entity}
                        onChange={(e) => setVolume(Number(e.target.value))}
                      >
                        {data.volumes.map((v) => (
                          <option key={v.records_per_entity} value={v.records_per_entity}>
                            {number(v.records_per_entity)} registros por entidad
                          </option>
                        ))}
                      </Select>
                    </div>
                    <div className="perf-select-field">
                      <label htmlFor="performance-users">Usuarios simultáneos</label>
                      <Select
                        id="performance-users"
                        value={selected.users}
                        onChange={(e) => setUsers(Number(e.target.value))}
                      >
                        {userCounts.map((n) => (
                          <option key={n} value={n}>
                            {n} {n === 1 ? 'usuario' : 'usuarios'}
                          </option>
                        ))}
                      </Select>
                    </div>
                  </div>
                </div>

                <div className="perf-table-container">
                  <div
                    className="perf-desktop-table"
                    tabIndex={0}
                    role="region"
                    aria-labelledby="perf-detail-title"
                  >
                    <table className="perf-table">
                      <caption>
                        Tiempos de respuesta por operación del escenario seleccionado
                      </caption>
                      <thead>
                        <tr>
                          <th scope="col">Operación</th>
                          <th scope="col" className="perf-col-num">
                            Muestras
                          </th>
                          <th scope="col" className="perf-col-num">
                            Mediana
                          </th>
                          <th scope="col" className="perf-col-num">
                            p95
                          </th>
                          <th scope="col" className="perf-col-num">
                            p99
                          </th>
                          <th scope="col" className="perf-col-num">
                            Máximo
                          </th>
                          <th scope="col" className="perf-col-num">
                            Objetivo p95
                          </th>
                          <th scope="col" className="perf-col-state">
                            Estado
                          </th>
                        </tr>
                      </thead>
                      <tbody>
                        {selected.operations.map((r) => (
                          <tr key={r.operation}>
                            <td>{names[r.operation] ?? r.operation}</td>
                            <td className="perf-col-num perf-muted-cell">{number(r.samples)}</td>
                            <td className="perf-col-num perf-muted-cell">{number(r.p50_ms)} ms</td>
                            <td className="perf-col-num">
                              <strong className={'perf-p95-value' + (r.passed ? '' : ' is-fail')}>
                                {number(r.p95_ms)} ms
                              </strong>
                            </td>
                            <td className="perf-col-num perf-muted-cell">{number(r.p99_ms)} ms</td>
                            <td className="perf-col-num perf-muted-cell">{number(r.max_ms)} ms</td>
                            <td className="perf-col-num perf-muted-cell">
                              ≤ {number(r.target_p95_ms)} ms
                            </td>
                            <td className="perf-col-state">
                              <span
                                className={'perf-status-text ' + (r.passed ? 'is-pass' : 'is-fail')}
                              >
                                {!r.passed && <AlertTriangle size={14} aria-hidden="true" />}
                                {r.passed ? 'Cumple' : 'Revisar'}
                              </span>
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>

                  <ul className="perf-mobile-list" role="list">
                    {selected.operations.map((r) => (
                      <li key={r.operation} className="perf-mobile-item">
                        <div className="perf-mobile-top">
                          <span className="perf-mobile-title">
                            {names[r.operation] ?? r.operation}
                          </span>
                          <span
                            className={'perf-status-text ' + (r.passed ? 'is-pass' : 'is-fail')}
                          >
                            {!r.passed && <AlertTriangle size={14} aria-hidden="true" />}
                            {r.passed ? 'Cumple' : 'Revisar'}
                          </span>
                        </div>
                        <dl className="perf-mobile-dl">
                          <div>
                            <dt>p95 (objetivo ≤ {number(r.target_p95_ms)} ms)</dt>
                            <dd>
                              <strong className={'perf-p95-value' + (r.passed ? '' : ' is-fail')}>
                                {number(r.p95_ms)} ms
                              </strong>
                            </dd>
                          </div>
                          <div>
                            <dt>Mediana / p99</dt>
                            <dd>
                              {number(r.p50_ms)} ms / {number(r.p99_ms)} ms
                            </dd>
                          </div>
                          <div>
                            <dt>Máximo</dt>
                            <dd>{number(r.max_ms)} ms</dd>
                          </div>
                          <div>
                            <dt>Muestras</dt>
                            <dd>{number(r.samples)}</dd>
                          </div>
                        </dl>
                      </li>
                    ))}
                  </ul>
                </div>

                <div className="perf-section-footer">
                  <p>
                    p95 es el tiempo que no superó el 95 % de las peticiones y p99 describe el 99 %.
                    Se informa el número de muestras para interpretar ambos percentiles.
                  </p>
                </div>
              </section>
            )}

            <section className="perf-scope" aria-labelledby="perf-scope-title">
              <h2 id="perf-scope-title">Alcance de la medición</h2>
              <p className="perf-scope-hw">
                {data.environment.os} · {data.environment.cpu_physical} núcleos físicos /{' '}
                {data.environment.cpu_logical} lógicos · {number(data.environment.memory_gib)} GiB
                de RAM
              </p>
              <p>
                Carga cerrada con 150 ms de pausa entre acciones; los conflictos 409 previstos se
                separan de los errores. Estos resultados describen este equipo y estos recorridos,
                no capacidad de producción ni un ensayo de saturación.
              </p>
            </section>
          </>
        )}
      </div>
    </div>
  );
}
