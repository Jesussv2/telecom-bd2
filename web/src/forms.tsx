import Select from './Select';
import { useEffect, useMemo, useRef, useState } from 'react';
import { ChevronLeft, ChevronRight, LoaderCircle } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Dialog, DialogContent, DialogDescription, DialogTitle } from '@/components/ui/dialog';
import {
  api,
  ApiError,
  send,
  human,
  nested,
  localDate,
  display,
  displayName,
  type Row,
  type Json,
  type Entity,
} from './api';
import ReferenceSelect from './ReferenceSelect';
import { hint } from './form-rules';
import { focusField } from './nested-rules';
import { StationLocation } from './Geography';
import {
  SERVICE_ORIGINS,
  SERVICE_UNITS,
  initial,
  validate,
  type FormValues,
} from './form-validation';
import { ArrayEditor, ObjectEditor } from './JsonEditors';

function Fields({
  entity,
  entityName,
  values,
  existingName,
  change,
  blur,
  errors,
  disabled,
  omit = [],
}: {
  entity: Entity;
  entityName: string;
  values: FormValues;
  existingName?: Json;
  change: (key: string, value: Json) => void;
  blur: (key: string) => void;
  errors: Record<string, string>;
  disabled: boolean;
  omit?: string[];
}) {
  const all = Object.entries(entity.fields).filter(
    ([key, f]) => !f.readonly && !f.format?.startsWith('geo_') && !omit.includes(key),
  );
  const assigned = new Set(entity.sections.flatMap(([, keys]) => keys));
  const sections = entity.sections.length
    ? [
        ...entity.sections,
        ['Otros datos', all.filter(([k]) => !assigned.has(k)).map(([k]) => k)] as [
          string,
          string[],
        ],
      ]
    : [['Información del registro', all.map(([k]) => k)] as [string, string[]]];
  return (
    <>
      {entity.fields.ubigeo && (
        <StationLocation values={values} change={change} errors={errors} disabled={disabled} />
      )}{' '}
      {sections.map(([title, keys]) => {
        const visible = keys.filter((key) => all.some(([k]) => k === key));
        if (!visible.length) return null;
        return (
          <section className="form-section" key={title}>
            <h3>{title}</h3>
            <div className="form-grid">
              {visible.map((path) => {
                const f = entity.fields[path],
                  value =
                    path === 'nombre' &&
                    typeof existingName === 'string' &&
                    values[path] === existingName
                      ? displayName(existingName)
                      : (values[path] ?? ''),
                  id = 'field-' + path,
                  array = f.kind === 'json' && f.spec?.bsonType === 'array';
                const wide =
                  f.kind === 'json' ||
                  ['nombre', 'descripcion', 'diagnostico', 'mensaje', 'direccion'].includes(path);
                const help = hint(f, values);
                const describedBy =
                  [help ? id + '-hint' : '', errors[path] ? id + '-error' : '']
                    .filter(Boolean)
                    .join(' ') || undefined;
                const props = {
                  'aria-invalid': !!errors[path],
                  'aria-required': f.required,
                  'aria-describedby': describedBy,
                  disabled: disabled || Boolean(f.immutable),
                  id,
                  onBlur: () => blur(path),
                };
                let input;
                if (f.ref) {
                  const filterStation =
                    entityName === 'eventos_red' && (path === 'id_antena' || path === 'id_equipo')
                      ? String(values.id_estacion ?? '') || undefined
                      : undefined;
                  input = (
                    <ReferenceSelect
                      id={id}
                      table={f.ref[0]}
                      label={f.label}
                      value={String(value)}
                      required={f.required}
                      disabled={disabled}
                      invalid={!!errors[path]}
                      describedBy={describedBy}
                      station={filterStation}
                      onChange={(v) => change(path, v)}
                    />
                  );
                } else if (f.enum)
                  input = (
                    <Select
                      {...props}
                      value={String(value)}
                      onChange={(e) => change(path, e.target.value)}
                    >
                      {!f.required && <option value="">Sin especificar</option>}
                      {f.enum.map((v) => (
                        <option key={v} value={v}>
                          {['tipo_documento', 'unidad', 'tecnologia'].includes(path) ? v : human(v)}
                        </option>
                      ))}
                    </Select>
                  );
                else if (f.kind === 'json')
                  input = array ? (
                    <ArrayEditor
                      path={path}
                      field={f}
                      value={value}
                      disabled={disabled}
                      errors={errors}
                      blur={blur}
                      change={(v) => change(path, v)}
                    />
                  ) : (
                    <ObjectEditor
                      path={path}
                      field={f}
                      value={value}
                      disabled={disabled}
                      errors={errors}
                      blur={blur}
                      change={(v) => change(path, v)}
                    />
                  );
                else if (['descripcion', 'diagnostico', 'mensaje', 'direccion'].includes(path))
                  input = (
                    <textarea
                      {...props}
                      rows={3}
                      value={String(value)}
                      maxLength={f.maxLength}
                      onChange={(e) => change(path, e.target.value)}
                    />
                  );
                else
                  input = (
                    <Input
                      {...props}
                      type={
                        f.kind === 'number' && f.integer
                          ? 'number'
                          : f.kind === 'timestamp'
                            ? 'datetime-local'
                            : f.kind === 'date'
                              ? 'date'
                              : f.format === 'email'
                                ? 'email'
                                : f.format === 'telefono_peru'
                                  ? 'tel'
                                  : 'text'
                      }
                      inputMode={f.inputMode ?? (f.kind === 'number' ? 'decimal' : undefined)}
                      placeholder={f.placeholder}
                      step={
                        f.kind === 'number' && f.integer
                          ? '1'
                          : f.kind === 'timestamp'
                            ? 'any'
                            : undefined
                      }
                      value={f.kind === 'timestamp' ? localDate(value) : String(value)}
                      maxLength={f.maxLength}
                      onChange={(e) => change(path, e.target.value)}
                    />
                  );
                return (
                  <div className={'field ' + (wide ? 'wide' : '')} key={path}>
                    {f.kind === 'json' ? (
                      input
                    ) : (
                      <>
                        <label htmlFor={id}>
                          {f.label}
                          {f.required && <span className="required"> *</span>}
                        </label>
                        {input}
                        {help && <small id={id + '-hint'}>{help}</small>}
                        <small
                          className="field-error field-feedback"
                          id={id + '-error'}
                          aria-hidden={!errors[path]}
                        >
                          {errors[path] ?? '\u00a0'}
                        </small>
                      </>
                    )}
                  </div>
                );
              })}
            </div>
          </section>
        );
      })}
    </>
  );
}

