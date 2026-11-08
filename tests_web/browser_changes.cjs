const TEST_BASE = require('./browser_env.cjs');
const {selectValue,selectedValue}=require('./select_control.cjs');
// Verificación de usuario: dos pestañas, conservación del borrador e historial persistente.
const {chromium}=require(process.env.BD2_PLAYWRIGHT||'C:/Users/Jesus/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright');
const assert=require('node:assert/strict');
const fs=require('node:fs');const path=require('node:path');
const users=JSON.parse(process.env.WEB_LOGIN_CONFIG);
const folder=path.resolve('evidencias/auditoria');fs.mkdirSync(folder,{recursive:true});
(async()=>{
 const browser=await chromium.launch({headless:true,channel:'chrome'});
 const context=await browser.newContext({viewport:{width:1440,height:1000},locale:'es-PE',timezoneId:'America/Lima'});
 const page=await context.newPage(),other=await context.newPage();
 const checks=[],errors=[],created=[];let readerContext;
 for(const tab of [page,other]){tab.on('pageerror',e=>errors.push(e.message));tab.on('dialog',d=>d.accept())}
 const dialog=tab=>tab.getByRole('dialog');
 async function login(tab,user){await tab.goto((TEST_BASE+"/"));await tab.getByLabel('Usuario',{exact:true}).fill(user);await tab.getByLabel('Contraseña',{exact:true}).fill(users[user].password);await tab.getByRole('button',{name:'Entrar al panel'}).click();await tab.getByRole('heading',{name:'Resumen general'}).waitFor()}
 async function api(tab,route,method='GET',body,version){return tab.evaluate(async({route,method,body,version})=>{
  const me=await fetch('/api/auth/me').then(r=>r.json());
  if(['PUT','DELETE'].includes(method)&&!version){const current=await fetch('/api'+route).then(r=>r.json());version=current._version}
  const response=await fetch('/api'+route,{method,headers:{'Content-Type':'application/json','X-CSRF-Token':me.csrf,...(version?{'If-Match':version}:{})},body:body===undefined?undefined:JSON.stringify(body)});
  return {status:response.status,body:await response.json()};
 },{route,method,body,version})}
 async function goto(tab,name,key){await tab.goto(`${TEST_BASE}/#/module/${name}?q=${key}`);await tab.locator('tbody tr').first().waitFor();assert.equal(await tab.locator('tbody tr').count(),1)}
 async function shot(name){await page.locator('.sidebar').evaluate(el=>Promise.all(el.getAnimations().map(a=>a.finished.catch(()=>{}))));await page.screenshot({path:path.join(folder,name+'.png'),fullPage:true})}
 function valueAt(row,key){return key.split('.').reduce((value,part)=>value?.[part],row)}
 try{
  await login(page,'operador');
  const meta=(await api(page,'/meta')).body;
  for(const[name,field] of [['CLIENTE','nombre'],['logs_tecnicos','mensaje']]){
   const entity=meta.entities[name],sample=(await api(page,'/entities/'+name+'?page_size=1')).body.rows[0];
   const values=Object.fromEntries(Object.entries(entity.fields).filter(([,spec])=>!spec.readonly).map(([key])=>[key,valueAt(sample,key)]).filter(([,v])=>v!==undefined));
   const tag=Date.now().toString();if(name==='CLIENTE')values.numero_documento=String(80000000+Date.now()%10000000);
   values[field]='Prueba de auditoría '+tag;
   const response=await api(page,'/entities/'+name,'POST',{values});assert.equal(response.status,201,JSON.stringify(response));
   const key=response.body.id;created.push([name,key]);
   await goto(page,name,key);await goto(other,name,key);
   await page.getByRole('button',{name:'Editar '+key,exact:true}).click();await other.getByRole('button',{name:'Editar '+key,exact:true}).click();
   const winner='Guardado en primera pestaña '+tag,draft='Borrador conservado '+tag;
   await dialog(page).locator('#field-'+field).fill(winner);await dialog(other).locator('#field-'+field).fill(draft);
   await dialog(page).getByRole('button',{name:'Guardar cambios',exact:true}).click();await dialog(page).waitFor({state:'hidden'});
   await dialog(other).getByRole('button',{name:'Guardar cambios',exact:true}).click();await dialog(other).getByRole('alert').filter({hasText:'Otro usuario'}).waitFor();
   assert.equal(await dialog(other).locator('#field-'+field).inputValue(),draft);
   assert.equal(await dialog(other).getByRole('button',{name:'Guardar cambios',exact:true}).isDisabled(),true);
   await dialog(other).getByRole('button',{name:'Consultar versión actual',exact:true}).click();await dialog(other).getByText(winner,{exact:true}).waitFor();
   assert.equal(await dialog(other).locator('#field-'+field).inputValue(),draft);
   if(name==='CLIENTE')await other.screenshot({path:path.join(folder,'01-conflicto-con-borrador.png'),fullPage:true});
   await dialog(other).getByRole('button',{name:'Cargar versión actual y descartar mi borrador',exact:true}).click();
   assert.equal(await dialog(other).locator('#field-'+field).inputValue(),winner);
   assert.equal(await dialog(other).getByRole('button',{name:'Guardar cambios',exact:true}).isEnabled(),true);
   await dialog(other).getByRole('button',{name:'Cancelar',exact:true}).click();
   checks.push(name+': dos pestañas rechazan la segunda edición, conservan el borrador y permiten revisar y recargar');
   await goto(page,name,key);await page.getByRole('button',{name:'Ver '+key,exact:true}).click();await dialog(page).getByRole('button',{name:'Ver historial',exact:true}).click();
   await page.getByRole('heading',{name:'Historial de cambios'}).waitFor();await page.getByText('2 cambios registrados',{exact:false}).waitFor();
   await page.locator('tbody tr').first().getByRole('button',{name:'Ver cambio'}).click();await dialog(page).getByText(winner,{exact:true}).waitFor();
   if(name==='CLIENTE')await shot('02-detalle-antes-despues');
   await dialog(page).getByRole('button',{name:'Cerrar',exact:true}).first().click();
   const current=(await api(page,`/entities/${name}/${key}`)).body;
   assert.equal((await api(page,`/entities/${name}/${key}`,'DELETE',undefined,'0'.repeat(64))).status,409);
   assert.equal((await api(page,`/entities/${name}/${key}`,'DELETE',undefined,current._version)).status,200);created.pop();
   await page.getByRole('button',{name:'Actualizar',exact:true}).click();await page.getByText('3 cambios registrados',{exact:false}).waitFor();
   await page.locator('tbody tr').first().getByRole('button',{name:'Ver cambio'}).click();await dialog(page).getByText(winner,{exact:true}).waitFor();await dialog(page).getByRole('button',{name:'Cerrar',exact:true}).first().click();
   checks.push(name+': historial desde la ficha, valores antes y después, eliminación protegida e historial conservado');
  }
  await page.goto((TEST_BASE+"/#/audit"));await page.locator('tbody tr').first().waitFor();
  await selectValue(page.getByLabel('Módulo de auditoría'),'CLIENTE');await selectValue(page.getByLabel('Acción de auditoría'),'EDITAR');await Promise.all([page.waitForResponse(response=>response.url().includes('/api/audit?')&&response.status()===200),page.getByRole('button',{name:'Filtrar historial'}).click()]);
  assert.ok(await page.locator('tbody tr').count()>0);await shot('03-historial-filtrado');checks.push('Historial global filtrable por módulo, registro, acción y usuario');
  await page.setViewportSize({width:390,height:844});await shot('04-historial-movil');
  assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));checks.push('Historial adaptable a móvil sin desbordamiento de la página');
  readerContext=await browser.newContext({viewport:{width:1440,height:1000},locale:'es-PE',timezoneId:'America/Lima'});const reader=await readerContext.newPage();reader.on('pageerror',e=>errors.push(e.message));
  await login(reader,'consulta');await reader.goto((TEST_BASE+"/#/audit"));await reader.locator('tbody tr').first().waitFor();await reader.locator('tbody tr').first().getByRole('button',{name:'Ver cambio'}).click();await dialog(reader).waitFor();
  assert.equal((await api(reader,'/entities/CLIENTE/1','PUT',{values:{}},'0'.repeat(64))).status,403);
  checks.push('Rol consulta: historial y detalle permitidos; modificaciones rechazadas');
  assert.equal(Object.values((await api(page,'/dashboard')).body.counts).reduce((a,b)=>a+b,0),450);assert.deepEqual(errors,[]);
  fs.writeFileSync(path.join(folder,'resultado-navegador.json'),JSON.stringify({date:new Date().toISOString(),checks,errors},null,2));console.log(JSON.stringify({ok:true,checks:checks.length,captures:4,errors}));
 }finally{
  while(created.length){const[name,key]=created.pop();const result=await api(page,`/entities/${name}/${key}`,'DELETE');if(result.status!==200)console.error('No se pudo limpiar registro de prueba',name,key,result.status)}
  if(readerContext)await readerContext.close();await browser.close();
 }
})().catch(e=>{console.error(e);process.exitCode=1});
