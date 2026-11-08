const TEST_BASE = require('./browser_env.cjs');
const {chromium}=require('C:/Users/Jesus/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright');
const assert=require('node:assert/strict'),fs=require('node:fs');
const account=JSON.parse(process.env.BD2_TEST_LOGIN),dir='evidencias/login',review='.impeccable/review';
(async()=>{
 fs.mkdirSync(dir,{recursive:true});fs.mkdirSync(review,{recursive:true});
 const browser=await chromium.launch({headless:true,channel:'chrome'}),page=await browser.newPage({viewport:{width:1440,height:960},locale:'es-PE'});
 const checks=[],errors=[];page.on('pageerror',error=>errors.push(error.message));
 try{
  await page.goto((TEST_BASE+"/"));await page.getByRole('heading',{name:'Inicia sesión',exact:true}).waitFor();
  for(const [width,height,name] of [[1440,960,'desktop'],[1266,884,'user-1266'],[390,844,'mobile'],[320,568,null],[768,1024,null],[1024,768,null]]){
   await page.setViewportSize({width,height});assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),'Desbordamiento '+width);
   const input=page.getByLabel('Usuario',{exact:true});assert.ok(await input.evaluate(el=>el.getBoundingClientRect().height)>=52);
   if(name){await page.screenshot({path:`${dir}/${name}.png`,fullPage:true});fs.copyFileSync(`${dir}/${name}.png`,`${review}/${name}.png`)}
  }checks.push('Login adaptable sin desbordamiento entre 320 y 1440 px; campos de 52 px');
  await page.setViewportSize({width:1440,height:960});await page.getByRole('button',{name:'Entrar al panel'}).click();assert.equal(await page.getByLabel('Usuario',{exact:true}).evaluate(el=>el.validity.valueMissing),true);checks.push('Campos obligatorios con validación nativa');
  await page.getByLabel('Usuario',{exact:true}).fill('operador.prueba');await page.getByLabel('Contraseña',{exact:true}).fill('clave-de-prueba');
  await page.getByRole('button',{name:'Mostrar contraseña'}).click();assert.equal(await page.getByLabel('Contraseña',{exact:true}).getAttribute('type'),'text');assert.equal(await page.getByRole('button',{name:'Ocultar contraseña'}).getAttribute('aria-pressed'),'true');await page.getByRole('button',{name:'Ocultar contraseña'}).click();checks.push('Mostrar y ocultar contraseña conserva el valor y comunica su estado');
  let request;await page.route('**/api/auth/login',route=>{request=route});await page.getByRole('button',{name:'Entrar al panel'}).click();await page.getByRole('button',{name:'Ingresando…'}).waitFor();
  assert.equal(await page.getByLabel('Usuario',{exact:true}).isDisabled(),true);assert.equal(await page.getByLabel('Contraseña',{exact:true}).isDisabled(),true);assert.equal(await page.getByRole('button',{name:'Mostrar contraseña'}).isDisabled(),true);assert.equal(await page.locator('.auth-form').getAttribute('aria-busy'),'true');await page.screenshot({path:dir+'/loading.png',fullPage:true});checks.push('Ingreso en curso visible con controles bloqueados para evitar envíos duplicados');
  assert.ok(request);await request.fulfill({status:401,contentType:'application/json',body:JSON.stringify({detail:'Usuario o contraseña incorrectos.'})});await page.getByRole('alert').waitFor();assert.equal(await page.getByRole('alert').evaluate(el=>el===document.activeElement),true);assert.equal(await page.getByLabel('Usuario',{exact:true}).inputValue(),'operador.prueba');assert.equal(await page.getByLabel('Contraseña',{exact:true}).inputValue(),'clave-de-prueba');await page.screenshot({path:dir+'/error.png',fullPage:true});checks.push('Error de credenciales accesible conserva los datos y recibe el foco');
  await page.unroute('**/api/auth/login');await page.route('**/api/auth/login',route=>route.abort('failed'));await page.getByRole('button',{name:'Entrar al panel'}).click();await page.getByText('No se pudo conectar con el servidor local.',{exact:false}).waitFor();assert.equal(await page.getByRole('button',{name:'Entrar al panel'}).isEnabled(),true);await page.setViewportSize({width:390,height:844});await page.screenshot({path:dir+'/mobile-error.png',fullPage:true});checks.push('Fallo de conexión explica la recuperación y permite reintentar en móvil');
  await page.unroute('**/api/auth/login');await page.getByLabel('Usuario',{exact:true}).fill(account.username);await page.getByLabel('Contraseña',{exact:true}).fill(account.password);await page.getByLabel('Contraseña',{exact:true}).press('Enter');await page.locator('.dash-attention').first().waitFor();checks.push('Ingreso real con Enter abre el resumen de operaciones');
  assert.deepEqual(errors,[]);fs.writeFileSync(dir+'/resultado.json',JSON.stringify({checks,errors},null,2));console.log(JSON.stringify({ok:true,checks:checks.length,errors}));
 }finally{await browser.close()}
})().catch(error=>{console.error(error);process.exitCode=1});
