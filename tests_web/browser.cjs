const TEST_BASE = require('./browser_env.cjs');
const {selectValue,selectedValue}=require('./select_control.cjs');
// Revisión integral del navegador; credenciales recibidas en memoria, sin imprimirlas.
const { chromium } = require(process.env.BD2_PLAYWRIGHT || 'C:/Users/Jesus/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright');
const fs = require('node:fs');
const path = require('node:path');
const assert = require('node:assert/strict');
const accounts = JSON.parse(process.env.WEB_LOGIN_CONFIG);
const folder = path.resolve('evidencias/web');
fs.mkdirSync(folder, { recursive: true });
(async () => {
 const browser = await chromium.launch({headless:true,channel:'chrome'});
 const context = await browser.newContext({ viewport: {width:1440,height:1000}, locale:'es-PE', timezoneId:'America/Lima' });
 const page=await context.newPage(); const errors=[]; const checks=[]; let created;
 page.on('pageerror', error=>errors.push(error.message));
 page.on('console', message=>{if(message.type()==='error'&&!message.text().includes('401'))errors.push(message.text())});
 const shot=async name=>{await page.evaluate(()=>window.scrollTo(0,0));await page.screenshot({path:path.join(folder,name+'.png'),fullPage:true})};
 const goto=async hash=>{await page.goto((TEST_BASE+"/#")+hash);await page.locator('main h1').waitFor()};
 async function login(user){
  await page.goto((TEST_BASE+"/"));
  await page.getByLabel('Usuario',{exact:true}).fill(user);
  await page.getByLabel('Contraseña',{exact:true}).fill(accounts[user].password);
  await page.getByRole('button',{name:'Entrar al panel'}).click();
  await page.getByRole('heading',{name:'Resumen general'}).waitFor();
  await page.locator('.dash-attention').first().waitFor();
 }
 async function request(route,method='GET',body){
  return page.evaluate(async({route,method,body})=>{
   const me=await fetch('/api/auth/me').then(r=>r.json());
   const current=['PUT','DELETE'].includes(method)?await fetch('/api'+route).then(r=>r.json()):null;
   const res=await fetch('/api'+route,{method,headers:{'Content-Type':'application/json','X-CSRF-Token':me.csrf,...(current?{'If-Match':current._version}:{})},body:body===undefined?undefined:JSON.stringify(body)});
   return {status:res.status,body:await res.json()};
  },{route,method,body});
 }
 try {
  await page.goto((TEST_BASE+"/"));
  await page.getByRole('heading',{name:'Bienvenido de nuevo'}).waitFor(); await shot('01-acceso');
  await login('operador'); await shot('02-resumen'); checks.push('Acceso de operador y resumen con datos reales');
  await goto('/module/CLIENTE'); await page.locator('tbody tr').first().waitFor();
  assert.equal(await page.locator('tbody tr').count(),10);
  await page.getByRole('button',{name:'Siguiente',exact:true}).click(); await page.getByText('Página 2 de 3').waitFor();
  await page.getByRole('button',{name:'Anterior',exact:true}).click(); await page.getByText('Página 1 de 3').waitFor();
  await shot('03-clientes'); checks.push('Paginación real de clientes');
  const meta=(await request('/meta')).body;
  for(const [name,entity] of Object.entries(meta.entities)){
   await goto('/module/'+name); await page.locator('tbody tr').first().waitFor();
   await page.getByRole('button',{name: name==='CONTRATO'?'Alta de contrato y línea':entity.create_label,exact:true}).click();
   const dialog=page.getByRole('dialog'); await dialog.waitFor();
   await dialog.getByRole('button',{name:name==='CONTRATO'?'Continuar':'Crear registro',exact:true}).waitFor({state:'visible'});
   await page.locator('.loading-line').waitFor({state:'hidden'});
   if(name==='CLIENTE'){
    await dialog.getByRole('button',{name:'Crear registro',exact:true}).click();
    assert.ok(await dialog.locator('[aria-invalid="true"]').count()>0);
    await shot('04-formulario');
   }
   if(name==='reportes_incidencia'){
    await dialog.getByRole('button',{name:'Agregar acciones realizadas',exact:true}).click();
    await dialog.getByRole('button',{name:'Quitar elemento 1',exact:true}).click();
    await shot('05-informe');
   }
   await dialog.getByRole('button',{name:'Cancelar',exact:true}).click();
   await dialog.waitFor({state:'hidden'});
  }
  checks.push('Listados y formularios de los 15 módulos; campos obligatorios y editor de intervenciones');
  await goto('/module/CLIENTE'); await page.locator('tbody tr').first().waitFor();
  await page.getByRole('button',{name:meta.entities.CLIENTE.create_label,exact:true}).click();
  const tag=String(80000000+Date.now()%10000000); const dialog=page.getByRole('dialog');
  await selectValue(dialog.locator('#field-tipo_documento'),'DNI');
  await dialog.locator('#field-numero_documento').fill(tag);
  await dialog.locator('#field-nombre').fill('Cliente temporal de revisión web');
  await dialog.locator('#field-correo').fill('prueba.web@example.test');
  await dialog.locator('#field-telefono_contacto').fill('999000999');
  await dialog.getByRole('button',{name:'Crear registro',exact:true}).click();
  await dialog.waitFor({state:'hidden'}); await page.getByRole('status').filter({hasText:'Registro guardado'}).waitFor();
  const result=await request('/entities/CLIENTE?q='+tag); assert.equal(result.body.total,1); created=result.body.rows[0].id_cliente;
  await page.getByRole('button',{name:'Editar '+created,exact:true}).click();
  await page.getByRole('dialog').locator('#field-nombre').fill('Cliente web editado');
  await page.getByRole('button',{name:'Guardar cambios',exact:true}).click();
  await page.getByRole('dialog').waitFor({state:'hidden'});
  assert.equal((await request('/entities/CLIENTE/'+created)).body.nombre,'Cliente web editado');
  await page.getByRole('button',{name:'Eliminar '+created,exact:true}).click();
  await page.getByRole('button',{name:'Eliminar registro',exact:true}).click();
  await page.getByRole('dialog').waitFor({state:'hidden'});
  assert.equal((await request('/entities/CLIENTE/'+created)).status,404); created=undefined;
  checks.push('Crear, editar y eliminar cliente desde la interfaz, con limpieza');
  await goto('/dossier');await page.getByRole('combobox',{name:'Buscar línea de servicio'}).fill('980000001');await page.getByRole('option').first().click();await page.getByRole('button',{name:'Consultar expediente',exact:true}).click();
  await page.locator('.dossier-hero').waitFor();await shot('06-expediente');await page.getByRole('tab',{name:'Conexiones',exact:true}).click();await page.getByRole('tab',{name:'Atención',exact:true}).click();checks.push('Expediente integrado y sus cuatro secciones');
  await goto('/compare'); await page.getByRole('heading',{name:'Versión de escritorio',exact:true}).waitFor(); await shot('07-comparacion');
  if(await page.getByRole('button',{name:'Cerrar aviso',exact:true}).count())await page.getByRole('button',{name:'Cerrar aviso',exact:true}).click();
  await page.setViewportSize({width:390,height:844}); await goto('/dashboard'); await page.locator('.dash-attention').first().waitFor();
  assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=window.innerWidth)); await shot('08-movil');
  await page.getByRole('button',{name:'Abrir menú',exact:true}).click();
  await page.getByRole('button',{name:'Clientes y servicios',exact:true}).click(); await page.locator('tbody tr').first().waitFor();
  await page.getByRole('button',{name:meta.entities.CLIENTE.create_label,exact:true}).click();
  await page.getByRole('dialog').waitFor(); await shot('09-formulario-movil');
  const overflow=await page.evaluate(()=>({width:innerWidth,scroll:document.documentElement.scrollWidth,elements:[...document.querySelectorAll('body *')].filter(el=>el.getBoundingClientRect().right>innerWidth+1).map(el=>({tag:el.tagName,cls:el.className,right:el.getBoundingClientRect().right})).slice(0,15)}));
  assert.ok(overflow.scroll<=overflow.width,JSON.stringify(overflow));
  await page.getByRole('button',{name:'Cancelar',exact:true}).click(); checks.push('Menú, resumen y formulario adaptados a 390 px');
  await page.getByRole('button',{name:'Cerrar sesión',exact:true}).click(); await login('consulta');
  await goto('/module/CLIENTE'); await page.locator('tbody tr').first().waitFor();
  assert.equal(await page.getByRole('button',{name:meta.entities.CLIENTE.create_label,exact:true}).count(),0);
  assert.equal(await page.getByRole('button',{name:/^Editar /}).count(),0);
  assert.equal(await page.getByRole('button',{name:/^Eliminar /}).count(),0);
  assert.equal((await request('/entities/CLIENTE','POST',{values:{}})).status,403); checks.push('Rol de consulta sin controles de escritura y con API protegida');
  await page.getByRole('button',{name:'Cerrar sesión',exact:true}).click();
  // Los 400/403/404 provocados por los casos negativos son respuestas esperadas.
  const unexpected=errors.filter(e=>!/^Failed to load resource: the server responded with a status of (400|403|404|422)/.test(e));
  assert.deepEqual(unexpected,[]);
  fs.writeFileSync(path.join(folder,'resultado-navegador.json'),JSON.stringify({date:new Date().toISOString(),checks,errors:unexpected},null,2));
  console.log(JSON.stringify({ok:true,checks:checks.length,captures:9,errors:unexpected}));
 } finally {
  if(created) await request('/entities/CLIENTE/'+created,'DELETE');
  await browser.close();
 }
})().catch(error=>{console.error(error);process.exitCode=1});
