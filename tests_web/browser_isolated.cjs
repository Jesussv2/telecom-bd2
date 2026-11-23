const base = require('./browser_env.cjs');
const {launch}=require('./browser_driver.cjs');
const {selectValue} = require('./select_control.cjs');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const accounts = JSON.parse(process.env.WEB_LOGIN_CONFIG);
const folder = process.env.BD2_TEST_EVIDENCE;

(async () => {
  const browser = await launch();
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
      const current = ['PUT','DELETE'].includes(method) ? await fetch('/api'+route).then(r=>r.json()) : null;
      const response = await fetch('/api'+route, {method, headers:{'content-type':'application/json','x-csrf-token':me.csrf,...(current?{'If-Match':current._version}:{})}, body:values === undefined ? undefined : JSON.stringify(values)});
      return {status:response.status,body:await response.json()};
    },{route,method,values});
  }
  async function route(name) {
    await page.goto(base+'/#'+name);
    await page.locator('main h1').waitFor();
    await page.locator('.loading-line').waitFor({state:'hidden'});
  }
  try {
    await page.goto(base);
    await page.getByLabel('Usuario',{exact:true}).fill('persona.prueba');
    await page.getByLabel('Contraseña',{exact:true}).fill(accounts['persona.prueba'].password);
    await page.getByRole('button',{name:'Entrar al panel',exact:true}).click();
    await page.getByRole('heading',{name:'Cambia tu contraseña inicial',exact:true}).waitFor();
    assert.equal((await api('/meta')).status,403);
    await page.getByLabel('Contraseña actual',{exact:true}).fill(accounts['persona.prueba'].password);
    const personalPassword='Elegida solo en la prueba aislada!';
    await page.getByLabel('Nueva contraseña',{exact:true}).fill(personalPassword);
    await page.getByLabel('Repite la nueva contraseña',{exact:true}).fill(personalPassword);
    await page.getByRole('button',{name:'Guardar contraseña y cerrar sesiones',exact:true}).click();
    await page.getByRole('button',{name:'Entrar al panel',exact:true}).waitFor();
    assert.equal((await api('/auth/me')).status,401);
    accounts['persona.prueba'].password=personalPassword;
    await login('persona.prueba');
    const template=(await api('/entities/CLIENTE/1')).body;
    const {id_cliente,_version,...personalValues}=template;
    const personalClient=await api('/entities/CLIENTE','POST',{values:{...personalValues,numero_documento:'89898989',nombre:'Persona aislada',correo:'personal@example.test',telefono_contacto:'999888777'}});
    assert.equal(personalClient.status,201,JSON.stringify(personalClient.body));
    const audit=(await api('/audit?entity=CLIENTE&record='+personalClient.body.id+'&user=persona.prueba')).body;
    assert.ok(audit.rows.some(row=>row.usuario==='persona.prueba'));
    assert.equal((await api('/entities/CLIENTE/'+personalClient.body.id,'DELETE')).status,200);
    await page.getByRole('button',{name:'Cerrar sesión',exact:true}).click();
    checks.push('Primer acceso individual, cambio de clave, revocación y autoría en auditoría');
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
    const decimal='0.1234567890123456789012345678901234',edited='0.1234567890123456789012345678901235';
    const origin='DEC-'+Date.now();
    const stamp='2099-01-10T12:00:00.789000+00:00';
    const detalle={lectura:{$date:stamp}, referencia:{$oid:'0123456789abcdef01234567'}};
    const createdDecimal=await api('/entities/consumos_servicio','POST',{values:{id_linea:1,fecha:stamp,servicio:'DATOS',cantidad:decimal,unidad:'MB',origen:origin,detalle}});
    assert.equal(createdDecimal.status,201);
    const decimalKey=createdDecimal.body.id;
    await route('/module/consumos_servicio');
    const line=(await api('/entities/LINEA/1')).body;
    assert.match(line.iccid,/^\d{20}$/);
    const search=page.locator('main input[placeholder]').first();
    await search.fill(line.iccid);
    const [matched]=await Promise.all([
      page.waitForResponse(response => {
        const url=new URL(response.url());
        return url.pathname==='/api/entities/consumos_servicio' && url.searchParams.get('q')===line.iccid;
      }),
      search.press('Enter'),
    ]);
    assert.equal(matched.status(),200);
    const {rows}=await matched.json();
    assert.ok(rows.some(row=>row._id===decimalKey));
    assert.ok(rows.every(row=>row.id_linea===1));
    await page.getByRole('button',{name:'Editar '+decimalKey,exact:true}).click();
    await page.getByRole('dialog').locator('#field-cantidad').fill(edited);
    await page.getByRole('button',{name:'Guardar cambios',exact:true}).click();
    await page.getByRole('dialog').waitFor({state:'hidden'});
    const saved=(await api('/entities/consumos_servicio/'+decimalKey)).body;
    assert.equal(saved.cantidad,edited);
    assert.equal(saved.fecha,stamp);
    assert.deepEqual(saved.detalle,detalle);
    checks.push('Búsqueda por ICCID y edición de consumo con fecha y tipos BSON preservados');
    await page.getByRole('button',{name:meta.entities.consumos_servicio.create_label,exact:true}).click();
    const objDialog = page.getByRole('dialog');
    await objDialog.getByRole('button',{name:'Agregar campo',exact:true}).click();
    await objDialog.locator('#field-detalle .object-row input').nth(0).fill('apn');
    await objDialog.locator('#field-detalle .object-row input').nth(1).fill('internet.telecom.pe');
    await objDialog.getByRole('button',{name:'Modo JSON',exact:true}).click();
    assert.deepEqual(JSON.parse(await objDialog.locator('#field-detalle textarea.json-input').inputValue()),{apn:'internet.telecom.pe'});
    await objDialog.getByRole('button',{name:'Vista de campos',exact:true}).click();
    assert.equal(await objDialog.locator('#field-detalle .object-row input').nth(1).inputValue(),'internet.telecom.pe');
    page.once('dialog',d=>d.accept());
    await objDialog.getByRole('button',{name:'Cancelar',exact:true}).click();
    await objDialog.waitFor({state:'hidden'});
    checks.push('Editor de objetos (ObjectEditor) sincroniza pares y Modo JSON');
    await route('/dossier');
    await page.locator('#dossier-line').click();
    await page.locator('#dossier-line').fill(line.numero);
    await page.locator('#line-option-1').waitFor();
    await page.locator('#line-option-1').click();
    await page.getByRole('button',{name:'Consultar expediente',exact:true}).click();
    await page.locator('#dossier-result').waitFor();
    await route('/audit');
    await page.locator('tbody tr').first().waitFor();
    await route('/integrity');
    await page.getByRole('heading',{name:'Consistencia entre motores',exact:true}).waitFor();
    await route('/performance');
    await page.locator('main h1').waitFor();
    checks.push('Vistas de expediente, auditoría, consistencia y rendimiento operativas sin errores');
    await route('/reports');
    await Promise.all([page.waitForResponse(r=>r.url().includes('/api/reports/consumos?')&&r.status()===200),
      page.locator('.module-tabs').getByRole('button',{name:'Consumo de servicios',exact:true}).click()]);
    await Promise.all([page.waitForResponse(r=>r.url().includes('/api/reports/consumos?')&&r.url().includes('2099-01')&&r.status()===200),
      page.locator('#report-month').fill('2099-01')]);
    await page.locator('.report-metrics strong').filter({hasText:edited}).waitFor();
    assert.equal((await api('/entities/consumos_servicio/'+decimalKey,'DELETE')).status,200);
    checks.push('Edición y visualización decimal de 34 cifras sin redondeo');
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
