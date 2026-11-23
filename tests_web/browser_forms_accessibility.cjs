const base=require('./browser_env.cjs');
const {launch}=require('./browser_driver.cjs');
const axe=require('../web/node_modules/axe-core');
const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path');
const accounts=JSON.parse(process.env.WEB_LOGIN_CONFIG),folder=process.env.BD2_TEST_EVIDENCE;

(async()=>{
 const browser=await launch();
 const context=await browser.newContext({viewport:{width:1440,height:960},locale:'es-PE',timezoneId:'America/Lima'});
 const page=await context.newPage();page.setDefaultTimeout(12000);
 const result={engine:'Chrome headless; teclado sintetizado y viewport emulado',axe:axe.version,checks:[],scans:[],pageErrors:[],screenReader:'PENDIENTE: no equivale a una sesión con lector de pantalla o dispositivo físico'};
 page.on('pageerror',error=>result.pageErrors.push(error.message));
 page.on('dialog',dialog=>dialog.accept());
 const displayName=name=>String(name).replace(/ \[DEMO\](?=\s|$)/g,'');
 const control=id=>page.locator('[id="'+id+'"]');
 async function api(route,method='GET',values){
  return page.evaluate(async({route,method,values})=>{
   const me=await fetch('/api/auth/me').then(r=>r.json());
   const old=['PUT','DELETE'].includes(method)?await fetch('/api'+route).then(r=>r.json()):null;
   const response=await fetch('/api'+route,{method,headers:{'content-type':'application/json','x-csrf-token':me.csrf,...(old?{'If-Match':old._version}:{})},body:values===undefined?undefined:JSON.stringify(values)});
   return {status:response.status,body:await response.json()};
  },{route,method,values});
 }
 async function route(value){await page.goto(base+'/#'+value);await page.locator('main h1').waitFor();await page.locator('main .loading-line').waitFor({state:'hidden'});}
 async function login(){await page.getByLabel('Usuario',{exact:true}).fill('operador');await page.getByLabel('Contraseña',{exact:true}).fill(accounts.operador.password);await page.getByRole('button',{name:'Entrar al panel',exact:true}).click();await page.locator('main h1').waitFor();await page.locator('main .loading-line').waitFor({state:'hidden'});}
 async function screenshot(name){await page.screenshot({path:path.join(folder,name+'.png'),fullPage:!(await page.getByRole('dialog').count())});}
 async function scan(name){
  await page.evaluate(axe.source);
  const report=await page.evaluate(async()=>await axe.run(document,{runOnly:{type:'tag',values:['wcag2a','wcag2aa','wcag21a','wcag21aa','wcag22aa']}}));
  const compact=items=>items.map(item=>({id:item.id,impact:item.impact,help:item.help,nodes:item.nodes.map(node=>({target:node.target,summary:node.failureSummary,any:node.any.map(check=>({id:check.id,data:check.data,message:check.message}))}))}));
  const review=await page.evaluate(issues=>{
   const color=text=>{const numbers=text.match(/[\d.]+/g)?.map(Number)??[0,0,0];return [...numbers.slice(0,3),numbers[3]??1]};
   const over=(a,b)=>a.slice(0,3).map((v,i)=>v*a[3]+b[i]*(1-a[3]));
   const luminance=rgb=>rgb.map(v=>{v/=255;return v<=.04045?v/12.92:((v+.055)/1.055)**2.4}).reduce((sum,v,i)=>sum+v*[.2126,.7152,.0722][i],0);
   return issues.flatMap(issue=>issue.nodes.map(node=>{
    const target=node.target[0],element=typeof target==='string'?document.querySelector(target):null;if(!element)return {rule:issue.id,target,review:'NO_LOCALIZADO'};
    if(issue.id==='aria-valid-attr-value')return {rule:issue.id,target,controls:(element.getAttribute('aria-controls')??'').split(' ').filter(Boolean).map(id=>({id,present:!!document.getElementById(id),role:document.getElementById(id)?.getAttribute('role')}))};
    if(issue.id==='aria-hidden-focus')return {rule:issue.id,target,radixGuard:element.hasAttribute('data-radix-focus-guard'),inert:element.inert,review:'Recorrido de teclado con foco contenido; no verificación auditiva'};
    if(issue.id==='color-contrast'){
     let bg=[255,255,255],chain=[],cursor=element,unsupported=false;while(cursor){chain.unshift(cursor);cursor=cursor.parentElement;}
     for(const item of chain){const style=getComputedStyle(item);if(style.backgroundImage!=='none')unsupported=true;bg=over(color(style.backgroundColor),bg);}
     const style=getComputedStyle(element),fg=over(color(style.color),bg),a=luminance(fg),b=luminance(bg),ratio=(Math.max(a,b)+.05)/(Math.min(a,b)+.05);
     return {rule:issue.id,target,ratio:+ratio.toFixed(2),threshold:4.5,unsupported,review:'Colores calculados de texto y ancestros; inspección visual de la superficie opaca'};
    }
    return {rule:issue.id,target,review:'PENDIENTE'};
   }));
  },compact(report.incomplete));
  const modal=await page.getByRole('dialog').count();
  if(modal){assert.equal(await page.evaluate(()=>document.getElementById('root').inert),true);const rect=await page.getByRole('dialog').boundingBox();assert.ok(rect.x>=0&&rect.y>=-1&&rect.x+rect.width<=page.viewportSize().width+1&&rect.y+rect.height<=page.viewportSize().height+1);}
  for(const item of review){if(item.controls)assert.ok(item.controls.every(control=>control.present));if(item.ratio&&!item.unsupported)assert.ok(item.ratio>=item.threshold,JSON.stringify(item));}
  result.scans.push({name,violations:compact(report.violations),incomplete:compact(report.incomplete),review,passes:report.passes.length});
 }
 async function closeModal(){await page.keyboard.press('Escape');await page.getByRole('dialog').waitFor({state:'hidden'});}
 async function focused(id){await page.waitForFunction(expected=>document.activeElement?.id===expected,id);}
 async function noOverflow(){assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth),false);}
 function formValues(entity,row){const out={};for(const[key,field]of Object.entries(entity.fields)){if(field.readonly)continue;let value=row;for(const part of key.split('.'))value=value?.[part];if(value!==undefined&&value!==null)out[key]=value;}return out;}
 let downloads=0;page.on('download',()=>downloads++);
 try{
  await page.goto(base);await login();
  const meta=(await api('/meta')).body,client=(await api('/entities/CLIENTE/1')).body;
  await page.locator('.dash-attention').waitFor();await scan('Dashboard y nombres accesibles');
  await route('/module/PAGO');
  await page.getByRole('button',{name:meta.entities.PAGO.create_label,exact:true}).click();
  await control('field-id_contrato').click();
  await page.getByRole('option').first().waitFor();
  if(Number(process.env.BD2_TEST_COPIES)===2)await page.getByText('Se muestran los primeros 50 resultados.',{exact:false}).waitFor();
  const term=client.nombre.split(' ')[0];
  await page.getByRole('combobox',{name:'Buscar contrato',exact:true}).fill(term);
  const expected=(await api('/choices/CONTRATO?q='+encodeURIComponent(term)+'&limit=50')).body.matches;
  await page.getByRole('option').filter({hasText:displayName(expected[0][1])}).waitFor();
  assert.equal(await page.getByRole('option').count(),expected.length);
  await scan('Contratos por nombre de cliente');await screenshot('fase4-selector-contratos');
  await page.keyboard.press('ArrowDown');await page.keyboard.press('Enter');
  assert.ok((await control('field-id_contrato').innerText()).includes(displayName(expected[expected.length>1?1:0][1])));
  await closeModal();
  await page.waitForFunction(name=>document.activeElement?.textContent.trim()===name,meta.entities.PAGO.create_label);
  result.checks.push('Coincidencias del servidor seleccionables por teclado, contexto comercial y límite visible');

  await page.getByRole('button',{name:meta.entities.PAGO.create_label,exact:true}).click();
  const choicesPattern='**/api/choices/CONTRATO?*';
  await page.route(choicesPattern,request=>request.abort('failed'));
  await control('field-id_contrato').click();await page.getByRole('button',{name:'Reintentar',exact:true}).waitFor();
  await page.unroute(choicesPattern);await page.getByRole('button',{name:'Reintentar',exact:true}).click();await page.getByRole('option').first().waitFor();
  await page.getByRole('combobox',{name:'Buscar contrato',exact:true}).fill('zzzzsincoincidencias');
  await page.getByText('No encontramos coincidencias.',{exact:true}).waitFor();
  await page.keyboard.press('Escape');await closeModal();result.checks.push('Selector con fallo de conexión, reintento y vacío real');

  await route('/module/CONTRATO?view=1');await page.getByRole('dialog').waitFor();await page.locator('.record-details .loading-line').waitFor({state:'hidden'});
  assert.ok((await page.getByRole('dialog').innerText()).includes(displayName(client.nombre)));
  assert.ok((await page.getByRole('dialog').innerText()).includes(client.numero_documento));
  assert.ok((await page.getByRole('dialog').innerText()).includes('S/'));
  await scan('Ficha de contrato por enlace directo');await screenshot('fase4-ficha-contrato');
  await page.setViewportSize({width:390,height:844});await noOverflow();await screenshot('fase4-ficha-contrato-movil');await scan('Ficha móvil');
  await closeModal();await page.setViewportSize({width:1440,height:960});
  await page.locator('.row-actions button[aria-label^="Ver "]').first().click();await page.locator('.record-details .loading-line').waitFor({state:'hidden'});
  assert.ok((await page.getByRole('dialog').innerText()).includes('DNI'));await closeModal();
  result.checks.push('Fichas desde listado y enlace directo con nombres y documentos, ID secundario y ancho móvil');

  const detailPattern='**/api/entities/CONTRATO/1/details';
  await page.route(detailPattern,r=>r.fulfill({status:503,contentType:'application/json',body:JSON.stringify({detail:'No se pudo consultar la ficha. Reintenta.'})}));
  await route('/module/CONTRATO?view=1');await page.getByRole('dialog').getByRole('button',{name:'Reintentar',exact:true}).waitFor();
  await page.unroute(detailPattern);await page.getByRole('dialog').getByRole('button',{name:'Reintentar',exact:true}).click();
  await page.getByRole('dialog').getByText(displayName(client.nombre),{exact:false}).waitFor();await closeModal();
  result.checks.push('Fallo de ficha recuperable sin presentar IDs como nombres');

  const incident=(await api('/entities/reportes_incidencia?page_size=1')).body.rows[0],key=incident._id;
  await route('/module/reportes_incidencia?q='+key);await page.getByRole('button',{name:'Editar '+key,exact:true}).click();
  await control('field-acciones.0.descripcion').fill('');await control('field-acciones.0.autor').fill('');
  await page.getByRole('button',{name:'Agregar evidencia',exact:true}).click();
  let writes=0;const countWrites=request=>{if(request.method()==='PUT'&&request.url().includes('/entities/reportes_incidencia/'+key))writes++};page.on('request',countWrites);
  await page.getByRole('button',{name:'Guardar cambios',exact:true}).click();await focused('field-acciones.0.descripcion');assert.equal(writes,0);
  for(const id of ['field-acciones.0.descripcion','field-acciones.0.autor','field-evidencias.0.nombre','field-evidencias.0.ruta','field-evidencias.0.tipo']){
   assert.equal(await control(id).getAttribute('aria-invalid'),'true');assert.ok((await control(id).getAttribute('aria-describedby')).includes(id+'-error'));
  }
  const associations=await page.getByRole('dialog').locator('label[for]').evaluateAll(labels=>labels.filter(label=>!document.getElementById(label.htmlFor)).map(label=>label.htmlFor));assert.deepEqual(associations,[]);
  await scan('Incidencia con errores anidados');await screenshot('fase4-incidencia-errores');
  await page.setViewportSize({width:390,height:844});await noOverflow();await screenshot('fase4-incidencia-errores-movil');await scan('Errores anidados en móvil');await page.setViewportSize({width:1440,height:960});
  await control('field-acciones.0.descripcion').fill('Inspección de antena conservada');await control('field-acciones.0.autor').fill('Ana Demo [PRUEBA]');
  await control('field-evidencias.0.nombre').fill('Foto de inspección');await control('field-evidencias.0.ruta').fill('evidencias/antena.png');await control('field-evidencias.0.tipo').fill('image/png');
  const updatePattern='**/api/entities/reportes_incidencia/'+key;
  await page.route(updatePattern,async request=>{if(request.request().method()==='PUT')await request.fulfill({status:422,contentType:'application/json',body:JSON.stringify({detail:'Revisa el responsable de la intervención.',errors:{'acciones.0.autor':'Confirma el responsable.'}})});else await request.continue();});
  await page.getByRole('button',{name:'Guardar cambios',exact:true}).click();await focused('field-acciones.0.autor');
  assert.equal(await control('field-acciones.0.descripcion').inputValue(),'Inspección de antena conservada');
  await page.unroute(updatePattern);await control('field-acciones.0.autor').fill('Ana Demo [PRUEBA]');
  await page.getByRole('button',{name:'Guardar cambios',exact:true}).click();await page.getByRole('dialog').waitFor({state:'hidden'});
  assert.equal((await api('/entities/reportes_incidencia/'+key)).body.acciones[0].autor,'Ana Demo [PRUEBA]');page.off('request',countWrites);
  result.checks.push('Validación local y del servidor por elemento, foco exacto y borrador conservado tras 422');

  await page.getByRole('button',{name:'Editar '+key,exact:true}).click();await control('field-diagnostico').fill('Borrador que debe conservarse');
  const current=(await api('/entities/reportes_incidencia/'+key)).body,parallel=formValues(meta.entities.reportes_incidencia,current);parallel.diagnostico='Cambio paralelo de otro operador';
  assert.equal((await api('/entities/reportes_incidencia/'+key,'PUT',{values:parallel})).status,200);
  await page.getByRole('button',{name:'Guardar cambios',exact:true}).click();await page.getByRole('heading',{name:'Revisa el cambio antes de continuar'}).waitFor();
  assert.equal(await control('field-diagnostico').inputValue(),'Borrador que debe conservarse');await page.getByRole('button',{name:'Consultar versión actual'}).click();
  await page.getByText('Cambio paralelo de otro operador',{exact:true}).waitFor();await screenshot('fase4-conflicto');
  for(let i=0;i<18;i++){await page.keyboard.press('Tab');assert.equal(await page.evaluate(()=>!!document.activeElement?.closest('[role="dialog"]')),true);}
  await closeModal();result.checks.push('Conflicto real entre escritores, comparación y foco contenido en el diálogo');

  const sourceClient=(await api('/entities/CLIENTE/1')).body,values=formValues(meta.entities.CLIENTE,sourceClient);
  Object.assign(values,{numero_documento:'79878787',telefono_contacto:'+51939878787',nombre:'Cliente temporal con auditoría'});
  const created=await api('/entities/CLIENTE','POST',{values});assert.equal(created.status,201);const clientKey=created.body.id;
  await route('/module/CLIENTE?q=79878787');await page.getByRole('button',{name:'Eliminar '+clientKey,exact:true}).click();
  const confirmation=page.getByRole('dialog');assert.ok((await confirmation.innerText()).includes('Cliente temporal con auditoría'));
  assert.ok((await confirmation.innerText()).includes('Las dependencias'));assert.ok((await confirmation.innerText()).includes('historial de cambios se conservará'));
  await scan('Confirmación de eliminación');await screenshot('fase4-confirmacion');
  await confirmation.getByRole('button',{name:'Eliminar registro',exact:true}).click();await confirmation.waitFor({state:'hidden'});
  assert.equal((await api('/entities/CLIENTE/'+clientKey)).status,404);assert.ok((await api('/audit?entity=CLIENTE&record='+clientKey)).body.total>=2);
  await route('/module/CLIENTE?q='+client.numero_documento);await page.getByRole('button',{name:'Eliminar 1',exact:true}).click();await page.getByRole('button',{name:'Eliminar registro',exact:true}).click();
  await page.getByRole('dialog').getByRole('alert').waitFor();assert.equal((await api('/entities/CLIENTE/1')).status,200);await closeModal();
  result.checks.push('Eliminar un registro con auditoría conserva su historial; las dependencias bloquean el borrado');

  await route('/reports');await page.getByRole('button',{name:'Descargar CSV',exact:true}).waitFor();await scan('Reportes');
  for(const format of ['CSV','PDF']){
   const[download]=await Promise.all([page.waitForEvent('download'),page.getByRole('button',{name:'Descargar '+format,exact:true}).click()]);
   const data=fs.readFileSync(await download.path());assert.ok(data.length>20);if(format==='PDF')assert.equal(data.subarray(0,4).toString(),'%PDF');assert.equal(await download.failure(),null);
  }
  const initialDownloads=downloads,downloadPattern='**/api/reports/*/download?*';
  await page.route(downloadPattern,r=>r.fulfill({status:200,contentType:'text/html',body:'<html>No es el reporte</html>'}));
  await page.getByRole('button',{name:'Descargar CSV',exact:true}).click();await page.getByText('El servidor no devolvió el archivo solicitado.',{exact:false}).waitFor();assert.equal(downloads,initialDownloads);await page.unroute(downloadPattern);
  await page.route(downloadPattern,r=>r.abort('failed'));await page.getByRole('button',{name:'Descargar PDF',exact:true}).click();await page.getByText('No se pudo conectar con el servidor local.',{exact:false}).waitFor();await page.unroute(downloadPattern);
  result.checks.push('CSV/PDF reales válidos; respuesta HTML y fallo de red no generan falsas descargas');

  let releaseDownload;const held=new Promise(resolve=>releaseDownload=resolve);let arrived;const requested=new Promise(resolve=>arrived=resolve);
  await page.route(downloadPattern,async r=>{arrived();await held;try{await r.fulfill({status:200,contentType:'text/csv',body:'campo\nvalor\n'});}catch{}});
  await page.getByRole('button',{name:'Descargar CSV',exact:true}).click();await requested;
  await page.evaluate(()=>location.hash='/dashboard');await page.locator('.dash-attention').waitFor();releaseDownload();await page.unroute(downloadPattern);assert.equal(downloads,initialDownloads);
  result.checks.push('Descarga pendiente cancelada al cambiar de sección');

  await page.evaluate(()=>{window.expiredCount=0;window.addEventListener('telecom:expired',()=>window.expiredCount++)});
  for(const format of ['CSV','PDF']){
   await route('/reports');let requests=0;
   await page.route(downloadPattern,r=>{requests++;return r.fulfill({status:401,contentType:'application/json',body:JSON.stringify({detail:'Tu sesión terminó. Inicia sesión de nuevo.'})})});
   await page.getByRole('button',{name:'Descargar '+format,exact:true}).click();await page.getByRole('heading',{name:'Inicia sesión',exact:true}).waitFor();
   await page.getByText('Tu sesión terminó.',{exact:false}).waitFor();assert.equal(requests,1);assert.equal(downloads,initialDownloads);assert.equal(await page.getByRole('button',{name:'Reintentar',exact:true}).count(),0);
   await scan('Sesión vencida al descargar '+format);await page.unroute(downloadPattern);await login();
  }
  result.checks.push('Sesión vencida en CSV y PDF devuelve al acceso una vez, sin reintentos ni archivos');
  await route('/reports');await page.getByRole('button',{name:'Descargar CSV',exact:true}).waitFor();
  const reportPattern=/\/api\/reports\/pagos\?/;let expiredJson=0;
  await page.route(reportPattern,r=>{expiredJson++;return r.fulfill({status:401,contentType:'application/json',body:JSON.stringify({detail:'Tu sesión terminó.'})})});
  await page.getByRole('button',{name:'Actualizar',exact:true}).click();await page.getByRole('heading',{name:'Inicia sesión',exact:true}).waitFor();assert.equal(expiredJson,1);await page.unroute(reportPattern);
  result.checks.push('Las consultas JSON aplican la misma salida por sesión vencida');
  assert.deepEqual(result.pageErrors,[]);
  const violations=result.scans.flatMap(scan=>scan.violations.map(violation=>({state:scan.name,id:violation.id,nodes:violation.nodes.length})));
  assert.deepEqual(violations,[],'Revisar las infracciones confirmadas de accesibilidad');
  result.status='VERIFICADO';
 }catch(error){result.status='FALLIDO';result.error=error.stack;await screenshot('fase4-fallo');process.exitCode=1;}
 finally{fs.writeFileSync(path.join(folder,'formularios_accesibilidad.json'),JSON.stringify(result,null,2));console.log(JSON.stringify({fase4:result.status,checks:result.checks.length,scans:result.scans.length,error:result.error}));await browser.close();}
})();
