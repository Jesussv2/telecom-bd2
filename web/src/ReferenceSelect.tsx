import { useEffect, useId, useRef, useState, type KeyboardEvent } from 'react';
import { Popover } from 'radix-ui';
import { Check, ChevronsUpDown, LoaderCircle, Search } from 'lucide-react';
import { Input } from '@/components/ui/input';
import { api, displayName } from './api';

type Props = {
  id: string;
  table: string;
  label: string;
  value: string;
  required: boolean;
  disabled: boolean;
  invalid: boolean;
  describedBy?: string;
  station?: string;
  onChange: (value: string) => void;
};

export default function ReferenceSelect({
  id,
  table,
  label,
  value,
  required,
  disabled,
  invalid,
  describedBy,
  station,
  onChange,
}: Props) {
  const [open, setOpen] = useState(false),
    [query, setQuery] = useState(''),
    [items, setItems] = useState<[number, string][]>([]);
  const [loading, setLoading] = useState(false),
    [error, setError] = useState(''),
    [revision, setRevision] = useState(0),
    [active, setActive] = useState(0);
  const [selectedLabel, setSelectedLabel] = useState('');
  const [more, setMore] = useState(false),
    [limit, setLimit] = useState(50);
  const listId = useId();
  const searchRef = useRef<HTMLInputElement>(null);
  useEffect(() => {
    if (!open && !value) {
      setSelectedLabel('');
      return;
    }
    const controller = new AbortController();
    setLoading(true);
    setError('');
    const timer = setTimeout(
      () => {
        const params = new URLSearchParams({
          q: open ? query : '',
          limit: '50',
          ...(value ? { selected: value } : {}),
          ...(station ? { station } : {}),
        });
        api<{
          choices: [number, string][];
          matches?: [number, string][];
          selected_choice?: [number, string] | null;
          more?: boolean;
          limit?: number;
        }>('/choices/' + table + '?' + params, { signal: controller.signal })
          .then((result) => {
            if (controller.signal.aborted) return;
            setItems(result.matches ?? result.choices);
            setMore(result.more ?? false);
            setLimit(result.limit ?? 50);
            setActive(0);
            setSelectedLabel(
              result.selected_choice?.[1] ??
                result.choices.find(([key]) => String(key) === value)?.[1] ??
                'Registro no disponible',
            );
          })
          .catch((e) => {
            if (!controller.signal.aborted) setError(e.message);
          })
          .finally(() => {
            if (!controller.signal.aborted) setLoading(false);
          });
      },
      open ? 180 : 0,
    );
    return () => {
      clearTimeout(timer);
      controller.abort();
    };
  }, [open, query, table, value, station, revision]);
  const options: [string, string][] = items.map(([key, text]) => [String(key), text]);
  if (!required && !query) options.unshift(['', 'Sin especificar']);
  useEffect(() => {
    if (open) document.getElementById(listId + '-' + active)?.scrollIntoView({ block: 'nearest' });
  }, [active, listId, open]);
  function choose(key: string) {
    setSelectedLabel(items.find(([id]) => String(id) === key)?.[1] ?? '');
    onChange(key);
    setOpen(false);
    setQuery('');
  }
  function keyboard(e: KeyboardEvent<HTMLInputElement>) {
    if (['ArrowDown', 'ArrowUp', 'Enter'].includes(e.key)) {
      e.preventDefault();
      if (loading || error || !options.length) return;
      if (e.key === 'Enter') choose(String(options[active]?.[0] ?? options[0][0]));
      else
        setActive(
          (index) => (index + (e.key === 'ArrowDown' ? 1 : -1) + options.length) % options.length,
        );
    }
  }
  return (
    <Popover.Root
      open={open}
      onOpenChange={(next) => {
        setOpen(next);
        if (next) {
          setQuery('');
          setActive(0);
        }
      }}
    >
      <Popover.Trigger asChild>
        <button
          id={id}
          type="button"
          className="reference-trigger"
          role="combobox"
          aria-label={label}
          aria-expanded={open}
          aria-controls={open ? listId : undefined}
          aria-haspopup="listbox"
          aria-required={required}
          aria-invalid={invalid}
          aria-describedby={describedBy}
          disabled={disabled}
          onKeyDown={(e) => {
            if (e.key === 'ArrowDown' || e.key === 'ArrowUp') {
              e.preventDefault();
              setOpen(true);
            }
          }}
        >
          <span className={value ? '' : 'placeholder'}>
            {value
              ? displayName(selectedLabel) || 'Cargando selección…'
              : 'Seleccionar ' + label.toLowerCase()}
          </span>
          <ChevronsUpDown size={15} />
        </button>
      </Popover.Trigger>
      <Popover.Portal>
        <Popover.Content
          role="presentation"
          className="reference-popover"
          align="start"
          sideOffset={5}
          collisionPadding={12}
          onOpenAutoFocus={(e) => {
            e.preventDefault();
            searchRef.current?.focus();
          }}
        >
          <div className="reference-search">
            <Search size={16} />
            <Input
              ref={searchRef}
              aria-label={'Buscar ' + label.toLowerCase()}
              role="combobox"
              aria-expanded="true"
              aria-autocomplete="list"
              aria-controls={listId}
              aria-activedescendant={
                !loading && !error && options[active] ? listId + '-' + active : undefined
              }
              value={query}
              maxLength={150}
              placeholder="Buscar por nombre, código o documento…"
              onChange={(e) => {
                setQuery(e.target.value);
                setLoading(true);
                setActive(0);
              }}
              onKeyDown={keyboard}
            />
          </div>
          <div
            className="reference-options"
            id={listId}
            role="listbox"
            aria-label={'Opciones de ' + label.toLowerCase()}
            aria-busy={loading}
          >
            {loading ? (
              <div className="reference-message" role="status">
                <LoaderCircle size={16} className="spin" />
                Buscando…
              </div>
            ) : error ? (
              <div className="reference-message" role="alert">
                <span>{error}</span>
                <button type="button" onClick={() => setRevision((n) => n + 1)}>
                  Reintentar
                </button>
              </div>
            ) : (
              <>
                {options.map(([key, text], index) => (
                  <button
                    type="button"
                    key={key || 'empty'}
                    id={listId + '-' + index}
                    role="option"
                    tabIndex={-1}
                    aria-selected={key === value}
                    data-active={index === active}
                    onMouseEnter={() => setActive(index)}
                    onMouseDown={(e) => e.preventDefault()}
                    onClick={() => choose(key)}
                  >
                    <span>{displayName(text)}</span>
                    {key === value && <Check size={15} />}
                  </button>
                ))}
                {!options.length && (
                  <div className="reference-message">No encontramos coincidencias.</div>
                )}
              </>
            )}
          </div>
          <div className="reference-help" role="status">
            {more
              ? `Se muestran los primeros ${limit} resultados. Escribe más para acotar la búsqueda. `
              : ''}
            Usa ↑ ↓ para recorrer y Enter para seleccionar.
          </div>
        </Popover.Content>
      </Popover.Portal>
    </Popover.Root>
  );
}
