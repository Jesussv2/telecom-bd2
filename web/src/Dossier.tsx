import TableScroll from './TableScroll';
import { useEffect, useState, type FormEvent } from 'react';
import {
  Search,
  FolderOpen,
  LoaderCircle,
  Signal,
  Users,
  CreditCard,
  Radio,
  ClipboardList,
  Check,
  ChevronDown,
} from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { api, display, displayName, human, type Row } from './api';

type Line = {
  id: number;
  numero: string;
  cliente: string;
  tipo_documento: string;
  documento: string;
  plan: string;
  estado: string;
};
function Status({ value }: { value: unknown }) {
  const text = String(value ?? '');
  return (
    <span
      className={
        'status-pill ' +
        (['ACTIVA', 'ACTIVO', 'REGISTRADO', 'CERRADA', 'EXITOSA'].includes(text)
          ? 'good'
          : ['BAJA', 'ANULADO', 'FALLIDA'].includes(text)
            ? 'bad'
            : 'neutral')
      }
    >
      <i />
      {human(text)}
    </span>
  );
}
const sections = [
  ['servicio', 'Servicio y pagos', CreditCard],
  ['consumo', 'Consumo', Signal],
  ['conexiones', 'Conexiones', Radio],
  ['atencion', 'Atención', ClipboardList],
] as const;

