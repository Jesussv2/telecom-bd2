import { useEffect, useRef, useState } from 'react';
import { Plus, Trash2 } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import Select from './Select';
import ReferenceSelect from './ReferenceSelect';
import { human, localDate, type Field, type Json, type Row } from './api';

function label(key: string) {
  return (
    (
      {
        fecha: 'Fecha',
        descripcion: 'Descripción',
        autor: 'Responsable',
        nombre: 'Nombre del archivo',
        ruta: 'Ruta relativa',
        tipo: 'Tipo de archivo',
      } as Record<string, string>
    )[key] ?? human(key)
  );
}

function isPlainRecord(value: Json): value is Row {
  return value !== null && typeof value === 'object' && !Array.isArray(value);
}

type EntryKind = 'string' | 'number' | 'boolean' | 'complex';
type EntryRow = { id: number; key: string; kind: EntryKind; text: string; value: Json };

export function ObjectEditor({
  path,
  field,
  value,
  change,
  blur,
  errors,
  disabled,
}: {
  path: string;
  field: Field;
  value: Json;
  change: (v: Json) => void;
  blur: (key: string) => void;
  errors: Record<string, string>;
  disabled: boolean;
}) {
  const id = 'field-' + path,
    rootError = errors[path];
  const [rawMode, setRawMode] = useState(() => typeof value === 'string');
  const nextId = useRef(1);
  const lastEmitted = useRef<Json>(value);
  const toRows = (obj: Row): EntryRow[] =>
    Object.entries(obj).map(([k, v]) => {
      const kind: EntryKind =
        v !== null && typeof v === 'object'
          ? 'complex'
          : typeof v === 'boolean'
            ? 'boolean'
            : typeof v === 'number'
              ? 'number'
              : 'string';
      return {
        id: nextId.current++,
        key: k,
        kind,
        text: kind === 'complex' ? JSON.stringify(v) : String(v ?? ''),
        value: v,
      };
    });
  const [rows, setRows] = useState<EntryRow[]>(() => (isPlainRecord(value) ? toRows(value) : []));

  useEffect(() => {
    if (value === lastEmitted.current) return;
    lastEmitted.current = value;
    if (isPlainRecord(value)) {
      setRows(toRows(value));
      setRawMode(false);
    } else if (typeof value === 'string') {
      setRawMode(true);
    }
  }, [value]);

  const keyCounts = new Map<string, number>();
  for (const r of rows) {
    const k = r.key.trim();
    if (k) keyCounts.set(k, (keyCounts.get(k) ?? 0) + 1);
  }
  const hasDuplicates = [...keyCounts.values()].some((count) => count > 1);

  function emit(nextRows: EntryRow[]) {
    setRows(nextRows);
    const out: Row = {};
    for (const r of nextRows) {
      const k = r.key.trim();
      if (k) out[k] = r.value;
    }
    lastEmitted.current = out;
    change(out);
  }

  function addRow() {
    emit([...rows, { id: nextId.current++, key: '', kind: 'string', text: '', value: '' }]);
  }

  function updateKey(rowId: number, key: string) {
    emit(rows.map((r) => (r.id === rowId ? { ...r, key } : r)));
  }

  function updateVal(rowId: number, text: string) {
    emit(
      rows.map((r) => {
        if (r.id !== rowId) return r;
        if (r.kind === 'boolean') return { ...r, text, value: text === 'true' };
        if (r.kind === 'number') {
          const trimmed = text.trim();
          const parsed = /^-?\d+(?:\.\d+)?$/.test(trimmed) ? Number(trimmed) : trimmed;
          return { ...r, text, value: parsed };
        }
        return { ...r, text, value: text };
      }),
    );
  }

  function removeRow(rowId: number) {
    emit(rows.filter((r) => r.id !== rowId));
  }

  function toggleMode() {
    if (!rawMode) {
      setRawMode(true);
      return;
    }
    if (isPlainRecord(value)) {
      setRows(toRows(value));
      setRawMode(false);
      return;
    }
    if (typeof value === 'string') {
      try {
        const parsed = JSON.parse(value.trim() || '{}');
        if (isPlainRecord(parsed)) {
          lastEmitted.current = parsed;
          change(parsed);
          setRows(toRows(parsed));
          setRawMode(false);
        } else {
          blur(path);
        }
      } catch {
        blur(path);
      }
    }
  }

  return (
    <fieldset
      className="array-editor object-editor"
      id={id}
      tabIndex={-1}
      aria-describedby={id + '-hint' + (rootError ? ' ' + id + '-error' : '')}
      aria-invalid={!!rootError || hasDuplicates}
      disabled={disabled}
    >
      <legend>
        {field.label}
        {field.required && <span className="required"> *</span>}
      </legend>
      <div className="object-editor-head">
        <p className="array-hint" id={id + '-hint'}>
          {rawMode
            ? 'Edita el objeto en formato JSON válido.'
            : 'Opcional. Agrega metadatos técnicos en pares campo y valor (ej. apn, tecnologia, causa).'}
        </p>
        <Button type="button" variant="ghost" size="sm" disabled={disabled} onClick={toggleMode}>
          {rawMode ? 'Vista de campos' : 'Modo JSON'}
        </Button>
      </div>
      {rootError && (
        <small className="field-error" id={id + '-error'}>
          {rootError}
        </small>
      )}
      {!rawMode && hasDuplicates && (
        <small className="field-error">
          Hay nombres de campo repetidos; al guardar prevalecerá el último valor.
        </small>
      )}
      {rawMode ? (
        <textarea
          className="json-input"
          rows={4}
          aria-label={field.label + ' en JSON'}
          disabled={disabled}
          value={typeof value === 'string' ? value : JSON.stringify(value ?? {}, null, 2)}
          onBlur={() => blur(path)}
          onChange={(e) => {
            lastEmitted.current = e.target.value;
            change(e.target.value);
          }}
        />
      ) : (
        <>
          {rows.length > 0 && (
            <div className="object-rows">
              {rows.map((r, idx) => {
                const keyId = `${id}-k-${r.id}`;
                const valId = `${id}-v-${r.id}`;
                return (
                  <div className="object-row" key={r.id}>
                    <div className="field">
                      <label htmlFor={keyId}>Campo {idx + 1}</label>
                      <Input
                        id={keyId}
                        disabled={disabled || r.kind === 'complex'}
                        placeholder="ej. apn"
                        value={r.key}
                        onBlur={() => blur(path)}
                        onChange={(e) => updateKey(r.id, e.target.value)}
                      />
                    </div>
                    <div className="field">
                      <label htmlFor={valId}>Valor</label>
                      {r.kind === 'complex' ? (
                        <Input
                          id={valId}
                          disabled
                          value={r.text}
                          title="Edita valores complejos desde Modo JSON"
                        />
                      ) : r.kind === 'boolean' ? (
                        <Select
                          id={valId}
                          disabled={disabled}
                          value={r.value ? 'true' : 'false'}
                          onChange={(e) => updateVal(r.id, e.target.value)}
                        >
                          <option value="true">Sí</option>
                          <option value="false">No</option>
                        </Select>
                      ) : (
                        <Input
                          id={valId}
                          disabled={disabled}
                          inputMode={r.kind === 'number' ? 'decimal' : undefined}
                          placeholder="ej. internet.telecom.pe"
                          value={r.text}
                          onBlur={() => blur(path)}
                          onChange={(e) => updateVal(r.id, e.target.value)}
                        />
                      )}
                    </div>
                    <Button
                      className="object-remove"
                      type="button"
                      variant="ghost"
                      size="icon"
                      disabled={disabled}
                      aria-label={`Quitar campo ${r.key || idx + 1}`}
                      onClick={() => removeRow(r.id)}
                    >
                      <Trash2 size={15} />
                    </Button>
                  </div>
                );
              })}
            </div>
          )}
          <Button type="button" variant="outline" disabled={disabled} onClick={addRow}>
            <Plus size={15} /> Agregar campo
          </Button>
        </>
      )}
    </fieldset>
  );
}

