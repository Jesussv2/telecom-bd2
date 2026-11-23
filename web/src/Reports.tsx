import TableScroll from './TableScroll';
import Select from './Select';
import { useEffect, useMemo, useRef, useState, type FormEvent } from 'react';
import {
  BarChart3,
  Download,
  FileText,
  LoaderCircle,
  RefreshCw,
  ChevronLeft,
  ChevronRight,
} from 'lucide-react';
import { Button } from '@/components/ui/button';
import { api, apiFile, ApiError, displayName, human, lima, type Json } from './api';
import { GeoPicker, geoPrefix, emptyGeo, type GeoSelection } from './Geography';
import ReferenceSelect from './ReferenceSelect';
import { exactNumber } from './numbers';

type Options = Record<
  string,
  { title: string; states: string[]; default: string; geography: boolean }
>;
type Report = {
  kind: string;
  title: string;
  columns: { key: string; label: string }[];
  rows: Record<string, Json>[];
  total: number;
  summary: { label: string; value: string | number; unit?: string }[];
  groups: { label: string; value: number }[];
  description: string;
  filters: { month: string; state: string; geo: string; station: number | null };
  generated_at: string;
};
function metric(value: string | number, unit?: string) {
  return unit === 'PEN'
    ? new Intl.NumberFormat('es-PE', { style: 'currency', currency: 'PEN' }).format(Number(value))
    : exactNumber(value) + (unit ? ' ' + unit : '');
}
function cell(key: string, value: Json) {
  if (value === null || value === undefined) return '—';
  if (key === 'cliente') return displayName(String(value));
  if (key === 'fecha') return lima(String(value));
  if (key === 'monto') return metric(String(value), 'PEN');
  if (['estado', 'medio', 'servicio', 'tipo', 'severidad', 'prioridad', 'categoria'].includes(key))
    return human(value);
  return String(value);
}
function message(error: unknown) {
  return error instanceof ApiError && Object.keys(error.errors).length
    ? Object.values(error.errors).join(' ')
    : error instanceof TypeError
      ? 'No se pudo conectar con el servidor local. Abre Abrir-Web.cmd y vuelve a intentarlo.'
      : (error as Error).message;
}