export default function RecordForm({
  name,
  entity,
  entities,
  row,
  onClose,
  onSaved,
}: {
  name: string;
  entity: Entity;
  entities: Record<string, Entity>;
  row?: Row;
  onClose: () => void;
  onSaved: (id: string) => void;
}) {
  const contract = name === 'CONTRATO' && !row;
  const [values, setValues] = useState(() => initial(entity, row));
  const [line, setLine] = useState(() =>
    contract ? initial(entities.LINEA, undefined, ['id_contrato']) : {},
  );
  const [step, setStep] = useState(0),
    [error, setError] = useState(''),
    [errors, setErrors] = useState<Record<string, string>>({}),
    [pending, setPending] = useState(false);
  const [baseRow, setBaseRow] = useState(row),
    [latest, setLatest] = useState<Row>(),
    [conflict, setConflict] = useState(false),
    [reviewPending, setReviewPending] = useState(false);
  const [baseline, setBaseline] = useState(() => JSON.stringify({ values, line }));
  const dirty = useMemo(
    () => JSON.stringify({ values, line }) !== baseline,
    [values, line, baseline],
  );
  const lastSuggested = useRef<string | null>(null);
  const lastAuto = useRef<Record<string, string>>({});
  const valuesRef = useRef(values);
  valuesRef.current = values;
  const lineRef = useRef(line);
  lineRef.current = line;
  const stationGeo =
    !row && name === 'ESTACION_BASE' ? String(values.ubigeo || values.departamento || '') : '';
  const stationRef =
    !row && ['ANTENA', 'EQUIPO'].includes(name) ? String(values.id_estacion || '') : '';
  const planRef = !row && name === 'CONTRATO' ? String(values.id_plan || '') : '';
  const contractRef = !row && name === 'PAGO' ? String(values.id_contrato || '') : '';
  const antennaRef =
    !row && ['mediciones_senal', 'registros_conexion'].includes(name)
      ? String(values.id_antena || '')
      : '';
  useEffect(() => {
    if (!planRef) return;
    let active = true;
    api<Row>('/entities/PLAN_SERVICIO/' + encodeURIComponent(planRef))
      .then((plan) => {
        if (!active || plan.cargo_mensual == null) return;
        const suggested = String(plan.cargo_mensual);
        const cur = String(valuesRef.current.precio_pactado ?? '').trim();
        if (cur && cur !== (lastAuto.current.precio_pactado ?? '')) return;
        lastAuto.current.precio_pactado = suggested;
        setValues((old) => ({ ...old, precio_pactado: suggested }));
      })
      .catch(() => {});
    return () => {
      active = false;
    };
  }, [planRef]);
  useEffect(() => {
    if (!contractRef) return;
    let active = true;
    api<Row>('/entities/CONTRATO/' + encodeURIComponent(contractRef))
      .then((ct) => {
        if (!active || ct.precio_pactado == null) return;
        const suggested = String(ct.precio_pactado);
        const cur = String(valuesRef.current.monto ?? '').trim();
        if (cur && cur !== (lastAuto.current.monto ?? '')) return;
        lastAuto.current.monto = suggested;
        setValues((old) => ({ ...old, monto: suggested }));
      })
      .catch(() => {});
    return () => {
      active = false;
    };
  }, [contractRef]);
  useEffect(() => {
    if (!antennaRef) return;
    let active = true;
    api<Row>('/entities/ANTENA/' + encodeURIComponent(antennaRef))
      .then(async (ant) => {
        if (!active) return;
        const tech = typeof ant.tecnologia === 'string' ? ant.tecnologia : '';
        let lat = '',
          lon = '';
        if (name === 'mediciones_senal' && ant.id_estacion) {
          try {
            const st = await api<Row>(
              '/entities/ESTACION_BASE/' + encodeURIComponent(String(ant.id_estacion)),
            );
            if (st.latitud != null && st.longitud != null) {
              lat = String(st.latitud);
              lon = String(st.longitud);
            }
          } catch {}
        }
        if (!active) return;
        const curLat = String(valuesRef.current['ubicacion.latitud'] ?? '').trim();
        const curLon = String(valuesRef.current['ubicacion.longitud'] ?? '').trim();
        const autoLat = lastAuto.current['ubicacion.latitud'] ?? '';
        const autoLon = lastAuto.current['ubicacion.longitud'] ?? '';
        const applyCoords =
          Boolean(lat && lon) && (!curLat || curLat === autoLat) && (!curLon || curLon === autoLon);
        if (applyCoords) {
          lastAuto.current['ubicacion.latitud'] = lat;
          lastAuto.current['ubicacion.longitud'] = lon;
        }
        setValues((old) => {
          const next = { ...old };
          if (tech) next.tecnologia = tech;
          if (applyCoords) {
            next['ubicacion.latitud'] = lat;
            next['ubicacion.longitud'] = lon;
          }
          return next;
        });
      })
      .catch(() => {});
    return () => {
      active = false;
    };
  }, [antennaRef, name]);
  useEffect(() => {
    if (
      row ||
      ![
        'PLAN_SERVICIO',
        'ESTACION_BASE',
        'CONTRATO',
        'ANTENA',
        'EQUIPO',
        'PAGO',
        'SOLICITUD_ATENCION',
      ].includes(name)
    )
      return;
    let active = true;
    const params = new URLSearchParams();
    if (stationGeo) params.set('geo', stationGeo);
    if (stationRef) params.set('station', stationRef);
    const query = params.toString() ? '?' + params.toString() : '';
    api<{ field: string | null; value: string | null }>('/entities/' + name + '/next-code' + query)
      .then((res) => {
        if (!active || !res.field || !res.value) return;
        const field = res.field;
        const nextVal = res.value;
        const isImmutable = Boolean(entity.fields[field]?.immutable);
        const snapshot = valuesRef.current;
        const currentVal = String(snapshot[field] ?? '');
        const canReplace =
          !currentVal || isImmutable || currentVal === (lastSuggested.current ?? '');
        if (!canReplace || currentVal === nextVal) return;
        lastSuggested.current = nextVal;
        const updated = { ...snapshot, [field]: nextVal };
        const prevSerialized = JSON.stringify({ values: snapshot, line: lineRef.current });
        const nextSerialized = JSON.stringify({ values: updated, line: lineRef.current });
        setValues((old) => ({ ...old, [field]: nextVal }));
        setBaseline((prev) => (prev === prevSerialized ? nextSerialized : prev));
      })
      .catch(() => {});
    return () => {
      active = false;
    };
  }, [name, row, stationGeo, stationRef, entity]);
  useEffect(() => {
    if (!dirty) return;
    const warn = (e: BeforeUnloadEvent) => {
      e.preventDefault();
      e.returnValue = '';
    };
    window.addEventListener('beforeunload', warn);
    return () => window.removeEventListener('beforeunload', warn);
  }, [dirty]);
  function close() {
    if (
      !pending &&
      (!dirty || window.confirm('Tienes cambios sin guardar. ¿Quieres descartarlos?'))
    )
      onClose();
  }
  function change(key: string, value: Json) {
    (step === 1 ? setLine : setValues)((old) => {
      const next = { ...old, [key]: value };
      if (step === 0 && name === 'consumos_servicio' && key === 'servicio') {
        const expected = SERVICE_UNITS[String(value)];
        if (expected) next.unidad = expected;
        if (!row) {
          const curOrigin = String(old.origen ?? '').trim();
          const suggested = SERVICE_ORIGINS[String(value)];
          if (suggested && (!curOrigin || Object.values(SERVICE_ORIGINS).includes(curOrigin)))
            next.origen = suggested;
        }
      }
      if (step === 0 && name === 'SOLICITUD_ATENCION' && key === 'estado') {
        const status = String(value);
        if (status === 'CERRADA' && !String(old.fecha_cierre ?? '').trim())
          next.fecha_cierre = localDate();
        else if (status === 'ABIERTA' || status === 'EN_PROCESO') next.fecha_cierre = '';
      }
      if (
        step === 0 &&
        name === 'eventos_red' &&
        key === 'id_estacion' &&
        old.id_estacion !== value
      ) {
        next.id_antena = '';
        next.id_equipo = '';
      }
      return next;
    });
    setErrors((old) => {
      const copy = { ...old };
      for (const path of Object.keys(copy))
        if (path === key || path.startsWith(key + '.')) delete copy[path];
      if (key === 'tipo_documento') delete copy.numero_documento;
      if (key === 'servicio') delete copy.unidad;
      if (key === 'estado' || key === 'fecha_apertura') delete copy.fecha_cierre;
      if (key === 'fecha_inicio') delete copy.fecha_fin;
      if (key === 'inicio') delete copy.fin;
      if (key === 'resultado') delete copy.motivo;
      if (key === 'tipo') delete copy.id_antena;
      return copy;
    });
  }
  function blur(key: string) {
    const invalid = validate(
      step === 1 ? entities.LINEA : entity,
      step === 1 ? line : values,
      step === 1 ? ['id_contrato'] : [],
      step === 1 ? 'LINEA' : name,
    );
    setErrors((old) => {
      const next = { ...old };
      if (invalid[key]) next[key] = invalid[key];
      else delete next[key];
      return next;
    });
  }
  async function review() {
    setReviewPending(true);
    try {
      setLatest(
        await api<Row>(
          '/entities/' + name + '/' + encodeURIComponent(String(row![entity.primary])),
        ),
      );
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setReviewPending(false);
    }
  }
  function keepDraftOnLatest() {
    if (!latest) return;
    setBaseRow(latest);
    setLatest(undefined);
    setConflict(false);
    setError('');
  }
  function useLatest() {
    if (
      !latest ||
      !window.confirm(
        'Se cargarán los datos actuales y se descartará lo escrito en este formulario. ¿Continuar?',
      )
    )
      return;
    const next = initial(entity, latest);
    setValues(next);
    setBaseRow(latest);
    setBaseline(JSON.stringify({ values: next, line }));
    setLatest(undefined);
    setConflict(false);
    setError('');
    setErrors({});
  }
  async function submit(e: React.FormEvent) {
    e.preventDefault();
    setError('');
    const current = step === 1 ? entities.LINEA : entity;
    const data = step === 1 ? line : values;
    const invalid = validate(
      current,
      data,
      step === 1 ? ['id_contrato'] : [],
      step === 1 ? 'LINEA' : name,
    );
    setErrors(invalid);
    if (Object.keys(invalid).length) {
      requestAnimationFrame(() => focusField(Object.keys(invalid)[0]));
      return;
    }
    if (contract && step === 0) {
      setStep(1);
      return;
    }
    if (contract) {
      const first = validate(entity, values, [], name);
      if (Object.keys(first).length) {
        setStep(0);
        setErrors(first);
        return;
      }
    }
    setPending(true);
    try {
      const response = contract
        ? await api<{ id: number }>('/contracts', {
            method: 'POST',
            body: send({ contract: values, line }),
          })
        : await api<{ id: string | number }>(
            '/entities/' +
              name +
              (row ? '/' + encodeURIComponent(String(row[entity.primary])) : ''),
            {
              method: row ? 'PUT' : 'POST',
              headers: baseRow ? { 'If-Match': '"' + baseRow._version + '"' } : {},
              body: send({ values }),
            },
          );
      onSaved(String(response.id));
    } catch (e) {
      setError((e as Error).message);
      if (e instanceof ApiError && e.status === 409) {
        setConflict(true);
        setLatest(undefined);
      }
      if (e instanceof ApiError && Object.keys(e.errors).length) {
        if (contract && e.scope) setStep(e.scope === 'line' ? 1 : 0);
        setErrors(e.errors);
        requestAnimationFrame(() => focusField(Object.keys(e.errors)[0]));
      }
    } finally {
      setPending(false);
    }
  }
  return (
    <Dialog
      open
      onOpenChange={(open) => {
        if (!open) close();
      }}
    >
      <DialogContent
        className="record-dialog"
        onInteractOutside={(e) => {
          if (pending) e.preventDefault();
        }}
      >
        <DialogTitle>
          {row
            ? 'Editar ' + entity.singular
            : contract
              ? 'Alta de contrato y línea'
              : entity.create_label}
        </DialogTitle>
        <DialogDescription>
          {contract
            ? 'El contrato y la línea se guardarán juntos en una sola operación.'
            : 'Completa la información del registro. Los campos con * son obligatorios.'}
        </DialogDescription>
        {contract && (
          <div className="steps">
            <span className={step === 0 ? 'active' : ''}>1. Condiciones del contrato</span>
            <span className={step === 1 ? 'active' : ''}>2. Línea asociada</span>
          </div>
        )}
        <form onSubmit={submit} noValidate className="record-form">
          {error && (
            <div className="error-banner" role="alert">
              {error}
            </div>
          )}
          <div className="form-scroll">
            {conflict && (
              <section className="conflict-review">
                <h3>Revisa el cambio antes de continuar</h3>
                <p>
                  Lo escrito permanece en el formulario. Consultar la versión actual no reemplaza
                  tus datos.
                </p>
                <Button type="button" variant="outline" disabled={reviewPending} onClick={review}>
                  {reviewPending ? 'Consultando…' : 'Consultar versión actual'}
                </Button>
                {latest &&
                  (() => {
                    const diffFields = Object.entries(entity.fields).filter(
                      ([key, f]) =>
                        !f.readonly &&
                        JSON.stringify(nested(latest, key)) !==
                          JSON.stringify(nested(baseRow ?? {}, key)),
                    );
                    return (
                      <>
                        {diffFields.length > 0 ? (
                          <div className="table-scroll">
                            <table>
                              <thead>
                                <tr>
                                  <th>Campo</th>
                                  <th>Guardado actualmente</th>
                                  <th>Tu formulario</th>
                                </tr>
                              </thead>
                              <tbody>
                                {diffFields.map(([key, f]) => (
                                  <tr key={key}>
                                    <th>{f.label}</th>
                                    <td>{display(key, nested(latest, key))}</td>
                                    <td>
                                      {typeof values[key] === 'object' && values[key] !== null
                                        ? JSON.stringify(values[key])
                                        : display(key, values[key])}
                                    </td>
                                  </tr>
                                ))}
                              </tbody>
                            </table>
                          </div>
                        ) : (
                          <p>
                            La versión del registro cambió sin diferencias visibles en los campos
                            editables.
                          </p>
                        )}
                        <div className="row-actions">
                          <Button type="button" variant="outline" onClick={keepDraftOnLatest}>
                            Conservar mi borrador y reintentar
                          </Button>
                          <Button type="button" variant="outline" onClick={useLatest}>
                            Cargar versión actual y descartar mi borrador
                          </Button>
                        </div>
                      </>
                    );
                  })()}
              </section>
            )}
            <Fields
              entity={step === 1 ? entities.LINEA : entity}
              entityName={step === 1 ? 'LINEA' : name}
              existingName={baseRow?.nombre}
              values={step === 1 ? line : values}
              errors={errors}
              disabled={pending}
              omit={step === 1 ? ['id_contrato'] : []}
              change={change}
              blur={blur}
            />
          </div>
          <div className="dialog-actions">
            <span>{dirty ? 'Cambios sin guardar' : 'Información del registro'}</span>
            <div>
              {contract && step === 1 && (
                <Button
                  type="button"
                  variant="outline"
                  disabled={pending}
                  onClick={() => {
                    setStep(0);
                    setErrors({});
                  }}
                >
                  <ChevronLeft size={15} />
                  Atrás
                </Button>
              )}
              <Button type="button" variant="outline" onClick={close} disabled={pending}>
                Cancelar
              </Button>
              <Button disabled={pending || conflict} type="submit">
                {pending ? <LoaderCircle className="spin" size={16} /> : null}
                {contract && step === 0 ? (
                  <>
                    Continuar
                    <ChevronRight size={15} />
                  </>
                ) : row ? (
                  'Guardar cambios'
                ) : contract ? (
                  'Crear contrato y línea'
                ) : (
                  'Crear registro'
                )}
              </Button>
            </div>
          </div>
        </form>
      </DialogContent>
    </Dialog>
  );
}
