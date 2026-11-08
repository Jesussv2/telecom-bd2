const base = require('./browser_env.cjs');
const {chromium} = require(process.env.BD2_PLAYWRIGHT || 'C:/Users/Jesus/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright');
const {selectValue} = require('./select_control.cjs');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const accounts = JSON.parse(process.env.WEB_LOGIN_CONFIG);
const folder = process.env.BD2_TEST_EVIDENCE;

(async () => {
  const browser = await chromium.launch({headless:true, channel:'chrome'});
  const context = await browser.newContext({viewport:{width:1440,height:960},locale:'es-PE',timezoneId:'America/Lima'});
  const page = await context.newPage();
  const errors = [], checks = [];
  page.on('pageerror', error => errors.push(error.message));
  async function login(name) {
    await page.goto(base);
    await page.getByLabel('Usuario',{exact:true}).fill(name);
    await page.getByLabel('Contraseña',{exact:true}).fill(accounts[name].password);
    await page.getByRole('button',{name:'Entrar al panel',exact:true}).click();
    await page.getByRole('heading',{name:'Resumen general',exact:true}).waitFor();
    await page.locator('.dash-attention').waitFor();
  }
  async function api(route, method='GET', values) {
    return page.evaluate(async ({route,method,values}) => {
      const me = await fetch('/api/auth/me').then(r => r.json());
      const response = await fetch('/api'+route, {method, headers:{'content-type':'application/json','x-csrf-token':me.csrf}, body:values === undefined ? undefined : JSON.stringify(values)});
      return {status:response.status,body:await response.json()};
    },{route,method,values});
  }
  async function route(name) {
    await page.goto(base+'/#'+name);
    await page.locator('main h1').waitFor();
    await page.locator('.loading-line').waitFor({state:'hidden'});
  }
  try {
    await login('operador');
    const meta = (await api('/meta')).body;
    const dashboard = (await api('/dashboard')).body;
    assert.ok(dashboard.counts || dashboard.pending >= 0);
    checks.push('Acceso y dashboard del operador');
    for (const name of Object.keys(meta.entities)) {
      await route('/module/'+name);
      await page.locator('tbody tr').first().waitFor();
    }
    checks.push('Lectura de los 15 módulos');
    await route('/module/CLIENTE');
    await page.getByRole('button',{name:meta.entities.CLIENTE.create_label,exact:true}).click();
    const dialog = page.getByRole('dialog');
    await dialog.getByRole('button',{name:'Crear registro',exact:true}).click();
    assert.ok(await dialog.locator('[aria-invalid="true"]').count());
    const document = String(80000000 + Date.now() % 10000000);
    await selectValue(dialog.locator('#field-tipo_documento'),'DNI');
    await dialog.locator('#field-numero_documento').fill(document);
    await dialog.locator('#field-nombre').fill('Cliente de prueba aislada');
    await dialog.locator('#field-correo').fill('aislado@example.test');
    await dialog.locator('#field-telefono_contacto').fill('999000999');
    await dialog.getByRole('button',{name:'Crear registro',exact:true}).click();
    await dialog.waitFor({state:'hidden'});
    const found = await api('/entities/CLIENTE?q='+document);
    assert.equal(found.body.total,1);
    const key = found.body.rows[0].id_cliente;
    await page.locator('main input[placeholder]').first().fill(document);
    await page.getByRole('button',{name:'Editar '+key,exact:true}).click();
    await page.getByRole('dialog').locator('#field-nombre').fill('Cliente aislado editado');
    await page.getByRole('button',{name:'Guardar cambios',exact:true}).click();
    await page.getByRole('dialog').waitFor({state:'hidden'});
    assert.equal((await api('/entities/CLIENTE/'+key)).body.nombre,'Cliente aislado editado');
    await page.getByRole('button',{name:'Eliminar '+key,exact:true}).click();
    await page.getByRole('button',{name:'Eliminar registro',exact:true}).click();
    await page.getByRole('dialog').waitFor({state:'hidden'});
    assert.equal((await api('/entities/CLIENTE/'+key)).status,404);
    checks.push('Validación obligatoria y CRUD de cliente desde la interfaz');
    await route('/reports');
    await page.screenshot({path:path.join(folder,'reportes.png'),fullPage:true});
    await page.setViewportSize({width:390,height:844});
    await route('/dashboard');
    await page.locator('.dash-attention').waitFor();
    assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
    await page.screenshot({path:path.join(folder,'movil.png'),fullPage:true});
    checks.push('Reportes y dashboard en ancho móvil');
    await page.setViewportSize({width:1440,height:960});
    await page.getByRole('button',{name:'Cerrar sesión',exact:true}).click();
    await login('consulta');
    await route('/module/CLIENTE');
    await page.locator('tbody tr').first().waitFor();
    assert.equal(await page.getByRole('button',{name:meta.entities.CLIENTE.create_label,exact:true}).count(),0);
    assert.equal(await page.getByRole('button',{name:/^Editar /}).count(),0);
    assert.equal((await api('/entities/CLIENTE','POST',{values:{}})).status,403);
    checks.push('Consulta sin controles ni permiso de escritura');
    assert.deepEqual(errors,[]);
    fs.writeFileSync(path.join(folder,'navegador.json'),JSON.stringify({base,checks,pageErrors:errors},null,2));
    console.log(JSON.stringify({navegador:'APROBADO',recorridos:checks.length}));
  } finally {
    await browser.close();
  }
})().catch(error => {console.error(error);process.exitCode=1;});