export default function Reports() {
  const [options, setOptions] = useState<Options>({}),
    [kind, setKind] = useState('pagos'),
    [month, setMonth] = useState(''),
    [state, setState] = useState('REGISTRADO'),
    [zone, setZone] = useState<GeoSelection>(emptyGeo),
    [station, setStation] = useState('');
  const [data, setData] = useState<Report>(),
    [loading, setLoading] = useState(false),
    [error, setError] = useState(''),
    [revision, setRevision] = useState(0),
    [page, setPage] = useState(1),
    [downloading, setDownloading] = useState('');
  const downloadController = useRef<AbortController | null>(null);
  useEffect(() => {
    if (Object.keys(options).length) return;
    api<Options>('/report-options')
      .then(setOptions)
      .catch((e) => setError(e.message));
  }, [revision]);
  const geo = geoPrefix(zone),
    geographic = options[kind]?.geography ?? false;
  const query = useMemo(
    () =>
      new URLSearchParams({
        month,
        state,
        ...(geographic && geo ? { geo } : {}),
        ...(geographic && station ? { station } : {}),
      }).toString(),
    [month, state, geographic, geo, station],
  );
  useEffect(() => () => downloadController.current?.abort(), [kind, query]);
  useEffect(() => {
    let active = true;
    if (!options[kind]) return;
    setLoading(true);
    setError('');
    setPage(1);
    api<Report>('/reports/' + kind + '?' + query)
      .then((result) => {
        if (active) setData(result);
      })
      .catch((e) => {
        if (active) {
          setError(message(e));
          setData(undefined);
        }
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [kind, query, revision, options]);
  async function download(format: string) {
    if (!data || loading || downloadController.current) return;
    const controller = new AbortController();
    downloadController.current = controller;
    setDownloading(format);
    setError('');
    try {
      const params = new URLSearchParams({
        month: data.filters.month,
        state: data.filters.state,
        format,
        ...(data.filters.geo ? { geo: data.filters.geo } : {}),
        ...(data.filters.station ? { station: String(data.filters.station) } : {}),
      });
      const file = await apiFile(
        '/reports/' + data.kind + '/download?' + params,
        format === 'pdf' ? 'application/pdf' : 'text/csv',
        { signal: controller.signal },
      );
      const url = URL.createObjectURL(file);
      const link = document.createElement('a');
      link.href = url;
      link.download =
        'telecom-' + data.kind + '-' + (data.filters.month || 'historial') + '.' + format;
      document.body.appendChild(link);
      link.click();
      link.remove();
      setTimeout(() => URL.revokeObjectURL(url), 1000);
    } catch (e) {
      if (!controller.signal.aborted) setError(message(e));
    } finally {
      if (downloadController.current === controller) downloadController.current = null;
      setDownloading('');
    }
  }
  function selectKind(next: string) {
    setKind(next);
    setState(options[next].default);
    setStation('');
    setZone(emptyGeo);
    setData(undefined);
  }
  const rows = data?.rows.slice((page - 1) * 10, page * 10) ?? [];
  return (
    <>
      <div className="page-heading">
        <div>
          <span className="eyebrow">CONSULTAS Y RESULTADOS</span>
          <h1>Reportes de operaciones</h1>
          <p>Consulta pagos, consumo y atención con los filtros que necesitas.</p>
        </div>
        <Button variant="outline" onClick={() => setRevision((v) => v + 1)} disabled={loading}>
          <RefreshCw size={16} />
          Actualizar
        </Button>
      </div>
      <nav className="module-tabs" aria-label="Tipos de reporte">
        {Object.entries(options).map(([key, option]) => (
          <button
            key={key}
            onClick={() => selectKind(key)}
            className={kind === key ? 'active' : ''}
          >
            {option.title}
          </button>
        ))}
      </nav>
      <section className="panel report-filters">
        <div className="report-filter-row">
          <div className="field">
            <label htmlFor="report-month">Mes de operación</label>
            <input
              id="report-month"
              type="month"
              value={month}
              onChange={(e) => setMonth(e.target.value)}
            />
            <small>
              {month
                ? 'Fechas en hora de Lima'
                : 'Todo el historial. Selecciona un mes para acotar.'}
            </small>
          </div>
          {!!options[kind]?.states.length && (
            <div className="field">
              <label htmlFor="report-state">
                {kind === 'eventos' ? 'Tipo de evento' : 'Estado'}
              </label>
              <Select id="report-state" value={state} onChange={(e) => setState(e.target.value)}>
                <option value="">Todos</option>
                {options[kind].states.map((value) => (
                  <option key={value} value={value}>
                    {human(value)}
                  </option>
                ))}
              </Select>
            </div>
          )}
          <Button
            variant="ghost"
            onClick={() => {
              setMonth('');
              setState(options[kind]?.default ?? '');
              setZone(emptyGeo);
              setStation('');
            }}
          >
            Restablecer filtros
          </Button>
        </div>
        {geographic && (
          <>
            <GeoPicker
              prefix="report-zone"
              value={zone}
              onChange={(next) => {
                setZone(next);
                setStation('');
              }}
            />
            <div className="field report-station">
              <label htmlFor="report-station">Estación (opcional)</label>
              <ReferenceSelect
                id="report-station"
                table="ESTACION_BASE"
                label="Estación del reporte"
                value={station}
                onChange={setStation}
                required={false}
                disabled={false}
                invalid={false}
              />
            </div>
          </>
        )}
      </section>
      {error && (
        <div className="error-banner" role="alert">
          {error}
          <Button variant="outline" size="sm" onClick={() => setRevision((v) => v + 1)}>
            Reintentar
          </Button>
        </div>
      )}
      {loading && (
        <div className="loading-line" role="status">
          <LoaderCircle className="spin" size={18} />
          Consultando el reporte…
        </div>
      )}
      {data && !loading && (
        <>
          <div className="metrics report-metrics">
            {data.summary.map((item) => (
              <article className="metric" key={item.label}>
                <div className="metric-top">
                  <span>{item.label}</span>
                  <BarChart3 size={18} />
                </div>
                <strong>{metric(item.value, item.unit)}</strong>
              </article>
            ))}
          </div>
          {!!data.groups.length && (
            <section className="panel report-distribution">
              <div className="panel-heading">
                <div>
                  <h2>Eventos por estación</h2>
                  <p>
                    {data.groups.length > 10
                      ? 'Las 10 estaciones con más eventos en los resultados filtrados'
                      : 'Distribución de los resultados filtrados'}
                  </p>
                </div>
              </div>
              <div>
                {data.groups.slice(0, 10).map((group) => (
                  <div className="report-bar" key={group.label}>
                    <span>{group.label}</span>
                    <div>
                      <i
                        style={{
                          width:
                            (100 * group.value) / Math.max(1, ...data.groups.map((g) => g.value)) +
                            '%',
                        }}
                      />
                    </div>
                    <strong>{group.value}</strong>
                  </div>
                ))}
              </div>
            </section>
          )}
          <section className="panel">
            <div className="panel-heading report-heading">
              <div>
                <h2>{data.title}</h2>
                <p>{data.description}</p>
              </div>
              <div className="report-downloads">
                <Button
                  variant="outline"
                  size="sm"
                  disabled={!!downloading}
                  onClick={() => download('csv')}
                >
                  {downloading === 'csv' ? (
                    <LoaderCircle className="spin" size={15} />
                  ) : (
                    <Download size={15} />
                  )}
                  Descargar CSV
                </Button>
                <Button size="sm" disabled={!!downloading} onClick={() => download('pdf')}>
                  {downloading === 'pdf' ? (
                    <LoaderCircle className="spin" size={15} />
                  ) : (
                    <FileText size={15} />
                  )}
                  Descargar PDF
                </Button>
              </div>
            </div>
            <TableScroll>
              <table className="report-table">
                <thead>
                  <tr>
                    {data.columns.map((column) => (
                      <th key={column.key}>{column.label}</th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {rows.map((row, index) => (
                    <tr key={index}>
                      {data.columns.map((column) => (
                        <td key={column.key} title={cell(column.key, row[column.key])}>
                          {cell(column.key, row[column.key])}
                        </td>
                      ))}
                    </tr>
                  ))}
                </tbody>
              </table>
            </TableScroll>
            {!data.total && (
              <div className="empty-state">
                <BarChart3 size={28} />
                <h3>Sin resultados para estos filtros</h3>
                <p>Prueba otro mes o amplía los filtros.</p>
              </div>
            )}
            <div className="table-footer">
              <span>
                {data.total} {kind === 'consumos' ? 'grupos de consumo' : 'registros'} · Generado{' '}
                {lima(data.generated_at)}
              </span>
              <div>
                <Button
                  size="sm"
                  variant="outline"
                  disabled={page === 1}
                  onClick={() => setPage((v) => v - 1)}
                >
                  <ChevronLeft size={15} />
                  Anterior
                </Button>
                <span>
                  Página {page} de {Math.max(1, Math.ceil(data.total / 10))}
                </span>
                <Button
                  size="sm"
                  variant="outline"
                  disabled={page * 10 >= data.total}
                  onClick={() => setPage((v) => v + 1)}
                >
                  Siguiente
                  <ChevronRight size={15} />
                </Button>
              </div>
            </div>
          </section>
          <div className="list-note">
            {kind === 'consumos'
              ? 'Los totales se separan por servicio y unidad; no se suman MB, minutos y SMS.'
              : kind === 'pagos'
                ? 'La recaudación incluye únicamente pagos registrados; los anulados se muestran por separado.'
                : kind === 'eventos'
                  ? 'Los filtros de zona usan la ubicación actual de la estación asociada.'
                  : 'El mes filtra la fecha de apertura; el estado corresponde al momento de la consulta.'}
          </div>
        </>
      )}
    </>
  );
}
