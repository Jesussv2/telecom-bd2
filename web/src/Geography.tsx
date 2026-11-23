import Select from './Select';
import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useState,
  type ReactNode,
} from 'react';
import { api, type Json } from './api';

type Place = { ubigeo: string; departamento: string; provincia: string; distrito: string };
type GeoContext = { rows: Place[]; loading: boolean; error: string; retry: () => void };
const Context = createContext<GeoContext>({ rows: [], loading: true, error: '', retry: () => {} });
let cached: Promise<Place[]> | undefined;
export function GeographyProvider({ children }: { children: ReactNode }) {
  const [rows, setRows] = useState<Place[]>([]),
    [loading, setLoading] = useState(true),
    [error, setError] = useState(''),
    [version, setVersion] = useState(0);
  useEffect(() => {
    let active = true;
    setLoading(true);
    setError('');
    cached ??= api<{ rows: Place[] }>('/geography')
      .then((r) => r.rows)
      .catch((e) => {
        cached = undefined;
        throw e;
      });
    cached
      .then((r) => {
        if (active) setRows(r);
      })
      .catch((e) => {
        if (active) setError(e.message);
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [version]);
  const retry = useCallback(() => {
    cached = undefined;
    setVersion((v) => v + 1);
  }, []);
  const contextValue = useMemo(
    () => ({ rows, loading, error, retry }),
    [rows, loading, error, retry],
  );
  return <Context.Provider value={contextValue}>{children}</Context.Provider>;
}
export type GeoSelection = { department: string; province: string; district: string };
export const emptyGeo: GeoSelection = { department: '', province: '', district: '' };
export const geoPrefix = (value: GeoSelection) =>
  value.district || value.province || value.department;

export function GeoPicker({
  value,
  onChange,
  required = false,
  disabled = false,
  errors = {},
  prefix = 'zone',
}: {
  value: GeoSelection;
  onChange: (value: GeoSelection) => void;
  required?: boolean;
  disabled?: boolean;
  errors?: Record<string, string>;
  prefix?: string;
}) {
  const { rows, loading, error, retry } = useContext(Context);
  const departments = useMemo(
    () =>
      [...new Map(rows.map((r) => [r.ubigeo.slice(0, 2), r.departamento])).entries()].sort((a, b) =>
        a[1].localeCompare(b[1], 'es'),
      ),
    [rows],
  );
  const provinces = useMemo(
    () =>
      [
        ...new Map(
          rows
            .filter((r) => r.ubigeo.startsWith(value.department))
            .map((r) => [r.ubigeo.slice(0, 4), r.provincia]),
        ).entries(),
      ].sort((a, b) => a[1].localeCompare(b[1], 'es')),
    [rows, value.department],
  );
  const districts = useMemo(
    () =>
      rows
        .filter((r) => value.province && r.ubigeo.startsWith(value.province))
        .sort((a, b) => a.distrito.localeCompare(b.distrito, 'es')),
    [rows, value.province],
  );
  const levels = [
    {
      key: 'department',
      field: 'departamento',
      label: 'Departamento',
      values: departments,
      current: value.department,
      blocked: false,
      change: (v: string) => onChange({ department: v, province: '', district: '' }),
    },
    {
      key: 'province',
      field: 'provincia',
      label: 'Provincia',
      values: provinces,
      current: value.province,
      blocked: !value.department || value.department === 'pending',
      change: (v: string) => onChange({ ...value, province: v, district: '' }),
    },
    {
      key: 'district',
      field: 'ubigeo',
      label: 'Distrito',
      values: districts.map((r) => [r.ubigeo, r.distrito]),
      current: value.district,
      blocked: !value.province,
      change: (v: string) => onChange({ ...value, district: v }),
    },
  ];
  return (
    <div className="geo-picker">
      {levels.map((level) => {
        const id = prefix + '-' + level.field,
          message = errors[level.field];
        return (
          <div className="field" key={level.key}>
            <label htmlFor={id}>
              {level.label}
              {required && <span className="required"> *</span>}
            </label>
            <Select
              id={id}
              aria-required={required}
              aria-invalid={!!message}
              aria-describedby={message ? id + '-error' : undefined}
              value={level.current}
              disabled={disabled || loading || !!error || level.blocked}
              onChange={(e) => level.change(e.target.value)}
            >
              <option value="">
                {required
                  ? 'Seleccionar ' + level.label.toLowerCase()
                  : level.key === 'department'
                    ? 'Todos los departamentos'
                    : level.key === 'province'
                      ? 'Todas las provincias'
                      : 'Todos los distritos'}
              </option>
              {!required && level.key === 'department' && (
                <option value="pending">Sin clasificar</option>
              )}
              {level.values.map(([key, text]) => (
                <option key={key} value={key}>
                  {text}
                </option>
              ))}
            </Select>
            {message && (
              <small className="field-error" id={id + '-error'}>
                {message}
              </small>
            )}
          </div>
        );
      })}
      {loading && <small className="geo-message">Cargando ubicaciones…</small>}
      {error && (
        <div className="error-banner" role="alert">
          {error}
          <button type="button" onClick={retry}>
            Reintentar
          </button>
        </div>
      )}
    </div>
  );
}
export function StationLocation({
  values,
  change,
  errors,
  disabled,
}: {
  values: Record<string, Json>;
  change: (key: string, value: Json) => void;
  errors: Record<string, string>;
  disabled: boolean;
}) {
  const value = {
    department: String(values.departamento ?? ''),
    province: String(values.provincia ?? ''),
    district: String(values.ubigeo ?? ''),
  };
  return (
    <section className="form-section">
      <h3>Ubicación de la estación</h3>
      <GeoPicker
        prefix="field"
        value={value}
        required
        disabled={disabled}
        errors={errors}
        onChange={(next) => {
          change('departamento', next.department);
          change('provincia', next.province);
          change('ubigeo', next.district);
        }}
      />
    </section>
  );
}
