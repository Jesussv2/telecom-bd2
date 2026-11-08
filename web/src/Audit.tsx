import TableScroll from './TableScroll';
import Select from './Select';
import { useEffect, useState, type FormEvent } from 'react';
import {
  History,
  RefreshCw,
  ChevronLeft,
  ChevronRight,
  AlertCircle,
  LoaderCircle,
} from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Dialog, DialogContent, DialogDescription, DialogTitle } from '@/components/ui/dialog';
import { api, display, human, nested, lima, type Meta, type Row } from './api';

type Event = {
  id: string;
  fecha: string;
  usuario: string;
  entidad: string;
  registro: string;
  accion: string;
  motor: string;
  antes: Row | null;
  despues: Row | null;
};
type HistoryPage = { rows: Event[]; total: number; page: number; page_size: number };

export default function Audit({ meta }: { meta: Meta }) {
  const initial = new URLSearchParams(window.location.hash.split('?')[1] ?? '');
  const [entity, setEntity] = useState(initial.get('entity') ?? ''),
    [record, setRecord] = useState(initial.get('record') ?? ''),
    [action, setAction] = useState(''),
    [user, setUser] = useState('');
  const [query, setQuery] = useState(() => new URLSearchParams({ entity, record }).toString()),
    [page, setPage] = useState(1),
    [revision, setRevision] = useState(0);
  const [data, setData] = useState<HistoryPage>(),
    [loading, setLoading] = useState(true),
    [error, setError] = useState(''),
    [detail, setDetail] = useState<Event>(),
    [opening, setOpening] = useState(false);
  useEffect(() => {
    const controller = new AbortController();
    setLoading(true);
    setError('');
    api<HistoryPage>('/audit?' + query + '&page=' + page, { signal: controller.signal })
      .then(setData)
      .catch((e) => {
        if (e.name !== 'AbortError') setError(e.message);
      })
      .finally(() => {
        if (!controller.signal.aborted) setLoading(false);
      });
    return () => controller.abort();
  }, [query, page, revision]);
  function submit(e: FormEvent) {
    e.preventDefault();
    setQuery(new URLSearchParams({ entity, record, action, user }).toString());
    setPage(1);
    setRevision((v) => v + 1);
  }
  async function open(item: Event) {
    setOpening(true);
    setError('');
    try {
      setDetail(await api<Event>('/audit/' + item.motor + '/' + item.id));
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setOpening(false);
    }
  }
  const fields = detail ? (meta.entities[detail.entidad]?.fields ?? {}) : {};
  const keys = detail
    ? Object.keys(fields)
        .filter(
          (key) =>
            nested(detail.antes ?? {}, key) !== undefined ||
            nested(detail.despues ?? {}, key) !== undefined,
        )
        .filter(
          (key) =>
            detail.accion !== 'EDITAR' ||
            JSON.stringify(nested(detail.antes ?? {}, key)) !==
              JSON.stringify(nested(detail.despues ?? {}, key)),
        )
    : [];
  const actual = data?.page ?? page,
    total = data?.total ?? 0;
  return (
    <>
      <div className="page-heading">
        <div>
          <span className="eyebrow">TRAZABILIDAD</span>
          <h1>Historial de cambios</h1>
          <p>Quién cambió cada registro, cuándo y qué información se guardó.</p>
        </div>
        <Button variant="outline" disabled={loading} onClick={() => setRevision((v) => v + 1)}>
          <RefreshCw size={16} />
          Actualizar
        </Button>
      </div>
      <div className="list-note audit-note">
        <History size={17} />
        <span>
          Incluye las operaciones guardadas desde la web a partir de la activación de auditoría. Las
          fechas se muestran en hora de Lima.
        </span>
      </div>
      <section className="panel">
        <form className="audit-filters" onSubmit={submit}>
          <label>
            Módulo
            <Select
              aria-label="Módulo de auditoría"
              value={entity}
              onChange={(e) => setEntity(e.target.value)}
            >
              <option value="">Todos los módulos</option>
              {Object.entries(meta.entities).map(([name, item]) => (
                <option key={name} value={name}>
                  {item.label}
                </option>
              ))}
            </Select>
          </label>
          <label>
            Identificador del registro
            <Input
              value={record}
              maxLength={80}
              onChange={(e) => setRecord(e.target.value)}
              placeholder="Todos los registros"
            />
          </label>
          <label>
            Acción
            <Select
              aria-label="Acción de auditoría"
              value={action}
              onChange={(e) => setAction(e.target.value)}
            >
              <option value="">Todas las acciones</option>
              {['CREAR', 'EDITAR', 'ELIMINAR'].map((value) => (
                <option key={value} value={value}>
                  {human(value)}
                </option>
              ))}
            </Select>
          </label>
          <label>
            Usuario
            <Input
              value={user}
              maxLength={100}
              onChange={(e) => setUser(e.target.value)}
              placeholder="Todos los usuarios"
            />
          </label>
          <Button type="submit">Filtrar historial</Button>
        </form>
        {error && (
          <div className="error-banner" role="alert">
            <AlertCircle size={18} />
            {error}
          </div>
        )}
        {loading && !data ? (
          <div className="loading-line" role="status">
            <LoaderCircle className="spin" />
            Consultando historial…
          </div>
        ) : (
          <>
            <div className="table-scroll" aria-busy={loading}>
              <table>
                <thead>
                  <tr>
                    <th>Fecha y hora</th>
                    <th>Usuario</th>
                    <th>Módulo / registro</th>
                    <th>Acción</th>
                    <th>Base</th>
                    <th>Detalle</th>
                  </tr>
                </thead>
                <tbody>
                  {data?.rows.map((item) => (
                    <tr key={item.id}>
                      <td>{lima(item.fecha)}</td>
                      <td>{item.usuario}</td>
                      <td>
                        {meta.entities[item.entidad]?.label ?? item.entidad}
                        <small className="cell-sub">#{item.registro}</small>
                      </td>
                      <td>
                        <span
                          className={
                            'status-pill ' +
                            (item.accion === 'ELIMINAR'
                              ? 'bad'
                              : item.accion === 'CREAR'
                                ? 'good'
                                : 'neutral')
                          }
                        >
                          {human(item.accion)}
                        </span>
                      </td>
                      <td>{item.motor}</td>
                      <td>
                        <Button
                          variant="ghost"
                          size="sm"
                          disabled={opening}
                          onClick={() => open(item)}
                        >
                          Ver cambio
                        </Button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            {!total && (
              <div className="empty-state">
                <History size={30} />
                <h3>Sin cambios registrados</h3>
                <p>Los cambios guardados aparecerán aquí. Revisa los filtros aplicados.</p>
              </div>
            )}
            <div className="table-footer">
              <span>
                <strong>{total}</strong> cambios registrados
              </span>
              <div>
                <Button
                  variant="outline"
                  size="sm"
                  disabled={loading || actual <= 1}
                  onClick={() => setPage(actual - 1)}
                >
                  <ChevronLeft size={15} />
                  Anterior
                </Button>
                <span>
                  Página {actual} de {Math.max(1, Math.ceil(total / 25))}
                </span>
                <Button
                  variant="outline"
                  size="sm"
                  disabled={loading || actual * 25 >= total}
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
      {detail && (
        <Dialog
          open
          onOpenChange={(value) => {
            if (!value) setDetail(undefined);
          }}
        >
          <DialogContent className="record-dialog audit-dialog">
            <DialogTitle>
              {human(detail.accion)} · {meta.entities[detail.entidad]?.singular ?? detail.entidad}
            </DialogTitle>
            <DialogDescription>
              {detail.usuario} · {lima(detail.fecha)} · Registro #{detail.registro}
            </DialogDescription>
            <div className="details-scroll">
              <TableScroll>
                <table>
                  <thead>
                    <tr>
                      <th>Campo</th>
                      <th>Antes</th>
                      <th>Después</th>
                    </tr>
                  </thead>
                  <tbody>
                    {keys.map((key) => (
                      <tr key={key}>
                        <th>{fields[key]?.label ?? human(key)}</th>
                        <td>{display(key, nested(detail.antes ?? {}, key))}</td>
                        <td>{display(key, nested(detail.despues ?? {}, key))}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </TableScroll>
              {!keys.length && (
                <p>Se guardó el registro sin diferencias en los campos mostrados.</p>
              )}
            </div>
            <div className="dialog-actions">
              <span>Historial de solo lectura</span>
              <Button variant="outline" onClick={() => setDetail(undefined)}>
                Cerrar
              </Button>
            </div>
          </DialogContent>
        </Dialog>
      )}
    </>
  );
}
