const base = require('./browser_env.cjs');
const { launch } = require('./browser_driver.cjs');
const { selectValue } = require('./select_control.cjs');
const axe = require('../web/node_modules/axe-core');
const assert = require('node:assert/strict'),
  fs = require('node:fs'),
  path = require('node:path');
const accounts = JSON.parse(process.env.WEB_LOGIN_CONFIG),
  folder = process.env.BD2_TEST_EVIDENCE;
(async () => {
  const browser = await launch(),
    context = await browser.newContext({
      viewport: { width: 1440, height: 960 },
      locale: 'es-PE',
      timezoneId: 'America/Lima',
    }),
    page = await context.newPage();
  const result = { checks: [], scans: [], pageErrors: [] };
  page.on('pageerror', (e) => result.pageErrors.push(e.message));
  try {
    await page.goto(base);
    await page.getByLabel('Usuario', { exact: true }).fill('consulta');
    await page.getByLabel('Contraseña', { exact: true }).fill(accounts.consulta.password);
    await page.getByRole('button', { name: 'Entrar al panel', exact: true }).click();
    await page.locator('main h1').waitFor();
    const response = await page.request.get(base + '/api/performance');
    assert.equal(response.status(), 200);
    const actual = await response.json();
    assert.equal(actual.schema_version, 2);
    assert.equal(actual.matrix_complete, true);
    assert.equal(actual.volumes.length, 2);
    await page.goto(base + '/#/performance');
    await page.getByRole('heading', { name: 'Detalle por operación' }).waitFor();
    assert.equal(
      await page
        .locator('.operation-card')
        .filter({ has: page.getByRole('heading', { name: 'Comparación de escenarios' }) })
        .locator('tbody tr')
        .count(),
      6,
    );
    await selectValue(page.locator('#performance-volume'), '3000');
    await selectValue(page.locator('#performance-users'), '10');
    const selected = actual.volumes
      .find((v) => v.records_per_entity === 3000)
      .cells.find((c) => c.users === 10);
    assert.equal(
      await page
        .locator('.operation-card')
        .filter({ has: page.getByRole('heading', { name: 'Detalle por operación' }) })
        .locator('tbody tr')
        .count(),
      selected.operations.length,
    );
    const pdfRow = page
      .locator('.operation-card')
      .filter({ has: page.getByRole('heading', { name: 'Detalle por operación' }) })
      .locator('tbody tr')
      .filter({ has: page.getByText('Descargar PDF', { exact: true }) });
    assert.equal(
      await pdfRow.locator('td').nth(3).innerText(),
      selected.operations
        .find((r) => r.operation === 'pdf')
        .p95_ms.toLocaleString('es-PE', { maximumFractionDigits: 2 }) + ' ms',
    );
    result.checks.push('Seis escenarios reales publicados y detalle por volumen/usuarios');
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
      await page.evaluate(()=>window.scrollTo(0,0));
      await page.waitForFunction(()=>scrollY===0);
      await page.screenshot({
        path: path.join(folder, 'rendimiento-' + width + '.png'),
        fullPage: true,
      });
      await page.evaluate(axe.source);
      const scan = await page.evaluate(() =>
        axe.run('main', {
          runOnly: { type: 'tag', values: ['wcag2a', 'wcag2aa', 'wcag21aa', 'wcag22aa'] },
        }),
      );
      result.scans.push({
        width,
        violations: scan.violations.map((v) => ({
          id: v.id,
          impact: v.impact,
          nodes: v.nodes.map((n) => n.target),
        })),
      });
      assert.equal(scan.violations.length, 0);
    }
    result.checks.push('Tabla accesible y selectores utilizables en pantalla ancha y móvil');
    await page.route('**/api/performance', (route) =>
      route.fulfill({ status: 503, json: { detail: 'No se pudo consultar la medición.' } }),
    );
    await page.getByRole('button', { name: 'Actualizar resultados', exact: true }).click();
    await page.getByRole('alert').filter({ hasText: 'No se pudo consultar' }).waitFor();
    await page.getByRole('heading', { name: 'Detalle por operación' }).waitFor();
    result.checks.push('Un fallo de actualización conserva los resultados y permite reintentar');
    await page.unroute('**/api/performance');
    await page.route('**/api/performance', (route) =>
      route.fulfill({ json: { ...actual, certification: false, matrix_complete: false } }),
    );
    await page.getByRole('button', { name: 'Actualizar resultados', exact: true }).click();
    await page.getByRole('heading', { name: 'Calibración de recorridos' }).waitFor();
    result.checks.push('Una calibración no se presenta como carga sostenida completada');
    await page.unroute('**/api/performance');
    await page.route('**/api/performance', (route) =>
      route.fulfill({ json: { alcance: 'histórico' } }),
    );
    await page.getByRole('button', { name: 'Actualizar resultados', exact: true }).click();
    await page.getByRole('heading', { name: 'Sin medición vigente' }).waitFor();
    result.checks.push('Los datos históricos mantienen su alcance');
    assert.deepEqual(result.pageErrors, []);
    result.status = 'APROBADO';
  } finally {
    fs.writeFileSync(
      path.join(folder, 'navegador_rendimiento.json'),
      JSON.stringify(result, null, 2),
    );
    await context.close();
    await browser.close();
  }
})().catch((error) => {
  console.error(error.message);
  process.exit(1);
});
