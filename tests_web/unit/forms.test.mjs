import { test } from 'node:test';
import assert from 'node:assert/strict';
import { jsonErrors } from '../../web/src/nested-rules.ts';
import { phoneDigits, formatError } from '../../web/src/form-rules.ts';
import { displayName, localDate } from '../../web/src/api.ts';
import { decimalText, exactNumber } from '../../web/src/numbers.ts';
import { initial, validate } from '../../web/src/form-validation.ts';

test('Los nombres visibles omiten la marca de la muestra y conservan el resto de la etiqueta', () => {
  assert.equal(displayName('Ana Quispe [DEMO]'), 'Ana Quispe');
  assert.equal(
    displayName('Ana Quispe [DEMO] [COPIA] · DNI 12345678'),
    'Ana Quispe [COPIA] · DNI 12345678',
  );
  assert.equal(displayName('Servicios Demo S.A.C.'), 'Servicios Demo S.A.C.');
});

test('La hora de Lima conserva los milisegundos y una fecha opcional vacía', () => {
  assert.equal(localDate('2026-11-23T00:30:00.007000+00:00'), '2026-11-22T19:30:00.007');
  assert.equal(localDate('2026-11-22T19:30:00.007'), '2026-11-22T19:30:00.007');
  assert.equal(localDate(''), '');
});

test('Errores anidados identifican el elemento y preservan sus metadatos', () => {
  const value = [{ fecha: '2026-02-30T10:00', autor: '', extra: { ticket: 'conservar' } }],
    before = structuredClone(value),
    errors = {};
  jsonErrors(
    value,
    {
      bsonType: 'array',
      items: {
        bsonType: 'object',
        required: ['fecha', 'autor'],
        properties: {
          fecha: { bsonType: 'date' },
          autor: { bsonType: 'string', minLength: 1 },
        },
      },
    },
    'acciones',
    errors,
  );
  assert.deepEqual(Object.keys(errors), ['acciones.0.fecha', 'acciones.0.autor']);
  assert.deepEqual(value, before);
});
test('Los recursos rechazan identificadores inválidos sin convertirlos silenciosamente', () => {
  const errors = {};
  jsonErrors(
    [1, '2', false, 0],
    { bsonType: 'array', items: { bsonType: ['int', 'long'], minimum: 1 } },
    'recursos',
    errors,
  );
  assert.deepEqual(Object.keys(errors), ['recursos.1', 'recursos.2', 'recursos.3']);
});
test('Los formatos peruanos conservan ceros y normalizan celulares', () => {
  assert.equal(phoneDigits('+51 970 000 001'), '970000001');
  assert.equal(phoneDigits('870000001'), null);
  assert.equal(
    formatError({ format: 'documento_peru', document_lengths: { DNI: 8 } }, '00123456', {
      tipo_documento: 'DNI',
    }),
    '',
  );
  assert.match(
    formatError({ format: 'documento_peru', document_lengths: { DNI: 8 } }, '123', {
      tipo_documento: 'DNI',
    }),
    /8 dígitos/,
  );
  assert.equal(formatError({ format: 'periodo_ym' }, '2026-11', {}), '');
  assert.match(formatError({ format: 'periodo_ym' }, '2026-13', {}), /AAAA-MM/);
  assert.match(formatError({ format: 'periodo_ym' }, '11/2026', {}), /AAAA-MM/);
  assert.equal(formatError({ format: 'iccid' }, '8951 0100-0000-0000-001', {}), '');
  assert.match(formatError({ format: 'iccid' }, 'ABC-123', {}), /19 y 20 dígitos/);
  assert.equal(formatError({ format: 'ip' }, '10.42.1.15', {}), '');
  assert.equal(formatError({ format: 'ip' }, '2001:db8::1', {}), '');
  assert.equal(formatError({ format: 'ip' }, '::ffff:192.0.2.1', {}), '');
  assert.match(formatError({ format: 'ip' }, '999.1.1.1', {}), /IP válida/);
});

