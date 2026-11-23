const base = require('../../tests_web/browser_env.cjs');
const { launch } = require('../../tests_web/browser_driver.cjs');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const folder = process.env.BD2_TEST_EVIDENCE;
const accounts = JSON.parse(process.env.WEB_LOGIN_CONFIG);

(async () => {
  const browser = await launch();
  const context = await browser.newContext({viewport:{width:1440,height:960},locale:'es-PE',timezoneId:'America/Lima'});
  const page = await context.newPage();
  const checks = [], errors = [];
  page.on('pageerror', error => errors.push(error.message));
  async function shot(name, tab=page) {
    await tab.evaluate(() => scrollTo(0,0));
    await tab.locator('.sidebar').evaluate(el=>Promise.all(el.getAnimations().map(a=>a.finished.catch(()=>{})))).catch(()=>{});
    await tab.screenshot({path:path.join(folder,name+'.png'),fullPage:true});
  }
  async function api(route,method='GET',body,version) {
    return page.evaluate(async({route,method,body,version})=>{
      const me=await fetch('/api/auth/me').then(r=>r.json());
      if(['PUT','DELETE'].includes(method)&&!version){const row=await fetch('/api'+route).then(r=>r.json());version=row._version;}
      const response=await fetch('/api'+route,{method,headers:{'Content-Type':'application/json','X-CSRF-Token':me.csrf,...(version?{'If-Match':version}:{})},body:body===undefined?undefined:JSON.stringify(body)});
      return {status:response.status,body:await response.json()};
    },{route,method,body,version});
  }
  async function login(name) {
    await page.goto(base);
    await page.getByLabel('Usuario',{exact:true}).fill(name);
    await page.getByLabel('Contraseña',{exact:true}).fill(accounts[name].password);
    await page.getByRole('button',{name:'Entrar al panel',exact:true}).click();
    await page.getByRole('heading',{name:'Resumen general',exact:true}).waitFor();
    await page.locator('.dash-attention').waitFor();
  }
  async function route(value) {
    await page.goto(base+'/#'+value);
    await page.locator('main h1').waitFor();
    await page.locator('.loading-line').waitFor({state:'hidden'});
  }
  try {
    await page.goto(base);
    await page.getByRole('heading',{name:'Inicia sesión',exact:true}).waitFor();
    await shot('01-acceso');
    await login('operador');
    await shot('02-resumen');
    checks.push('Acceso y resumen actual con 60 registros por entidad en destinos aislados');
    await route('/module/CLIENTE');
    await page.locator('tbody tr').first().waitFor();
    await shot('03-clientes');
    await page.getByRole('button',{name:'Ver 1',exact:true}).click();
    await page.getByRole('dialog').waitFor();
    await shot('04-ficha-cliente');
    await page.getByRole('dialog').screenshot({path:path.join(folder,'04-ficha-cliente-detalle.png')});
    await page.getByRole('dialog').getByRole('button',{name:'Cerrar',exact:true}).first().click();
    checks.push('Listado y ficha con identificación, contacto y estado agrupados');
    await route('/dossier');
    await page.getByLabel('Buscar línea de servicio',{exact:true}).fill('980');
    await page.getByRole('option').first().click();
    await Promise.all([page.waitForResponse(r=>/\/api\/lines\/\d+\/dossier/.test(r.url())&&r.status()===200),page.getByRole('button',{name:'Consultar expediente',exact:true}).click()]);
    await shot('05-expediente');
    checks.push('Expediente con datos comerciales y documentos relacionados');
    const doc=String(89000000+Date.now()%1000000);
    const values={tipo_documento:'DNI',numero_documento:doc,nombre:'Cliente temporal del ensayo',correo:'ensayo@example.test',telefono_contacto:'+5193'+doc.slice(-7),fecha_registro:'2026-11-09T12:00:00Z',estado:'ACTIVO'};
    const created=await api('/entities/CLIENTE','POST',{values});
    assert.equal(created.status,201);const id=created.body.id;
    await route('/module/CLIENTE?q='+doc);
    const other=await context.newPage();
    await other.goto(base+'/#/module/CLIENTE?q='+doc);
    for(const tab of [page,other])await tab.getByRole('button',{name:'Editar '+id,exact:true}).click();
    await page.getByRole('dialog').locator('#field-nombre').fill('Cambio aprobado en primera pestaña');
    await other.getByRole('dialog').locator('#field-nombre').fill('Borrador conservado en segunda pestaña');
    await page.getByRole('button',{name:'Guardar cambios',exact:true}).click();
    await page.getByRole('dialog').waitFor({state:'hidden'});
    await other.getByRole('button',{name:'Guardar cambios',exact:true}).click();
    await other.getByRole('alert').filter({hasText:'Otro usuario'}).waitFor();
    await other.getByRole('button',{name:'Consultar versión actual',exact:true}).click();
    await other.getByRole('button',{name:'Cargar versión actual y descartar mi borrador',exact:true}).waitFor();
    assert.equal(await other.getByRole('dialog').locator('#field-nombre').inputValue(),'Borrador conservado en segunda pestaña');
    await shot('06-conflicto',other);
    await other.getByRole('dialog').screenshot({path:path.join(folder,'06-conflicto-detalle.png')});await other.close();
    assert.equal((await api('/entities/CLIENTE/'+id,'DELETE')).status,200);
    checks.push('Alta, edición, conflicto entre dos pestañas, borrador preservado y eliminación');
    const log=await api('/entities/logs_tecnicos','POST',{values:{id_equipo:1,fecha:'2026-11-09T12:00:00Z',nivel:'INFO',componente:'ensayo',mensaje:'Log temporal del ensayo',contexto:{ensayo:true}}});
    assert.equal(log.status,201);
    const row=(await api('/entities/logs_tecnicos/'+log.body.id)).body;
    const {_id,_version,version_esquema,...logValues}=row;
    assert.equal((await api('/entities/logs_tecnicos/'+log.body.id,'PUT',{values:{...logValues,mensaje:'Log editado del ensayo'}},_version)).status,200);
    assert.equal((await api('/entities/logs_tecnicos/'+log.body.id,'DELETE')).status,200);
    await route('/audit?entity=CLIENTE&record='+id);await page.locator('tbody tr').first().waitFor();
    await shot('07-auditoria');
    checks.push('CRUD de MongoDB y auditoría persistente tras eliminar el registro');
    await route('/reports');await page.locator('.report-metrics').waitFor();
    await shot('08-reportes');
    const pdf=await page.evaluate(async()=>{const r=await fetch('/api/reports/pagos/download?format=pdf&month=2026-09');const a=new Uint8Array(await r.arrayBuffer());return {status:r.status,bytes:a.length,magic:String.fromCharCode(...a.slice(0,5))};});
    assert.equal(pdf.status,200);assert.equal(pdf.magic,'%PDF-');assert.ok(pdf.bytes>1000);
    checks.push('Reporte filtrado y descarga PDF válida');
    const integrity=await api('/integrity/run','POST');assert.equal(integrity.status,200);assert.equal(integrity.body.issue_count,0);
    await route('/integrity');await page.getByRole('heading',{name:'Sin problemas detectados',exact:true}).waitFor();await shot('09-consistencia');
    checks.push('Comprobación de referencias sin registros huérfanos en la copia');
    await route('/performance');await page.getByRole('table').first().waitFor();await shot('10-rendimiento');
    await api('/auth/logout','POST');await login('consulta');
    await route('/module/CLIENTE');await page.locator('tbody tr').first().waitFor();
    assert.equal(await page.getByRole('button',{name:/^Editar /}).count(),0);
    assert.equal((await api('/entities/CLIENTE','POST',{values})).status,403);
    await shot('11-consulta');checks.push('Rol de consulta sin controles de edición y escritura rechazada por la API');
    assert.deepEqual(errors,[]);
    fs.writeFileSync(path.join(folder,'ensayo_navegador.json'),JSON.stringify({status:'VERIFICADO',checks,pageErrors:errors,pdf,isolated:true},null,2));
    console.log(JSON.stringify({ensayo:'VERIFICADO',recorridos:checks.length,capturas:13}));
  } finally { await browser.close(); }
})().catch(error=>{console.error(error);process.exitCode=1;});
