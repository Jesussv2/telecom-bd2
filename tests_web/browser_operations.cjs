const base = require('./browser_env.cjs');
const { launch } = require('./browser_driver.cjs');
const axe = require('../web/node_modules/axe-core');
const assert = require('node:assert/strict'),
  fs = require('node:fs'),
  path = require('node:path');
const accounts = JSON.parse(process.env.WEB_LOGIN_CONFIG),
  folder = process.env.BD2_TEST_EVIDENCE;
(async () => {
  const browser = await launch(),
    context = await browser.newContext({ viewport: { width: 1440, height: 960 }, locale: 'es-PE' }),
    page = await context.newPage();
  const result = { checks: [], scans: [], pageErrors: [] };
  page.on('pageerror', (e) => result.pageErrors.push(e.message));
  let status = {
    status: 'degraded',
    dependencies: {
      oracle_reader: { ok: true },
      mongo_reader: { ok: false },
      identity: { ok: true },
    },
    integrity: { status: 'CLEAN' },
  };
  try {
    await page.route('**/api/status', (route) => route.fulfill({ json: status }));
    await page.goto(base);
    await page.getByLabel('Usuario', { exact: true }).fill('consulta');
    await page.getByLabel('Contraseña', { exact: true }).fill(accounts.consulta.password);
    await page.getByRole('button', { name: 'Entrar al panel', exact: true }).click();
    const banner = page.locator('.availability-banner');
    await banner.waitFor();
    assert.match(await banner.innerText(), /Registros técnicos/);
    for (const width of [1440, 390]) {
      await page.setViewportSize({ width, height: 960 });
      if (width < 800)
        await page.waitForFunction(
          () => document.querySelector('.sidebar').getBoundingClientRect().right <= 1,
        );
      assert.equal(
        await page.evaluate(() => document.documentElement.scrollWidth > innerWidth),
        false,
      );
      const geometry = await banner.evaluate((element) => {
        const p = element.querySelector('p'),
          rect = p.getBoundingClientRect(),
          outer = element.getBoundingClientRect(),
          range = document.createRange();
        range.selectNodeContents(p);
        return {
          viewport: innerWidth,
          boxRight: outer.right,
          textBoxRight: rect.right,
          fragments: [...range.getClientRects()].map((r) => ({ x: r.x, right: r.right })),
        };
      });
      result.scans.push({ geometry });
      assert.ok(geometry.textBoxRight <= geometry.boxRight);
      assert.ok(geometry.fragments.every((r) => r.right <= geometry.boxRight + 1));
      await page.screenshot({
        path: path.join(folder, 'operacion-banner-' + width + '.png'),
        fullPage: false,
      });
      await page.evaluate(axe.source);
      const scan = await page.evaluate(() =>
        axe.run('.availability-banner', {
          runOnly: { type: 'tag', values: ['wcag2a', 'wcag2aa', 'wcag21aa', 'wcag22aa'] },
        }),
      );
      result.scans.push({
        width,
        violations: scan.violations.map((v) => ({ id: v.id, impact: v.impact })),
      });
      assert.equal(scan.violations.length, 0);
    }
    result.checks.push('Aviso identifica la dependencia y cabe en pantalla ancha y móvil');
    status = { ...status, status: 'ready', dependencies: { mongo_reader: { ok: true } } };
    await banner.getByRole('button', { name: 'Comprobar de nuevo' }).click();
    await banner.waitFor({ state: 'hidden' });
    result.checks.push('El aviso desaparece tras comprobar la recuperación');
    await page.unroute('**/api/status');
    await page.route('**/api/status', (route) => route.abort());
    // Remontar la aplicación conserva la sesión, fuerza la comprobación inicial.
    await page.reload();
    await banner.waitFor();
    assert.match(await banner.innerText(), /No pudimos comprobar/);
    result.checks.push('Fallo del diagnóstico conserva la sesión y permite reintentar');
    assert.deepEqual(result.pageErrors, []);
    result.status = 'APROBADO';
  } finally {
    fs.writeFileSync(
      path.join(folder, 'navegador_operacion.json'),
      JSON.stringify(result, null, 2),
    );
    await context.close();
    await browser.close();
  }
})().catch((error) => {
  console.error(error.message);
  process.exit(1);
});
