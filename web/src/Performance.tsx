import { useEffect, useState } from 'react';
import TableScroll from './TableScroll';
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
export default function Performance() {
  const [data, setData] = useState<Result>(),
    [error, setError] = useState(''),
    [loading, setLoading] = useState(true),
    [volume, setVolume] = useState(60),
    [users, setUsers] = useState(10);
  async function load() {
    setLoading(true);
    setError('');
    try {
      setData(await api<Result>('/performance'));
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setLoading(false);
    }
  }
  useEffect(() => {
    void load();
  }, []);
  if (loading && !data) return <p role="status">Cargando resultados de rendimiento…</p>;
  const cells = data?.schema_version === 2 ? data.volumes.flatMap((v) => v.cells) : [];
  const selected =
    cells.find((c) => c.records_per_entity === volume && c.users === users) ?? cells[0];
  return (
    <>
      <div className="page-heading">
        <div>
          <h1>Rendimiento de la aplicación</h1>
          <p>Tiempo de respuesta, concurrencia y conservación de datos.</p>
        </div>
        <Button variant="outline" disabled={loading} onClick={() => void load()}>
          {loading ? 'Actualizando…' : 'Actualizar resultados'}
        </Button>
      </div>
      {error && (
        <p className="error-banner" role="alert">
          {error}
        </p>
      )}
      {data?.schema_version !== 2 ? (
        <section className="panel operation-card">
          <h2>Sin medición vigente</h2>
          <p>
            Las mediciones históricas no cubren la carga sostenida actual. Aquí aparecerán los
            resultados de la nueva validación cuando termine.
          </p>
        </section>
      ) : (
        <>
          <section className="panel operation-card">
            <h2>
              {!data.certification
                ? 'Calibración de recorridos'
                : !data.matrix_complete
                  ? 'Medición parcial'
                  : data.targets_passed
                    ? 'Objetivos locales cumplidos'
                    : 'Resultados para revisión'}
            </h2>
            {(!data.certification || !data.matrix_complete) && (
              <p>Este resultado todavía no acredita la matriz completa de carga sostenida.</p>
            )}
            <p>
              Medición del{' '}
              {new Date(data.started_at).toLocaleString('es-PE', { timeZone: 'America/Lima' })} al{' '}
              {new Date(data.finished_at).toLocaleString('es-PE', { timeZone: 'America/Lima' })} ·
              Hora de Lima.
            </p>
            <p>
              Todos los escenarios usan HTTP real, cuentas individuales y datos temporales. El
              calentamiento se excluye de los tiempos medidos.
            </p>
            <p>
              {data.source_unchanged
                ? 'La demostración original se conservó sin cambios.'
                : 'La comparación del origen requiere revisión.'}{' '}
              {data.volumes.every((v) => v.destinations_cleaned)
                ? 'Los destinos temporales se retiraron al terminar.'
                : ''}
            </p>
          </section>
          <section className="panel operation-card">
            <h2>Comparación de escenarios</h2>
            <TableScroll>
              <table className="records-table">
                <thead>
                  <tr>
                    <th>Registros por entidad</th>
                    <th>Usuarios</th>
                    <th>Duración medida</th>
                    <th>Peticiones</th>
                    <th>Errores inesperados</th>
                    <th>Conflictos previstos</th>
                    <th>Peticiones/s</th>
                    <th>Objetivos</th>
                  </tr>
                </thead>
                <tbody>
                  {cells.map((c) => (
                    <tr key={`${c.records_per_entity}-${c.users}`}>
                      <td>{number(c.records_per_entity)}</td>
                      <td>{c.users}</td>
                      <td>{number(c.measured_seconds)} s</td>
                      <td>{number(c.requests)}</td>
                      <td>{c.unexpected_errors}</td>
                      <td>{number(c.expected_conflicts)}</td>
                      <td>{number(c.requests_per_second)}</td>
                      <td>
                        <span className={'status-pill ' + (c.passed ? 'good' : 'bad')}>
                          {c.passed ? 'Cumple' : 'Revisar'}
                        </span>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </TableScroll>
          </section>
          {selected && (
            <section className="panel operation-card">
              <h2>Detalle por operación</h2>
              <div className="performance-filters">
                <label htmlFor="performance-volume">
                  Volumen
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
                </label>
                <label htmlFor="performance-users">
                  Usuarios simultáneos
                  <Select
                    id="performance-users"
                    value={selected.users}
                    onChange={(e) => setUsers(Number(e.target.value))}
                  >
                    {[...new Set(cells.map((c) => c.users))].map((n) => (
                      <option key={n} value={n}>
                        {n} {n === 1 ? 'usuario' : 'usuarios'}
                      </option>
                    ))}
                  </Select>
                </label>
              </div>
              <p>
                {number(selected.admission_seconds)} s de admisión de carga ·{' '}
                {selected.warmup_seconds} s de calentamiento. Auditoría:{' '}
                {selected.audit_exact
                  ? 'coincide con todas las escrituras aceptadas'
                  : 'requiere revisión'}
                . Datos del escenario:{' '}
                {selected.business_unchanged
                  ? 'conservados después del CRUD'
                  : 'requieren revisión'}
                .
              </p>
              <TableScroll>
                <table className="records-table">
                  <thead>
                    <tr>
                      <th>Operación</th>
                      <th>Muestras</th>
                      <th>Mediana</th>
                      <th>p95</th>
                      <th>p99</th>
                      <th>Máximo</th>
                      <th>Objetivo p95</th>
                      <th>Estado</th>
                    </tr>
                  </thead>
                  <tbody>
                    {selected.operations.map((r) => (
                      <tr key={r.operation}>
                        <td>{names[r.operation] ?? r.operation}</td>
                        <td>{number(r.samples)}</td>
                        <td>{number(r.p50_ms)} ms</td>
                        <td>
                          <strong>{number(r.p95_ms)} ms</strong>
                        </td>
                        <td>{number(r.p99_ms)} ms</td>
                        <td>{number(r.max_ms)} ms</td>
                        <td>≤ {number(r.target_p95_ms)} ms</td>
                        <td>
                          <span className={'status-pill ' + (r.passed ? 'good' : 'bad')}>
                            {r.passed ? 'Cumple' : 'Revisar'}
                          </span>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </TableScroll>
              <p>
                p95 es el tiempo que no superó el 95 % de las peticiones. p99 describe el 99 %. Se
                informa el número de muestras para interpretar ambos percentiles.
              </p>
            </section>
          )}
          <section className="panel operation-card">
            <h2>Alcance de la medición</h2>
            <p>
              Equipo: {data.environment.os} · {data.environment.cpu_physical} núcleos físicos /{' '}
              {data.environment.cpu_logical} lógicos · {number(data.environment.memory_gib)} GiB de
              RAM.
            </p>
            <p>
              Carga cerrada con 150 ms de pausa entre acciones. Los conflictos 409 previstos se
              separan de los errores. Con un usuario, la contención real entre dos cuentas se
              comprueba fuera del tramo medido.
            </p>
            <p>
              Estos resultados describen este equipo y estos recorridos. No representan capacidad de
              producción, disponibilidad continua ni un ensayo de saturación.
            </p>
          </section>
        </>
      )}
    </>
  );
}
