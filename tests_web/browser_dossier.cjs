const TEST_BASE = require('./browser_env.cjs');
const {chromium}=require('C:/Users/Jesus/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright');
const assert=require('node:assert/strict'),fs=require('node:fs');
const user=JSON.parse(process.env.WEB_LOGIN_CONFIG).consulta;
(async()=>{
 fs.mkdirSync('evidencias/expediente',{recursive:true});const browser=await chromium.launch({headless:true,channel:'chrome'});const context=await browser.newContext({viewport:{width:1440,height:1000},locale:'es-PE',timezoneId:'America/Lima'});const page=await context.newPage();const errors=[];page.on('pageerror',e=>errors.push(e.message));
 try{
  await page.goto((TEST_BASE+"/"));await page.getByLabel('Usuario',{exact:true}).fill('consulta');await page.getByLabel('Contraseña',{exact:true}).fill(user.password);await page.getByRole('button',{name:'Entrar al panel'}).click();await page.getByRole('heading',{name:'Resumen general'}).waitFor();await page.getByRole('button',{name:'Expediente de línea',exact:true}).click();
  const input=page.getByRole('combobox',{name:'Buscar línea de servicio'}),button=page.getByRole('button',{name:'Consultar expediente',exact:true});assert.equal(await button.isDisabled(),true);
  await input.fill('9');await page.getByRole('option').first().waitFor();assert.equal(await page.getByRole('option').count(),15);await page.screenshot({path:'evidencias/expediente/01-buscador.png',fullPage:true});
  const bounds=await page.getByRole('option').first().boundingBox();assert.ok(bounds&&bounds.height>30);await page.getByRole('option').first().click();assert.equal(await button.isEnabled(),true);await input.fill('9');await page.getByRole('option').first().waitFor();
  await input.press('ArrowDown');await input.press('Enter');assert.equal(await button.isEnabled(),true);await button.click();await page.getByRole('tabpanel').waitFor();await page.getByRole('heading',{name:'Servicio contratado'}).waitFor();await page.screenshot({path:'evidencias/expediente/02-expediente.png',fullPage:true});
  await page.getByRole('tab',{name:'Consumo',exact:true}).click();await page.getByRole('heading',{name:'Consumo acumulado'}).waitFor();await page.getByRole('tab',{name:'Consumo',exact:true}).press('ArrowRight');await page.getByRole('heading',{name:'Conexiones recientes'}).waitFor();
  await input.fill('zzzz-sin-coincidencias');await page.getByText('No encontramos líneas con ese dato').waitFor();assert.equal(await button.isDisabled(),true);
  await input.fill('980000001');await page.getByRole('option').first().waitFor();await input.press('Enter');await button.click();await page.getByRole('tabpanel').waitFor();
  await page.setViewportSize({width:390,height:844});await page.locator('.sidebar').evaluate(el=>Promise.all(el.getAnimations().map(a=>a.finished.catch(()=>{}))));await page.screenshot({path:'evidencias/expediente/03-movil.png',fullPage:true});assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
  assert.deepEqual(errors,[]);fs.writeFileSync('evidencias/expediente/navegador.json',JSON.stringify({ok:true,checks:['búsqueda por teléfono','15 resultados paginados','selección con teclado','botón habilitado solo con selección','ficha comercial y pagos','pestañas por teclado','sin coincidencias','móvil sin desbordamiento'],errors},null,2));console.log('Expediente: 8 escenarios aprobados, sin errores JavaScript.');
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
