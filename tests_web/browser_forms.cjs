const TEST_BASE = require('./browser_env.cjs');
const {selectValue,selectedValue}=require('./select_control.cjs');
// Casos de usuario de los formularios web. Usa credenciales solo en memoria.
const {chromium}=require(process.env.BD2_PLAYWRIGHT||'C:/Users/Jesus/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright');
const assert=require('node:assert/strict');
const fs=require('node:fs');const path=require('node:path');
const account=JSON.parse(process.env.WEB_LOGIN_CONFIG).operador;
const folder=path.resolve('evidencias/formularios');fs.mkdirSync(folder,{recursive:true});
(async()=>{
 const browser=await chromium.launch({headless:true,channel:'chrome'});
 const page=await browser.newPage({viewport:{width:1440,height:1000},locale:'es-PE',timezoneId:'America/Lima'});
 const checks=[],errors=[],created=[];
 page.on('pageerror',e=>errors.push(e.message));
 page.on('dialog',dialog=>dialog.accept());
 const form=()=>page.locator('[data-slot="dialog-content"]');
 async function api(route,method='GET',body){return page.evaluate(async({route,method,body})=>{
  const me=await fetch('/api/auth/me').then(r=>r.json());
   const current=['PUT','DELETE'].includes(method)?await fetch('/api'+route).then(r=>r.json()):null;
  const response=await fetch('/api'+route,{method,headers:{'Content-Type':'application/json','X-CSRF-Token':me.csrf,...(current?{'If-Match':current._version}:{})},body:body===undefined?undefined:JSON.stringify(body)});
  return {status:response.status,body:await response.json()};
 },{route,method,body})}
 async function goto(name){await page.goto((TEST_BASE+"/#/module/")+name);await page.locator('tbody tr').first().waitFor()}
 async function openContract(){await goto('CONTRATO');await page.getByRole('button',{name:'Alta de contrato y línea',exact:true}).click();await form().waitFor()}
 async function pick(label,query){
  await page.getByRole('combobox',{name:label,exact:true}).click();
  const search=page.getByRole('combobox',{name:'Buscar '+label.toLowerCase(),exact:true});
  await search.fill(query);await page.locator('.reference-options [role=option]').first().waitFor();
  await search.press('Enter');
  assert.equal(await page.locator('.reference-popover').count(),0);
 }
 async function shot(name){await page.evaluate(()=>window.scrollTo(0,0));await page.screenshot({path:path.join(folder,name+'.png'),fullPage:true})}
 try{
  await page.goto((TEST_BASE+"/"));
  await page.getByLabel('Usuario',{exact:true}).fill('operador');
  await page.getByLabel('Contraseña',{exact:true}).fill(account.password);
  await page.getByRole('button',{name:'Entrar al panel'}).click();
  await page.getByRole('heading',{name:'Resumen general'}).waitFor();
  await goto('CLIENTE');await page.getByRole('button',{name:'Nuevo cliente',exact:true}).click();
  await form().locator('#field-numero_documento').fill('123');
  await form().locator('#field-nombre').fill('Prueba temporal de validación');
  await form().locator('#field-correo').fill('correo-invalido');
  await form().locator('#field-telefono_contacto').fill('123');
  await form().getByRole('button',{name:'Crear registro',exact:true}).click();
  assert.equal(await form().locator('[aria-invalid="true"]').count(),3);
  await page.getByText('El DNI debe contener exactamente 8 dígitos, sin espacios ni letras.',{exact:true}).waitFor();
  assert.equal(await form().locator('#field-numero_documento').inputValue(),'123');
  await shot('01-errores-por-campo');
  await selectValue(form().locator('#field-tipo_documento'),'RUC');
  await page.getByText('RUC: 11 dígitos, sin espacios ni letras.',{exact:true}).waitFor();
  await selectValue(form().locator('#field-tipo_documento'),'CE');
  await page.getByText('CE: 9 dígitos, sin espacios ni letras.',{exact:true}).waitFor();
  await form().getByRole('button',{name:'Cancelar',exact:true}).click();await form().waitFor({state:'hidden'});
  checks.push('DNI/RUC/CE, correo y celular: errores por campo, ayuda dinámica y conservación de valores');
  await page.getByRole('button',{name:'Nuevo cliente',exact:true}).click();
  await form().locator('#field-numero_documento').fill('72000001');
  await form().locator('#field-nombre').fill('Cliente duplicado de prueba');
  await form().getByRole('button',{name:'Crear registro',exact:true}).click();
  await page.getByText('Ya existe un cliente con este tipo y número de documento.',{exact:true}).waitFor();
  assert.equal(await form().locator('#field-numero_documento').inputValue(),'72000001');
  assert.equal((await api('/entities/CLIENTE')).body.total,30);
  await form().getByRole('button',{name:'Cancelar',exact:true}).click();await form().waitFor({state:'hidden'});
  checks.push('Documento duplicado rechazado por el servidor sin borrar el formulario ni insertar un registro');
  await openContract();
  await page.route('**/api/choices/CLIENTE*',route=>route.fulfill({status:503,contentType:'application/json',body:JSON.stringify({detail:'Fallo de conexión de prueba'})}));
  await page.getByRole('combobox',{name:'Cliente',exact:true}).click();
  await page.getByText('Fallo de conexión de prueba',{exact:true}).waitFor();
  await page.unroute('**/api/choices/CLIENTE*');
  await page.getByRole('button',{name:'Reintentar',exact:true}).click();
  await page.locator('.reference-options [role=option]').first().waitFor();
  const search=page.getByRole('combobox',{name:'Buscar cliente',exact:true});
  await search.fill('sin coincidencias 987654321');
  await page.getByText('No encontramos coincidencias.',{exact:true}).waitFor();
  await search.fill('Quispe');await page.locator('.reference-options [role=option]').first().waitFor();
  await shot('02-buscar-cliente');await search.press('ArrowDown');await search.press('Enter');
  assert.ok((await page.getByRole('combobox',{name:'Cliente',exact:true}).innerText()).includes('Quispe'));
  await pick('Plan','Personal 10 GB');
  assert.ok((await page.getByRole('combobox',{name:'Plan',exact:true}).innerText()).includes('S/ 29.90'));
  checks.push('Selector con búsqueda remota, recuperación de errores, resultados vacíos y selección por teclado');
  const code='FORM-'+Date.now();
  await form().locator('#field-codigo').fill(code);
  await form().locator('#field-precio_pactado').fill('29.90');
  await form().getByRole('button',{name:'Continuar',exact:true}).click();
  await form().locator('#field-numero').fill('980000001');
  await form().locator('#field-iccid').fill('FORM-SIM-'+Date.now());
  await form().getByRole('button',{name:'Crear contrato y línea',exact:true}).click();
  await page.getByText('Esta línea ya está registrada.',{exact:true}).waitFor();
  assert.equal(await form().locator('#field-numero').inputValue(),'980000001');
  assert.equal((await api('/entities/CONTRATO?q='+code)).body.total,0);
  await shot('03-linea-duplicada');
  const mobile=String(920000000+Date.now()%10000000);
  await form().locator('#field-numero').fill('+51 '+mobile.slice(0,3)+' '+mobile.slice(3,6)+' '+mobile.slice(6));
  const saved=page.waitForResponse(r=>r.url().endsWith('/api/contracts')&&r.request().method()==='POST'&&r.status()===201);
  await form().getByRole('button',{name:'Crear contrato y línea',exact:true}).click();
  const data=await(await saved).json();created.push(['CONTRATO',data.id],['LINEA',data.line_id]);
  await form().waitFor({state:'hidden'});
  assert.equal((await api('/entities/LINEA/'+data.line_id)).body.numero,mobile);
  const contracts=(await api('/entities/CONTRATO?q='+code)).body;
  assert.ok(contracts.references.id_cliente['1'].includes('Quispe'));
  while(created.length){const [name,id]=created.at(-1);assert.equal((await api('/entities/'+name+'/'+id,'DELETE')).status,200);created.pop()}
  checks.push('Alta de contrato y línea: duplicados por campo, conservación de pasos y normalización de +51');
  await goto('ANTENA');await page.getByRole('button',{name:'Nueva antena',exact:true}).click();
  await pick('Estación','Miraflores');
  assert.ok((await page.getByRole('combobox',{name:'Estación',exact:true}).innerText()).includes('Miraflores'));
  await form().getByRole('button',{name:'Cancelar',exact:true}).click();await form().waitFor({state:'hidden'});
  await goto('eventos_red');await page.getByRole('button',{name:'Nuevo evento',exact:true}).click();
  await pick('Antena','PE-ANT-LIM-001');
  await page.getByRole('combobox',{name:'Antena',exact:true}).click();
  await page.locator('.reference-options[aria-busy=false]').waitFor();
  await page.getByRole('combobox',{name:'Buscar antena',exact:true}).press('Enter');
  assert.ok((await page.getByRole('combobox',{name:'Antena',exact:true}).innerText()).includes('Seleccionar antena'));
  await form().getByRole('button',{name:'Cancelar',exact:true}).click();await form().waitFor({state:'hidden'});
  checks.push('Referencia opcional: selección y limpieza con teclado');
  await page.setViewportSize({width:390,height:844});
  await openContract();await page.getByRole('combobox',{name:'Cliente',exact:true}).click();
  const mobileSearch=page.getByRole('combobox',{name:'Buscar cliente',exact:true});
  await mobileSearch.fill('Quispe');await page.locator('.reference-options [role=option]').first().waitFor();await shot('04-selector-movil');
  const box=await page.locator('.reference-popover').boundingBox();assert.ok(box.x>=0&&box.x+box.width<=390);
  await mobileSearch.press('Escape');assert.equal(await form().count(),1);
  await form().getByRole('button',{name:'Cancelar',exact:true}).click();
  checks.push('Búsqueda de estaciones y selector móvil: ajuste al ancho y Escape conserva el formulario');
  assert.equal(Object.values((await api('/dashboard')).body.counts).reduce((a,b)=>a+b,0),450);
  assert.deepEqual(errors,[]);
  fs.writeFileSync(path.join(folder,'resultado.json'),JSON.stringify({date:new Date().toISOString(),checks,errors},null,2));
  console.log(JSON.stringify({ok:true,checks:checks.length,captures:4,errors}));
 }finally{
  while(created.length){const[name,id]=created.pop();await api('/entities/'+name+'/'+id,'DELETE')}
  await browser.close();
 }
})().catch(e=>{console.error(e);process.exitCode=1});
