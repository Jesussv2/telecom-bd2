// No permite ejecutar recorridos con escrituras sobre la demostración.
const assert = require('node:assert/strict');
const tag = process.env.BD2_TEST_RUN_ID || '';
assert.match(tag, /^[a-f0-9]{12}$/, 'Ejecuta scripts/Validar-Proyecto.ps1 para usar bases aisladas.');
const base = process.env.BD2_TEST_BASE_URL;
assert.equal(base, 'http://127.0.0.1:5173', 'El navegador solo usa el servidor de pruebas reservado.');
const configs = JSON.parse(process.env.WEB_DB_CONFIG || '{}');
for (const role of ['operator', 'reader']) {
  assert.equal(configs[role]?.mongo_db, 'telecom_test_' + tag, 'Base MongoDB ajena a esta prueba.');
  assert.equal(configs[role]?.oracle_user, 'BD2_T_' + tag.toUpperCase() + (role === 'operator' ? '_O' : '_R'));
}
module.exports = base;
