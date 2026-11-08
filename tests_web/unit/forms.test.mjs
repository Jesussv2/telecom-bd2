import { test } from 'node:test';
import assert from 'node:assert/strict';
import { jsonErrors } from '../../web/src/nested-rules.ts';
import { phoneDigits, formatError } from '../../web/src/form-rules.ts';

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
        properties: { fecha: { bsonType: 'date' }, autor: { bsonType: 'string', minLength: 1 } },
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
});
