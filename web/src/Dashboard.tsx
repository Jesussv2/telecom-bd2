import { useEffect, useState } from 'react';
import {
  Activity,
  AlertCircle,
  ArrowRight,
  ClipboardList,
  FolderOpen,
  LoaderCircle,
  Network,
  Radio,
  RefreshCw,
  Signal,
} from 'lucide-react';
import { Button } from '@/components/ui/button';
import { api, human, lima, type Dashboard as DashboardData, type Row } from './api';

const pendingPath = '/module/SOLICITUD_ATENCION?status=PENDIENTE';
const historicalPath = '/module/eventos_red?status=CRITICA';
function State({ value }: { value: unknown }) {
  return (
    <span className={'status-pill ' + (value === 'CERRADA' ? 'good' : 'neutral')}>
      <i aria-hidden="true" />
      {human(value) || 'Sin estado'}
    </span>
  );
}
function opened(value: unknown) {
  return typeof value === 'string' && !Number.isNaN(new Date(value).getTime())
    ? lima(value)
    : 'Sin fecha registrada';
}

export default function Dashboard({ go }: { go: (path: string) => void }) {
  const [data, setData] = useState<DashboardData>(),
    [loading, setLoading] = useState(true),
    [error, setError] = useState(''),
    [revision, setRevision] = useState(0),
    [readAt, setReadAt] = useState<Date>();
  useEffect(() => {
    const controller = new AbortController();
    let active = true;
    setLoading(true);
    setError('');
    api<DashboardData>('/dashboard', { signal: controller.signal })
      .then((result) => {
        if (active) {
          setData(result);
          setReadAt(new Date());
        }
      })
      .catch((reason) => {
        if (active)
          setError(
            reason instanceof Error
              ? reason.message
              : 'No se pudo consultar el resumen. Vuelve a intentarlo.',
          );
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
      controller.abort();
    };
  }, [revision]);
  const retry = () => setRevision((value) => value + 1);
  const number = (value: number | undefined) => new Intl.NumberFormat('es-PE').format(value ?? 0);
  const inventoryNumber = (value: number | undefined) =>
    (value ?? 0) >= 10000
      ? new Intl.NumberFormat('es-PE', { notation: 'compact', maximumFractionDigits: 1 }).format(
          value ?? 0,
        )
      : number(value);
  const time = readAt
    ? new Intl.DateTimeFormat('es-PE', {
        hour: '2-digit',
        minute: '2-digit',
        second: '2-digit',
        timeZone: 'America/Lima',
      }).format(readAt)
    : '';
  function detail(row: Row) {
    go(
      '/module/SOLICITUD_ATENCION?' +
        new URLSearchParams({ q: String(row.codigo ?? ''), view: String(row.id_solicitud) }),
    );
  }
  function line(row: Row) {
    return (
      <span className="dash-line">
        {row.numero_linea ? 'Línea ' + row.numero_linea : 'Línea ID ' + String(row.id_linea ?? '—')}
      </span>
    );
  }
  return (
    <div className="operations-dashboard">
      <header className="dash-heading">
        <div>
          <h1>Resumen general</h1>
          <p>Atención de clientes e infraestructura de red.</p>
          <p className="dash-freshness" role="status" aria-live="polite">
            {loading ? (
              <>
                <LoaderCircle size={14} className="spin" aria-hidden="true" />
                {data ? 'Actualizando resumen…' : 'Consultando resumen…'}
              </>
            ) : readAt ? (
              <>
                Última consulta: <time dateTime={readAt.toISOString()}>{time}</time> · Lima
              </>
            ) : error ? (
              'Consulta no completada.'
            ) : (
              'Resumen disponible.'
            )}
          </p>
        </div>
        <div className="dash-heading-actions">
          <Button variant="outline" onClick={() => go('/dossier')}>
            <FolderOpen size={17} />
            Consultar expediente
          </Button>
          <Button variant="outline" onClick={retry} disabled={loading}>
            <RefreshCw size={17} className={loading ? 'spin' : ''} />
            {loading ? 'Actualizando…' : 'Actualizar'}
          </Button>
        </div>
      </header>
      {error && (
        <div className="dash-error" role="alert">
          <AlertCircle size={21} aria-hidden="true" />
          <div>
            <strong>
              {data ? 'No se pudo actualizar el resumen' : 'No se pudo cargar el resumen'}
            </strong>
            <p>{error}</p>
            {data && <p>Se conservan los datos de la última consulta correcta.</p>}
          </div>
          <Button variant="outline" onClick={retry} disabled={loading}>
            Reintentar
          </Button>
        </div>
      )}
      <div className="dash-content" aria-busy={loading}>
        {loading && !data && (
          <div className="dash-loading" aria-hidden="true">
            <div />
            <div />
          </div>
        )}
        {data && (
          <>
            <div className="dash-primary-grid">
              <section className="dash-attention" aria-labelledby="dash-attention-title">
                <div className="dash-section-heading">
                  <div>
                    <h2 id="dash-attention-title">Atención de clientes</h2>
                    <p>Solicitudes registradas por estado.</p>
                  </div>
                  <ClipboardList size={22} aria-hidden="true" />
                </div>
                <div className="dash-attention-summary">
                  <div>
                    <strong>{number(data.pending)}</strong>
                    <span>pendientes</span>
                    <small>Abiertas o en proceso</small>
                  </div>
                  <dl>
                    <div>
                      <dt>En total</dt>
                      <dd>{number(data.counts.SOLICITUD_ATENCION)}</dd>
                    </div>
                    <div>
                      <dt>Cerradas</dt>
                      <dd>
                        {number(Math.max(0, (data.counts.SOLICITUD_ATENCION ?? 0) - data.pending))}
                      </dd>
                    </div>
                  </dl>
                </div>
                <Button className="dash-pending-action" onClick={() => go(pendingPath)}>
                  Ver pendientes
                  <ArrowRight size={17} />
                </Button>
              </section>
              <section className="dash-infrastructure" aria-labelledby="dash-infra-title">
                <div className="dash-section-heading">
                  <div>
                    <h2 id="dash-infra-title">Infraestructura de red</h2>
                    <p>Inventario de recursos registrados.</p>
                  </div>
                  <Radio size={22} aria-hidden="true" />
                </div>
                <div className="dash-inventory">
                  {[
                    { label: 'Estaciones base', key: 'ESTACION_BASE', Icon: Radio },
                    { label: 'Antenas', key: 'ANTENA', Icon: Signal },
                    { label: 'Equipos', key: 'EQUIPO', Icon: Network },
                  ].map(({ label, key, Icon }) => (
                    <button key={key} onClick={() => go('/module/' + key)}>
                      <Icon size={20} aria-hidden="true" />
                      <strong
                        className={
                          (data.counts[key] ?? 0) >= 10000 ? 'dash-compact-number' : undefined
                        }
                        title={number(data.counts[key])}
                      >
                        {inventoryNumber(data.counts[key])}
                      </strong>
                      <span>{label}</span>
                      <span className="sr-only">Ver inventario</span>
                      <ArrowRight size={16} aria-hidden="true" />
                    </button>
                  ))}
                </div>
                <p className="dash-inventory-note">
                  Selecciona un recurso para consultar su inventario.
                </p>
              </section>
            </div>
            <section className="dash-network-history" aria-labelledby="dash-history-title">
              <Activity size={22} aria-hidden="true" />
              <div>
                <h2 id="dash-history-title">
                  Eventos críticos históricos <span>{number(data.critical)}</span>
                </h2>
                <p>Registros de severidad crítica acumulados en el historial.</p>
              </div>
              <Button variant="outline" onClick={() => go(historicalPath)}>
                Ver histórico
                <ArrowRight size={17} />
              </Button>
            </section>
            <section className="dash-recent" aria-labelledby="dash-recent-title">
              <div className="dash-section-heading">
                <div>
                  <h2 id="dash-recent-title">Solicitudes recientes</h2>
                  <p>Por fecha de apertura · Incluye solicitudes cerradas.</p>
                </div>
                <Button variant="ghost" onClick={() => go('/module/SOLICITUD_ATENCION')}>
                  Ver todas
                  <ArrowRight size={17} />
                </Button>
              </div>
              {data.recent.length === 0 ? (
                <div className="dash-empty">
                  <ClipboardList size={27} aria-hidden="true" />
                  <h3>Aún no hay solicitudes registradas</h3>
                  <p>Las solicitudes aparecerán aquí después de registrarlas.</p>
                  <Button variant="outline" onClick={() => go('/module/SOLICITUD_ATENCION')}>
                    Ir a solicitudes
                  </Button>
                </div>
              ) : (
                <>
                  <div className="dash-desktop-recent">
                    <table>
                      <thead>
                        <tr>
                          <th>Solicitud / línea</th>
                          <th>Apertura</th>
                          <th>Prioridad</th>
                          <th>Estado</th>
                          <th>
                            <span className="sr-only">Acción</span>
                          </th>
                        </tr>
                      </thead>
                      <tbody>
                        {data.recent.map((row) => (
                          <tr key={String(row.id_solicitud)}>
                            <td>
                              <button className="dash-record" onClick={() => detail(row)}>
                                {String(row.codigo ?? '—')}
                              </button>
                              {line(row)}
                            </td>
                            <td>{opened(row.fecha_apertura)}</td>
                            <td>
                              <span className={'priority ' + String(row.prioridad).toLowerCase()}>
                                {human(row.prioridad)}
                              </span>
                            </td>
                            <td>
                              <State value={row.estado} />
                            </td>
                            <td>
                              <Button
                                variant="ghost"
                                onClick={() => detail(row)}
                                aria-label={'Ver ficha ' + row.codigo}
                              >
                                Ver ficha
                                <ArrowRight size={16} />
                              </Button>
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                  <div className="dash-mobile-recent">
                    {data.recent.map((row) => (
                      <article className="dash-mobile-request" key={String(row.id_solicitud)}>
                        <div className="dash-request-title">
                          <button className="dash-record" onClick={() => detail(row)}>
                            {String(row.codigo ?? '—')}
                          </button>
                          <State value={row.estado} />
                        </div>
                        <div className="dash-request-context">
                          {line(row)}
                          <span>Prioridad {human(row.prioridad).toLowerCase()}</span>
                        </div>
                        <div className="dash-request-footer">
                          <span>Apertura: {opened(row.fecha_apertura)}</span>
                          <Button
                            variant="ghost"
                            onClick={() => detail(row)}
                            aria-label={'Ver ficha ' + row.codigo}
                          >
                            Ver ficha
                            <ArrowRight size={16} />
                          </Button>
                        </div>
                      </article>
                    ))}
                  </div>
                </>
              )}
            </section>
            <section className="dash-commercial" aria-label="Base comercial registrada">
              <p>Base comercial registrada</p>
              <div>
                <button onClick={() => go('/module/CLIENTE')}>
                  <strong>{number(data.counts.CLIENTE)}</strong> clientes
                  <ArrowRight size={16} />
                </button>
                <button onClick={() => go('/module/LINEA')}>
                  <strong>{number(data.counts.LINEA)}</strong> líneas de servicio
                  <ArrowRight size={16} />
                </button>
              </div>
            </section>
          </>
        )}
      </div>
    </div>
  );
}
