import { test } from 'node:test';
import assert from 'node:assert/strict';
import { jsonErrors } from '../../web/src/nested-rules.ts';
import { phoneDigits, formatError } from '../../web/src/form-rules.ts';
import { displayName, localDate } from '../../web/src/api.ts';
import { decimalText, exactNumber } from '../../web/src/numbers.ts';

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