test('Los números exactos y Extended JSON preservan precisión y formato', () => {
  assert.equal(decimalText('12345678901234567890.25'), true);
  assert.equal(decimalText('NaN'), false);
  assert.equal(exactNumber('1234567.89'), '1,234,567.89');
  assert.equal(exactNumber('-4200'), '-4,200');
  const errors = {};
  jsonErrors(
    { $numberDecimal: '19.5' },
    { bsonType: ['int', 'long', 'double', 'decimal'], minimum: 0, maximum: 50 },
    'metrica',
    errors,
  );
  assert.deepEqual(errors, {});
  jsonErrors(
    { $numberDecimal: '99.5' },
    { bsonType: ['int', 'long', 'double', 'decimal'], minimum: 0, maximum: 50 },
    'metrica',
    errors,
  );
  assert.match(errors.metrica, /rango permitido/);
});

test('initial genera valores por defecto y recorta fechas al editar', () => {
  const entity = {
    storage: 'MongoDB',
    fields: {
      _id: { label: 'ID', kind: 'text', readonly: true },
      servicio: {
        label: 'Servicio',
        kind: 'select',
        enum: ['DATOS', 'VOZ', 'SMS'],
        required: true,
      },
      origen: { label: 'Origen', kind: 'text', required: true },
      periodo: { label: 'Periodo', kind: 'text', format: 'periodo_ym' },
      detalle: { label: 'Detalle', kind: 'json', spec: { bsonType: 'object' } },
      acciones: { label: 'Acciones', kind: 'json', spec: { bsonType: 'array' } },
      fecha_inicio: { label: 'Inicio', kind: 'date', required: true },
      omitido: { label: 'Omitido', kind: 'text' },
    },
  };
  const fresh = initial(entity, undefined, ['omitido']);
  assert.equal('_id' in fresh, false);
  assert.equal('omitido' in fresh, false);
  assert.equal(fresh.servicio, 'DATOS');
  assert.equal(fresh.origen, 'CORE_4G');
  assert.match(String(fresh.periodo), /^\d{4}-\d{2}$/);
  assert.deepEqual(fresh.detalle, {});
  assert.deepEqual(fresh.acciones, []);
  assert.match(String(fresh.fecha_inicio), /^\d{4}-\d{2}-\d{2}$/);

  const editing = initial(entity, {
    servicio: 'SMS',
    fecha_inicio: '2026-11-23T00:00:00+00:00',
  });
  assert.equal(editing.servicio, 'SMS');
  assert.equal(editing.fecha_inicio, '2026-11-23');
});