export function ArrayEditor({
  path,
  field,
  value,
  change,
  blur,
  errors,
  disabled,
}: {
  path: string;
  field: Field;
  value: Json;
  change: (v: Json) => void;
  blur: (key: string) => void;
  errors: Record<string, string>;
  disabled: boolean;
}) {
  const items = Array.isArray(value) ? value : [];
  const properties = field.spec?.items?.properties;
  const id = 'field-' + path,
    rootError = errors[path];
  const noun =
    path === 'acciones'
      ? 'intervención'
      : path === 'evidencias'
        ? 'evidencia'
        : field.item_ref?.[0] === 'ANTENA'
          ? 'antena'
          : field.item_ref?.[0] === 'EQUIPO'
            ? 'equipo'
            : 'elemento';
  const add = () =>
    change([
      ...items,
      properties
        ? Object.fromEntries(
            Object.entries(properties).map(([key, spec]) => [
              key,
              spec.bsonType === 'date' ? localDate() : '',
            ]),
          )
        : '',
    ]);
  const update = (index: number, key: string, v: string) =>
    change(items.map((item, i) => (i === index ? { ...(item as Row), [key]: v } : item)));
  const primitive = (index: number, v: Json) =>
    change(items.map((item, i) => (i === index ? v : item)));
  return (
    <fieldset
      className="array-editor"
      id={id}
      tabIndex={-1}
      aria-describedby={id + '-hint' + (rootError ? ' ' + id + '-error' : '')}
      aria-invalid={Object.keys(errors).some((key) => key === path || key.startsWith(path + '.'))}
      disabled={disabled}
    >
      <legend>
        {field.label}
        {field.required && <span className="required"> *</span>}
      </legend>
      <p className="array-hint" id={id + '-hint'}>
        Puedes dejar la lista vacía. Completa todos los campos de cada {noun} que agregues.
      </p>
      {rootError && (
        <small className="field-error" id={id + '-error'}>
          {rootError}
        </small>
      )}
      {items.map((item, i) => (
        <fieldset className="array-item" key={i}>
          <legend>
            {human(noun)} {i + 1}
          </legend>
          <Button
            className="array-remove"
            type="button"
            variant="ghost"
            size="icon"
            disabled={disabled}
            aria-label={`Quitar ${noun} ${i + 1}`}
            onClick={() => change(items.filter((_, index) => index !== i))}
          >
            <Trash2 size={15} />
          </Button>
          {properties ? (
            <div className="form-grid">
              {Object.entries(properties).map(([key, spec]) => {
                const controlPath = path + '.' + i + '.' + key,
                  controlId = 'field-' + controlPath,
                  error = errors[controlPath],
                  date = spec.bsonType === 'date',
                  required = field.spec?.items?.required?.includes(key);
                return (
                  <div className={'field ' + (key === 'descripcion' ? 'wide' : '')} key={key}>
                    <label htmlFor={controlId}>
                      {label(key)}
                      {required && <span className="required"> *</span>}
                    </label>
                    <Input
                      id={controlId}
                      disabled={disabled}
                      required={required}
                      aria-invalid={!!error}
                      aria-describedby={
                        [date ? controlId + '-hint' : '', error ? controlId + '-error' : '']
                          .filter(Boolean)
                          .join(' ') || undefined
                      }
                      type={date ? 'datetime-local' : 'text'}
                      maxLength={spec.maxLength}
                      step={date ? 'any' : undefined}
                      value={
                        date ? localDate((item as Row)[key]) : String((item as Row)[key] ?? '')
                      }
                      onBlur={() => blur(controlPath)}
                      onChange={(e) => update(i, key, e.target.value)}
                    />
                    {date && <small id={controlId + '-hint'}>Hora local de Lima</small>}
                    <small
                      className="field-error field-feedback"
                      id={controlId + '-error'}
                      aria-hidden={!error}
                    >
                      {error ?? '\u00a0'}
                    </small>
                  </div>
                );
              })}
            </div>
          ) : (
            <div className="field">
              <label htmlFor={id + '.' + i}>
                {field.item_ref ? 'Seleccionar ' + noun : 'Valor'} *
              </label>
              {field.item_ref ? (
                <ReferenceSelect
                  id={id + '.' + i}
                  table={field.item_ref[0]}
                  label={'Seleccionar ' + noun}
                  value={String(item)}
                  required
                  disabled={disabled}
                  invalid={!!errors[path + '.' + i]}
                  describedBy={errors[path + '.' + i] ? id + '.' + i + '-error' : undefined}
                  onChange={(v) => primitive(i, v ? Number(v) : '')}
                />
              ) : (
                <Input
                  id={id + '.' + i}
                  value={String(item)}
                  aria-invalid={!!errors[path + '.' + i]}
                  aria-describedby={errors[path + '.' + i] ? id + '.' + i + '-error' : undefined}
                  onBlur={() => blur(path + '.' + i)}
                  onChange={(e) =>
                    primitive(
                      i,
                      field.spec?.items?.bsonType === 'string'
                        ? e.target.value
                        : e.target.value === ''
                          ? ''
                          : Number(e.target.value),
                    )
                  }
                />
              )}{' '}
              <small
                className="field-error field-feedback"
                id={id + '.' + i + '-error'}
                aria-hidden={!errors[path + '.' + i]}
              >
                {errors[path + '.' + i] ?? '\u00a0'}
              </small>
            </div>
          )}
        </fieldset>
      ))}
      <Button type="button" variant="outline" size="sm" disabled={disabled} onClick={add}>
        <Plus size={15} />
        Agregar {noun}
      </Button>
    </fieldset>
  );
}
