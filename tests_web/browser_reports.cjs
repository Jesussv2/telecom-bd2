const TEST_BASE = require('./browser_env.cjs');
const {selectValue,selectedValue}=require('./select_control.cjs');
const {chromium}=require(process.env.BD2_PLAYWRIGHT||'C:/Users/Jesus/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright');
const fs=require('node:fs');const path=require('node:path');const assert=require('node:assert/strict');
const accounts=JSON.parse(process.env.WEB_LOGIN_CONFIG);
const folder=path.resolve('evidencias/reportes');fs.mkdirSync(folder,{recursive:true});
const pdfFolder=path.resolve('output/pdf');fs.mkdirSync(pdfFolder,{recursive:true});
(async()=>{
 const browser=await chromium.launch({headless:true,channel:'chrome'});
 const page=await browser.newPage({viewport:{width:1440,height:1000},locale:'es-PE',timezoneId:'America/Lima',acceptDownloads:true});
 const checks=[],errors=[],created=[];page.on('pageerror',e=>errors.push(e.message));page.on('dialog',d=>d.accept());
 const form=()=>page.locator('[data-slot=dialog-content]');
 async function api(route,method='GET',body){return page.evaluate(async({route,method,body})=>{
  const me=await fetch('/api/auth/me').then(r=>r.json());
   const current=['PUT','DELETE'].includes(method)?await fetch('/api'+route).then(r=>r.json()):null;
  const response=await fetch('/api'+route,{method,headers:{'Content-Type':'application/json','X-CSRF-Token':me.csrf,...(current?{'If-Match':current._version}:{})},body:body===undefined?undefined:JSON.stringify(body)});
  return {status:response.status,body:await response.json()};
 },{route,method,body})}
 async function login(user){await page.goto((TEST_BASE+"/"));await page.getByLabel('Usuario',{exact:true}).fill(user);await page.getByLabel('Contraseña',{exact:true}).fill(accounts[user].password);await page.getByRole('button',{name:'Entrar al panel'}).click();await page.getByRole('heading',{name:'Resumen general'}).waitFor()}
 async function settled(){await page.locator('.loading-line').waitFor({state:'hidden'});await page.locator('.report-table').waitFor()}
 async function shot(name){if(await page.getByRole('button',{name:'Cerrar aviso',exact:true}).count())await page.getByRole('button',{name:'Cerrar aviso',exact:true}).click();await page.locator('.sidebar').evaluate(el=>Promise.all(el.getAnimations().map(a=>a.finished.catch(()=>{}))));await page.evaluate(()=>window.scrollTo(0,0));await page.screenshot({path:path.join(folder,name+'.png'),fullPage:true})}
 async function download(format,target){const event=page.waitForEvent('download');await page.getByRole('button',{name:'Descargar '+format.toUpperCase(),exact:true}).click();const file=await event;await file.saveAs(target);assert.equal(await file.failure(),null)}
 try{
  await login('operador');await page.goto((TEST_BASE+"/#/module/ESTACION_BASE"));await page.locator('tbody tr').first().waitFor();
  await selectValue(page.locator('#ESTACION_BASE-filter-departamento'),'15');
  await page.getByText('de 8 registros',{exact:false}).waitFor();
  await selectValue(page.locator('#ESTACION_BASE-filter-provincia'),'1501');
  await selectValue(page.locator('#ESTACION_BASE-filter-ubigeo'),'150122');
  await page.getByText('de 1 registros',{exact:false}).waitFor();assert.equal(await page.locator('tbody tr').count(),1);await shot('01-filtros-ubicacion');
  await page.getByRole('button',{name:'Nueva estación',exact:true}).click();
  await selectValue(form().locator('#field-departamento'),'15');await selectValue(form().locator('#field-provincia'),'1501');await selectValue(form().locator('#field-ubigeo'),'150122');
  await selectValue(form().locator('#field-departamento'),'04');assert.equal(await selectedValue(form().locator('#field-provincia')),'');assert.equal(await form().locator('#field-ubigeo').isDisabled(),true);
  await selectValue(form().locator('#field-provincia'),'0401');await selectValue(form().locator('#field-ubigeo'),'040101');
  await form().locator('#field-codigo').fill('GEOUI-'+Date.now());await form().locator('#field-nombre').fill('Estación temporal Arequipa');await form().locator('#field-direccion').fill('Dirección ficticia de laboratorio');await form().locator('#field-latitud').fill('-16.3988');await form().locator('#field-longitud').fill('-71.5369');
  await form().screenshot({path:path.join(folder,'02-formulario-ubicacion.png')});
  const saved=page.waitForResponse(r=>r.url().endsWith('/api/entities/ESTACION_BASE')&&r.request().method()==='POST'&&r.status()===201);
  await form().getByRole('button',{name:'Crear registro',exact:true}).click();const payload=await(await saved).json();created.push(payload.id);await form().waitFor({state:'hidden'});
  const station=(await api('/entities/ESTACION_BASE/'+payload.id)).body;assert.equal(station.ubigeo,'040101');assert.equal(station.departamento_nombre,'Arequipa');
  assert.equal((await api('/entities/ESTACION_BASE/'+payload.id,'DELETE')).status,200);created.pop();checks.push('Filtros por zona y listas vinculadas; alta y limpieza de estación temporal');
  await page.getByRole('button',{name:'Reportes',exact:true}).click();await settled();
  await page.locator('#report-month').fill('2026-09');await settled();await page.getByText('28 registros',{exact:false}).waitFor();await shot('03-pagos-mensuales');
  await download('csv',path.join(folder,'pagos-septiembre-2026.csv'));await download('pdf',path.join(pdfFolder,'reporte-pagos-septiembre-2026.pdf'));
  assert.ok(fs.readFileSync(path.join(pdfFolder,'reporte-pagos-septiembre-2026.pdf')).subarray(0,4).equals(Buffer.from('%PDF')));checks.push('Pagos por mes y descargas reales de CSV/PDF');
  await page.getByRole('button',{name:'Consumo de servicios',exact:true}).click();await settled();await page.getByRole('heading',{name:'Sin resultados para estos filtros'}).waitFor();
  await page.locator('#report-month').fill('2026-10');await settled();assert.equal(await page.locator('.report-metrics .metric').count(),3);assert.ok((await page.locator('.report-metrics').innerText()).includes('MB'));await shot('04-consumos');
  await page.getByRole('button',{name:'Seguimiento de solicitudes',exact:true}).click();await settled();await page.getByText('20 registros',{exact:false}).waitFor();await selectValue(page.locator('#report-state'),'CERRADA');await settled();await page.getByText('10 registros',{exact:false}).waitFor();checks.push('Consumo por unidad, estados vacíos y solicitudes pendientes/cerradas');
  await page.getByRole('button',{name:'Fallos y eventos de red',exact:true}).click();await settled();
  await selectValue(page.locator('#report-zone-departamento'),'15');await settled();await page.getByText('2 registros',{exact:false}).waitFor();
  await selectValue(page.locator('#report-zone-provincia'),'1501');await selectValue(page.locator('#report-zone-ubigeo'),'150122');await settled();await page.getByRole('heading',{name:'Sin resultados para estos filtros'}).waitFor();
  await selectValue(page.locator('#report-state'),'');await settled();await page.getByText('1 registros',{exact:false}).waitFor();await shot('05-eventos-zona');
  await download('csv',path.join(folder,'eventos-miraflores.csv'));assert.ok(fs.readFileSync(path.join(folder,'eventos-miraflores.csv'),'utf-8').includes('Miraflores'));checks.push('Eventos combinan mes, tipo y ubicación; CSV respeta los filtros');
  await page.setViewportSize({width:390,height:844});await shot('06-reportes-movil');assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
  await selectValue(page.locator('#report-zone-departamento'),'03');await settled();await page.getByRole('heading',{name:'Sin resultados para estos filtros'}).waitFor();assert.equal(await selectedValue(page.locator('#report-zone-provincia')),'');checks.push('Reportes adaptados a móvil y cambio de departamento sin filtros dependientes obsoletos');
  await page.getByRole('button',{name:'Cerrar sesión',exact:true}).click();await login('consulta');await page.goto((TEST_BASE+"/#/reports"));await settled();await download('csv',path.join(folder,'consulta-pagos.csv'));checks.push('El rol de consulta puede utilizar y exportar reportes');
  assert.equal(Object.values((await api('/dashboard')).body.counts).reduce((a,b)=>a+b,0),450);assert.deepEqual(errors,[]);
  fs.writeFileSync(path.join(folder,'resultado.json'),JSON.stringify({date:new Date().toISOString(),checks,errors},null,2));console.log(JSON.stringify({ok:true,checks:checks.length,captures:6,pdf:'output/pdf/reporte-pagos-septiembre-2026.pdf'}));
 }finally{while(created.length){const id=created.pop();await api('/entities/ESTACION_BASE/'+id,'DELETE')}await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