export default function Dossier() {
  const [query, setQuery] = useState(''),
    [open, setOpen] = useState(false),
    [rows, setRows] = useState<Line[]>([]),
    [selected, setSelected] = useState<Line>(),
    [page, setPage] = useState(0),
    [more, setMore] = useState(false),
    [active, setActive] = useState(-1),
    [searching, setSearching] = useState(false),
    [searchError, setSearchError] = useState(''),
    [retry, setRetry] = useState(0);
  const [data, setData] = useState<Row>(),
    [loading, setLoading] = useState(false),
    [error, setError] = useState(''),
    [tab, setTab] = useState('servicio');
  useEffect(() => {
    if (!open) return;
    let current = true;
    const controller = new AbortController();
    setSearching(true);
    setSearchError('');
    const timer = setTimeout(() => {
      api<{ rows: Line[]; more: boolean }>(
        '/lines/search?' + new URLSearchParams({ q: query, page: String(page) }),
        { signal: controller.signal },
      )
        .then((result) => {
          if (current) {
            setRows((old) => (page ? [...old, ...result.rows] : result.rows));
            setMore(result.more);
            setActive(page ? -1 : result.rows.length ? 0 : -1);
          }
        })
        .catch((e) => {
          if (current) setSearchError(e.message);
        })
        .finally(() => {
          if (current) setSearching(false);
        });
    }, 250);
    return () => {
      current = false;
      clearTimeout(timer);
      controller.abort();
    };
  }, [query, page, open, retry]);
  function choose(line: Line) {
    setSelected(line);
    setQuery(line.numero);
    setOpen(false);
    setError('');
    setData(undefined);
    setTab('servicio');
  }
  async function consult(e?: FormEvent) {
    e?.preventDefault();
    if (!selected || loading) return;
    setLoading(true);
    setError('');
    setData(undefined);
    try {
      setData(await api<Row>('/lines/' + selected.id + '/dossier'));
      setTab('servicio');
      requestAnimationFrame(() =>
        document.getElementById('dossier-result')?.focus({ preventScroll: true }),
      );
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setLoading(false);
    }
  }
  const list = (key: string) => (Array.isArray(data?.[key]) ? (data![key] as Row[]) : []);
  return (
    <>
      <div className="page-heading">
        <div>
          <span className="eyebrow">SERVICIO Y ATENCIÓN</span>
          <h1>Expediente de línea</h1>
          <p>Encuentra un servicio y consulta su información comercial y su historial técnico.</p>
        </div>
      </div>
      <form className="panel line-search-panel" onSubmit={consult}>
        <div
          className="line-search-field"
          onBlur={(e) => {
            if (!e.currentTarget.contains(e.relatedTarget)) setOpen(false);
          }}
        >
          <label htmlFor="dossier-line">Buscar línea de servicio</label>
          <div className="line-search-input">
            <Search size={18} />
            <Input
              id="dossier-line"
              role="combobox"
              aria-autocomplete="list"
              aria-expanded={open}
              aria-controls={open ? 'line-results' : undefined}
              aria-activedescendant={
                open && !searching && rows[active] ? 'line-option-' + rows[active].id : undefined
              }
              aria-describedby="line-search-help"
              autoComplete="off"
              disabled={loading}
              value={query}
              placeholder="Número, nombre del cliente o documento"
              onFocus={() => {
                setPage(0);
                setRows([]);
                setOpen(true);
              }}
              onChange={(e) => {
                setQuery(e.target.value);
                setSelected(undefined);
                setData(undefined);
                setError('');
                setRows([]);
                setPage(0);
                setActive(-1);
                setOpen(true);
              }}
              onKeyDown={(e) => {
                if (e.key === 'Escape') {
                  e.preventDefault();
                  setOpen(false);
                } else if (e.key === 'ArrowDown' || e.key === 'ArrowUp') {
                  e.preventDefault();
                  if (!open) {
                    setOpen(true);
                    return;
                  }
                  const next = Math.max(
                    0,
                    Math.min(rows.length - 1, active + (e.key === 'ArrowDown' ? 1 : -1)),
                  );
                  setActive(next);
                  document
                    .getElementById('line-option-' + rows[next]?.id)
                    ?.scrollIntoView({ block: 'nearest' });
                } else if (e.key === 'Enter' && open) {
                  e.preventDefault();
                  if (!searching && rows[active]) choose(rows[active]);
                }
              }}
            />
            {searching && open ? (
              <LoaderCircle size={16} className="spin" />
            ) : (
              <ChevronDown size={16} />
            )}
          </div>
          {open && (
            <div className="line-results-popup">
              <div className="line-search-caption" role="status">
                {searching
                  ? 'Buscando líneas…'
                  : searchError
                    ? 'No se pudo completar la búsqueda'
                    : rows.length
                      ? `${rows.length}${more ? ' o más' : ''} líneas encontradas`
                      : 'No encontramos líneas con ese dato'}
              </div>
              {searchError ? (
                <div className="reference-message" role="alert">
                  {searchError}
                  <button type="button" onClick={() => setRetry((v) => v + 1)}>
                    Reintentar búsqueda
                  </button>
                </div>
              ) : (
                <>
                  <div
                    id="line-results"
                    role="listbox"
                    aria-label="Líneas encontradas"
                    aria-busy={searching}
                  >
                    {!searching &&
                      rows.map((row, index) => (
                        <div
                          id={'line-option-' + row.id}
                          role="option"
                          aria-selected={selected?.id === row.id}
                          data-active={index === active}
                          key={row.id}
                          onMouseDown={(e) => e.preventDefault()}
                          onMouseEnter={() => setActive(index)}
                          onClick={() => choose(row)}
                        >
                          <div>
                            <strong>{row.numero}</strong>
                            <span>{displayName(row.cliente)}</span>
                            <small>
                              {row.plan} · {human(row.estado)}
                            </small>
                          </div>
                          {selected?.id === row.id && <Check size={16} />}
                        </div>
                      ))}
                  </div>
                  {!searching && !rows.length && (
                    <p className="reference-message">Prueba con otro número, nombre o documento.</p>
                  )}
                  {more && !searching && (
                    <button
                      type="button"
                      className="line-load-more"
                      onClick={() => setPage((v) => v + 1)}
                    >
                      Mostrar más resultados
                    </button>
                  )}
                </>
              )}
            </div>
          )}
          <small id="line-search-help">
            Busca por teléfono, cliente o documento. Usa ↑ ↓ y Enter para seleccionar.
          </small>
        </div>
        <Button type="submit" disabled={!selected || loading}>
          {loading ? <LoaderCircle className="spin" size={16} /> : <Search size={16} />}{' '}
          {loading ? 'Consultando…' : 'Consultar expediente'}
        </Button>
      </form>
      {selected && !data && !loading && (
        <p className="line-selected" role="status">
          <Check size={16} />
          <span>
            <strong>{selected.numero}</strong> · {displayName(selected.cliente)} · {selected.plan} ·{' '}
            {human(selected.estado)}
          </span>
        </p>
      )}
      {error && (
        <div className="error-banner" role="alert">
          <span>{error}</span>
          <Button variant="outline" onClick={() => void consult()}>
            Reintentar consulta
          </Button>
        </div>
      )}
      {loading ? (
        <div className="empty-state" role="status">
          <LoaderCircle className="spin" size={30} />
          <h2>Consultando expediente</h2>
          <p>Reuniendo la información comercial y los registros técnicos de {selected?.numero}.</p>
        </div>
      ) : data ? (
        <>
          <section
            className="panel dossier-hero"
            id="dossier-result"
            tabIndex={-1}
            aria-label={'Expediente de ' + String(data.linea)}
          >
            <div className="person-avatar">
              <Users size={24} />
            </div>
            <div>
              <span>CLIENTE Y SERVICIO</span>
              <h2>{displayName(String(data.cliente))}</h2>
              <p>
                <strong>{String(data.linea)}</strong> · {String(data.plan)}
              </p>
              <p>
                {String(data.tipo_documento)} {String(data.documento)}
              </p>
            </div>
            <div className="dossier-plan">
              <Status value={data.estado} />
              <strong>
                {display('precio_pactado', data.precio_pactado)}
                <small> / mes pactado</small>
              </strong>
            </div>
          </section>
          <section className="panel">
            <nav
              className="module-tabs dossier-tabs"
              role="tablist"
              aria-label="Secciones del expediente"
            >
              {sections.map(([key, title, Icon], index) => (
                <button
                  key={key}
                  id={'dossier-tab-' + key}
                  role="tab"
                  type="button"
                  aria-selected={tab === key}
                  aria-controls="dossier-panel"
                  tabIndex={tab === key ? 0 : -1}
                  className={tab === key ? 'active' : ''}
                  onClick={() => setTab(key)}
                  onKeyDown={(e) => {
                    if (['ArrowLeft', 'ArrowRight', 'Home', 'End'].includes(e.key)) {
                      e.preventDefault();
                      const next =
                        e.key === 'Home'
                          ? 0
                          : e.key === 'End'
                            ? 3
                            : (index + (e.key === 'ArrowRight' ? 1 : 3)) % 4;
                      setTab(sections[next][0]);
                      document.getElementById('dossier-tab-' + sections[next][0])?.focus();
                    }
                  }}
                >
                  <Icon size={16} />
                  {title}
                </button>
              ))}
            </nav>
            <div
              className="dossier-content"
              id="dossier-panel"
              role="tabpanel"
              aria-labelledby={'dossier-tab-' + tab}
              tabIndex={0}
            >
              {tab === 'servicio' ? (
                <>
                  <h2>Servicio contratado</h2>
                  <dl className="dossier-facts">
                    <div>
                      <dt>Contrato</dt>
                      <dd>{String(data.contrato)}</dd>
                    </div>
                    <div>
                      <dt>Estado del contrato</dt>
                      <dd>
                        <Status value={data.estado_contrato} />
                      </dd>
                    </div>
                    <div>
                      <dt>Fecha de inicio</dt>
                      <dd>{display('fecha_inicio', data.fecha_inicio)}</dd>
                    </div>
                    <div>
                      <dt>Fecha de fin</dt>
                      <dd>{display('fecha_fin', data.fecha_fin)}</dd>
                    </div>
                  </dl>
                  <h3>Pagos recientes</h3>
                  <p>
                    Hasta los últimos 20 pagos registrados. Los anulados se muestran con su estado.
                  </p>
                  {list('pagos').length ? (
                    <TableScroll>
                      <table className="records-table">
                        <thead>
                          <tr>
                            <th>Operación</th>
                            <th>Fecha</th>
                            <th>Periodo</th>
                            <th>Monto</th>
                            <th>Estado</th>
                          </tr>
                        </thead>
                        <tbody>
                          {list('pagos').map((row, i) => (
                            <tr key={i}>
                              <td>{String(row.operacion)}</td>
                              <td>{display('fecha_pago', row.fecha_pago)}</td>
                              <td>{String(row.periodo)}</td>
                              <td>{display('monto', row.monto)}</td>
                              <td>
                                <Status value={row.estado} />
                              </td>
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </TableScroll>
                  ) : (
                    <p className="dossier-section-empty">
                      Esta línea todavía no tiene pagos registrados.
                    </p>
                  )}
                </>
              ) : tab === 'consumo' ? (
                <>
                  <h2>Consumo acumulado</h2>
                  <p>Totales del historial registrado por servicio y unidad.</p>
                  <div className="consumption-grid">
                    {list('consumo_por_servicio').map((r, i) => (
                      <article key={i}>
                        <Signal size={21} />
                        <span>{human((r._id as Row).servicio)}</span>
                        <strong>
                          {String(r.total ?? '—')}{' '}
                          <small>{String((r._id as Row).unidad ?? '—')}</small>
                        </strong>
                      </article>
                    ))}
                  </div>
                  {!list('consumo_por_servicio').length && (
                    <p className="dossier-section-empty">
                      Esta línea todavía no tiene consumos registrados.
                    </p>
                  )}
                </>
              ) : tab === 'conexiones' ? (
                <>
                  <h2>Conexiones recientes</h2>
                  <p>Hasta las últimas 20 conexiones registradas.</p>
                  {list('conexiones').length ? (
                    <TableScroll>
                      <table className="records-table">
                        <thead>
                          <tr>
                            <th>Inicio</th>
                            <th>Antena</th>
                            <th>Tecnología</th>
                            <th>Resultado</th>
                          </tr>
                        </thead>
                        <tbody>
                          {list('conexiones').map((r, i) => (
                            <tr key={i}>
                              <td>{display('inicio', r.inicio)}</td>
                              <td>{String(r.antena)}</td>
                              <td>{String(r.tecnologia)}</td>
                              <td>
                                <Status value={r.resultado} />
                              </td>
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </TableScroll>
                  ) : (
                    <p className="dossier-section-empty">
                      Esta línea todavía no tiene conexiones registradas.
                    </p>
                  )}
                </>
              ) : (
                <>
                  <h2>Solicitudes de atención</h2>
                  <div className="requests-inline">
                    {list('solicitudes').map((r, i) => (
                      <div key={i}>
                        <strong>{String(r.codigo)}</strong>
                        <Status value={r.estado} />
                      </div>
                    ))}
                  </div>
                  {!list('solicitudes').length && (
                    <p className="dossier-section-empty">
                      No hay solicitudes de atención para esta línea.
                    </p>
                  )}
                  <h3>Informes técnicos recientes</h3>
                  <div className="timeline">
                    {list('informes').map((r, i) => (
                      <article key={i}>
                        <i />
                        <small>{display('fecha', r.fecha)}</small>
                        <h4>{String(r.diagnostico)}</h4>
                        <p>
                          {String(
                            list('solicitudes').find((s) => s.id === r.id_solicitud)?.codigo ??
                              'Solicitud no disponible',
                          )}
                        </p>
                      </article>
                    ))}
                  </div>
                  {!list('informes').length && (
                    <p className="dossier-section-empty">No hay informes técnicos registrados.</p>
                  )}
                </>
              )}
            </div>
          </section>
        </>
      ) : (
        !error && (
          <section className="empty-state dossier-empty">
            <FolderOpen size={38} />
            <h2>Un servicio, toda su historia</h2>
            <p>Busca y selecciona una línea para consultar su expediente.</p>
            <div className="dossier-preview">
              {sections.map(([key, title, Icon]) => (
                <span key={key}>
                  <Icon size={20} />
                  {title}
                </span>
              ))}
            </div>
          </section>
        )
      )}
    </>
  );
}