test('validate aplica reglas cruzadas de CONTRATO, SOLICITUD_ATENCION y grupos obligatorios', () => {
  const contrato = {
    storage: 'Oracle',
    fields: {
      fecha_inicio: { label: 'Inicio', kind: 'date', required: true },
      fecha_fin: { label: 'Fin', kind: 'date' },
    },
  };
  const badContract = validate(
    contrato,
    { fecha_inicio: '2026-11-20', fecha_fin: '2026-11-10' },
    [],
    'CONTRATO',
  );
  assert.match(badContract.fecha_fin, /anterior al inicio/);
  assert.deepEqual(
    validate(contrato, { fecha_inicio: '2026-11-20', fecha_fin: '2026-11-25' }, [], 'CONTRATO'),
    {},
  );

  const solicitud = {
    storage: 'Oracle',
    fields: {
      estado: { label: 'Estado', kind: 'select', required: true },
      fecha_apertura: { label: 'Apertura', kind: 'timestamp', required: true },
      fecha_cierre: { label: 'Cierre', kind: 'timestamp' },
    },
  };
  assert.match(
    validate(
      solicitud,
      { estado: 'CERRADA', fecha_apertura: '2026-11-23T10:00', fecha_cierre: '' },
      [],
      'SOLICITUD_ATENCION',
    ).fecha_cierre,
    /Indica la fecha de cierre/,
  );
  assert.match(
    validate(
      solicitud,
      { estado: 'CERRADA', fecha_apertura: '2026-11-23T10:00', fecha_cierre: '2026-11-23T09:00' },
      [],
      'SOLICITUD_ATENCION',
    ).fecha_cierre,
    /anterior a la apertura/,
  );
  assert.match(
    validate(
      solicitud,
      { estado: 'ABIERTA', fecha_apertura: '2026-11-23T10:00', fecha_cierre: '2026-11-23T11:00' },
      [],
      'SOLICITUD_ATENCION',
    ).fecha_cierre,
    /Deja vacía/,
  );
  assert.deepEqual(
    validate(
      solicitud,
      { estado: 'CERRADA', fecha_apertura: '2026-11-23T10:00', fecha_cierre: '2026-11-23T11:00' },
      [],
      'SOLICITUD_ATENCION',
    ),
    {},
  );

  const estacion = {
    storage: 'Oracle',
    fields: {
      'ubicacion.latitud': { label: 'Lat', kind: 'number', required_with_group: 'ubicacion' },
      'ubicacion.longitud': { label: 'Lon', kind: 'number', required_with_group: 'ubicacion' },
    },
  };
  assert.match(
    validate(
      estacion,
      { 'ubicacion.latitud': '-12.04', 'ubicacion.longitud': '' },
      [],
      'ESTACION_BASE',
    )['ubicacion.longitud'],
    /grupo/,
  );
  assert.deepEqual(
    validate(estacion, { 'ubicacion.latitud': '', 'ubicacion.longitud': '' }, [], 'ESTACION_BASE'),
    {},
  );
});

test('validate aplica reglas de consumos_servicio, registros_conexion y eventos_red', () => {
  const consumo = {
    storage: 'MongoDB',
    fields: {
      servicio: { label: 'Servicio', kind: 'select', required: true },
      unidad: { label: 'Unidad', kind: 'select', required: true },
      cantidad: {
        label: 'Cantidad',
        kind: 'number',
        required: true,
        spec: { minimum: 0, maxAbs: 1e12 },
      },
    },
  };
  assert.match(
    validate(consumo, { servicio: 'DATOS', unidad: 'MIN', cantidad: '10' }, [], 'consumos_servicio')
      .unidad,
    /debe ser MB/,
  );
  assert.match(
    validate(consumo, { servicio: 'SMS', unidad: 'SMS', cantidad: '2.5' }, [], 'consumos_servicio')
      .cantidad,
    /entero/,
  );
  assert.match(
    validate(
      consumo,
      { servicio: 'DATOS', unidad: 'MB', cantidad: '9999999999999' },
      [],
      'consumos_servicio',
    ).cantidad,
    /fuera del rango/,
  );

  const conexion = {
    storage: 'MongoDB',
    fields: {
      inicio: { label: 'Inicio', kind: 'timestamp', required: true },
      fin: { label: 'Fin', kind: 'timestamp' },
      resultado: { label: 'Resultado', kind: 'select', required: true },
      motivo: { label: 'Motivo', kind: 'text' },
    },
  };
  const badConn = validate(
    conexion,
    {
      inicio: '2026-11-23T12:00',
      fin: '2026-11-23T11:30',
      resultado: 'FALLIDA',
      motivo: '',
    },
    [],
    'registros_conexion',
  );
  assert.match(badConn.fin, /anterior al inicio/);
  assert.match(badConn.motivo, /Indica el motivo/);

  const evento = {
    storage: 'MongoDB',
    fields: {
      tipo: { label: 'Tipo', kind: 'select', required: true },
      id_antena: { label: 'Antena', kind: 'select' },
    },
  };
  assert.match(
    validate(evento, { tipo: 'FALLO_ANTENA', id_antena: '' }, [], 'eventos_red').id_antena,
    /antena afectada/,
  );
});
