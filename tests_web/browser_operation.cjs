const TEST_BASE = require('./browser_env.cjs');
// Escenarios completos con cuentas sintéticas; las credenciales solo viven en memoria.
const {chromium}=require(process.env.BD2_PLAYWRIGHT||'C:/Users/Jesus/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright');
const assert=require('node:assert/strict');const fs=require('node:fs');const path=require('node:path');const crypto=require('node:crypto');
const root=(TEST_BASE+"/"),test=JSON.parse(process.env.BD2_TEST_LOGIN),folder=path.resolve('evidencias/operacion');fs.mkdirSync(folder,{recursive:true});
(async()=>{
 const browser=await chromium.launch({headless:true,channel:'chrome'});const context=await browser.newContext({viewport:{width:1440,height:1000},locale:'es-PE',timezoneId:'America/Lima'});const page=await context.newPage();const errors=[],checks=[];page.on('pageerror',e=>errors.push(e.message));let readerContext;
 async function login(tab,name,password){await tab.goto(root);await tab.getByLabel('Usuario',{exact:true}).fill(name);await tab.getByLabel('Contraseña',{exact:true}).fill(password);await tab.getByRole('button',{name:'Entrar al panel'}).click()}
 const dialog=()=>page.getByRole('dialog');
 try{
  await login(page,test.username,test.password);await page.getByRole('heading',{name:'Resumen general'}).waitFor();
  await page.getByRole('button',{name:'Usuarios y accesos',exact:true}).click();await page.getByRole('heading',{name:'Usuarios y accesos'}).waitFor();
  await page.getByRole('button',{name:'Crear usuario',exact:true}).click();await dialog().getByLabel('Usuario',{exact:true}).fill(test.reader);await dialog().getByLabel('Nombre de la persona').fill('Persona sintética de prueba');
  const initial=crypto.randomBytes(18).toString('hex'),chosen=crypto.randomBytes(18).toString('hex');
  await dialog().getByLabel('Contraseña inicial').fill(initial);await dialog().getByRole('button',{name:'Guardar cuenta'}).click();await dialog().waitFor({state:'hidden'});await page.getByText(test.reader,{exact:true}).waitFor();checks.push('Administrador crea una cuenta individual desde el formulario');
  await page.screenshot({path:path.join(folder,'01-usuarios.png'),fullPage:true});
  readerContext=await browser.newContext({viewport:{width:1440,height:1000},locale:'es-PE',timezoneId:'America/Lima'});const reader=await readerContext.newPage();reader.on('pageerror',e=>errors.push(e.message));
  await login(reader,test.reader,initial);await reader.getByRole('heading',{name:'Cambia tu contraseña inicial'}).waitFor();
  await reader.screenshot({path:path.join(folder,'02-cambio-obligatorio.png'),fullPage:true});
  await reader.getByLabel('Contraseña actual').fill(initial);await reader.getByLabel('Nueva contraseña',{exact:true}).fill(chosen);await reader.getByLabel('Repite la nueva contraseña').fill(chosen);await reader.getByRole('button',{name:'Guardar contraseña y cerrar sesiones'}).click();await reader.getByRole('heading',{name:'Bienvenido de nuevo'}).waitFor();
  await login(reader,test.reader,chosen);await reader.getByRole('heading',{name:'Resumen general'}).waitFor();assert.equal(await reader.getByRole('button',{name:'Usuarios y accesos',exact:true}).count(),0);checks.push('Primer ingreso exige cambiar la clave; la cuenta de consulta no administra usuarios');
  await page.getByRole('button',{name:'Consistencia de datos',exact:true}).click();await page.getByRole('button',{name:'Revisar ahora',exact:true}).click();await page.getByRole('button',{name:'Revisar ahora',exact:true}).waitFor();
  if(test.orphan){
   await page.locator('tbody tr').filter({hasText:test.orphan}).getByRole('button',{name:'Corregir referencias'}).click();await dialog().getByLabel(/id_linea/).fill('1');await dialog().getByLabel('Motivo de la corrección').fill('Reasignación sintética para verificar el formulario');await dialog().getByRole('button',{name:'Aplicar corrección auditada'}).click();await dialog().waitFor({state:'hidden'});checks.push('Reparación de una referencia inexistente desde el formulario con motivo y auditoría');
  }
  await page.getByRole('heading',{name:'Sin problemas detectados'}).waitFor();await page.getByRole('button',{name:'Revisar ahora',exact:true}).waitFor();
  await page.screenshot({path:path.join(folder,'03-consistencia.png'),fullPage:true});checks.push('Revisión manual de consistencia completa y sin hallazgos');
  await page.setViewportSize({width:390,height:844});await page.locator('.sidebar').evaluate(el=>Promise.all(el.getAnimations().map(a=>a.finished.catch(()=>{}))));await page.screenshot({path:path.join(folder,'04-consistencia-movil.png'),fullPage:true});assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));await page.setViewportSize({width:1440,height:1000});checks.push('Vista de consistencia adaptable a móvil');
  await page.goto(root+'#/performance');await page.getByRole('heading',{name:'Rendimiento de consultas'}).waitFor();assert.equal(await page.locator('tbody tr').count(),6);await page.screenshot({path:path.join(folder,'05-rendimiento.png'),fullPage:true});checks.push('Resultados de rendimiento disponibles en la aplicación');
  await page.goto(root+'#/users');const row=page.locator('tbody tr').filter({hasText:test.reader});await row.getByRole('button',{name:'Editar',exact:true}).click();await dialog().getByLabel('Cuenta activa').uncheck();await dialog().getByRole('button',{name:'Guardar cuenta'}).click();await dialog().waitFor({state:'hidden'});
  const status=await reader.evaluate(async()=> (await fetch('/api/auth/me')).status);assert.equal(status,401);checks.push('Desactivar una cuenta revoca inmediatamente la sesión de otro navegador');
  assert.deepEqual(errors,[]);fs.writeFileSync(path.join(folder,'navegador.json'),JSON.stringify({fecha:new Date().toISOString(),checks,errors},null,2));console.log(JSON.stringify({ok:true,escenarios:checks.length,errores:errors.length}));
 }finally{if(readerContext)await readerContext.close();await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
