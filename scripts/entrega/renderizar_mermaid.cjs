const fs = require('node:fs');
const path = require('node:path');

const root = path.resolve(__dirname, '..', '..');
const diagDir = path.join(root, 'diagramas');
const team = JSON.parse(fs.readFileSync(path.join(__dirname, 'equipo.json'), 'utf8'));
const outDir = path.resolve(
  process.env.TELECOM_DELIVERY_DIR || path.join(root, 'output', 'entrega_' + team.edition),
  'diagramas',
);
fs.mkdirSync(outDir, { recursive: true });

function resolvePlaywright() {
  const candidates = [
    process.env.BD2_PLAYWRIGHT,
    path.join(root, 'web', 'node_modules', 'playwright'),
    path.join(process.env.TEMP || '', 'mermaid_tool', 'node_modules', 'playwright-core'),
  ].filter(Boolean);
  for (const candidate of candidates) {
    try {
      return require(candidate);
    } catch {}
  }
  throw new Error('No se encontró Playwright para renderizar Mermaid.');
}

function resolveMermaidJs() {
  const candidates = [
    process.env.BD2_MERMAID_JS,
    path.join(process.env.TEMP || '', 'mermaid_tool', 'node_modules', 'mermaid', 'dist', 'mermaid.min.js'),
    path.join(root, 'web', 'node_modules', 'mermaid', 'dist', 'mermaid.min.js'),
  ].filter(Boolean);
  for (const candidate of candidates) {
    if (fs.existsSync(candidate)) return candidate;
  }
  throw new Error('No se encontró mermaid.min.js.');
}

const TARGETS = [
  { src: '01_contexto.mmd', outs: ['01_contexto'] },
  { src: '02_red.mmd', outs: ['02_red'] },
  { src: 'ER_telecom.mmd', outs: ['03_ER_negocio'] },
  { src: '04_documentos.mmd', outs: ['04_documentos_resumen', '04_documentos'] },
  { src: '05_auxiliares.mmd', outs: ['05_auxiliares'] },
  { src: 'identidades.mmd', outs: ['06_identidades'] },
  { src: '07_arquitectura.mmd', outs: ['07_arquitectura'] },
];

(async () => {
  const { chromium } = resolvePlaywright();
  const mermaidScript = fs.readFileSync(resolveMermaidJs(), 'utf8');
  const browser = await chromium.launch({
    headless: true,
    channel: process.env.BD2_BROWSER_CHANNEL || 'chrome',
  });
  try {
    const context = await browser.newContext({
      viewport: { width: 2200, height: 1400 },
      deviceScaleFactor: 3,
    });
    const page = await context.newPage();
    await page.setContent(`<!doctype html>
<html>
<head>
<meta charset="utf-8" />
<style>
  html, body { margin: 0; padding: 0; background: #ffffff; font-family: Arial, Helvetica, sans-serif; }
  #host { display: inline-block; padding: 28px 34px; background: #ffffff; }
  #host svg { display: block; max-width: none !important; }
  .er.entityBox { fill: #FFFFFF !important; stroke: #13354B !important; stroke-width: 1.6px !important; }
  .er.attributeBoxOdd { fill: #FFFFFF !important; stroke: #CBD5E1 !important; }
  .er.attributeBoxEven { fill: #F4F7F9 !important; stroke: #CBD5E1 !important; }
  .er.relationshipLine { stroke: #087F7A !important; stroke-width: 1.8px !important; }
  .er.relationshipLabelBox { fill: #FFFFFF !important; opacity: 0.95 !important; }
  .cluster rect { rx: 10px !important; ry: 10px !important; fill: #FAFCFD !important; stroke: #94A3B8 !important; stroke-width: 1.4px !important; }
</style>
</head>
<body><div id="host"></div></body>
</html>`);
    await page.addScriptTag({ content: mermaidScript });
    await page.evaluate(() => {
      window.mermaid.initialize({
        startOnLoad: false,
        securityLevel: 'loose',
        theme: 'base',
        fontFamily: 'Arial, Helvetica, sans-serif',
        themeVariables: {
          background: '#FFFFFF',
          primaryColor: '#EBF3F8',
          primaryTextColor: '#13354B',
          primaryBorderColor: '#13354B',
          secondaryColor: '#E8F6F4',
          secondaryTextColor: '#13354B',
          secondaryBorderColor: '#087F7A',
          tertiaryColor: '#F8FAFC',
          lineColor: '#087F7A',
          textColor: '#13354B',
          edgeLabelBackground: '#FFFFFF',
          clusterBkg: '#FAFCFD',
          clusterBorder: '#94A3B8',
          fontSize: '15px',
        },
        flowchart: { useMaxWidth: false, htmlLabels: true, curve: 'basis', nodeSpacing: 36, rankSpacing: 52, padding: 16 },
        er: { useMaxWidth: false, fontSize: 13, minEntityWidth: 160, entityPadding: 14 },
      });
    });

    const summary = [];
    for (let i = 0; i < TARGETS.length; i++) {
      const { src, outs } = TARGETS[i];
      const definition = fs.readFileSync(path.join(diagDir, src), 'utf8');
      const svg = await page.evaluate(
        async ({ id, def }) => {
          const host = document.getElementById('host');
          host.innerHTML = '';
          const { svg: rendered } = await window.mermaid.render(id, def);
          host.innerHTML = rendered;
          return rendered;
        },
        { id: 'mmd_' + i, def: definition },
      );
      const host = page.locator('#host');
      const box = await host.boundingBox();
      if (!box || box.width < 100 || box.height < 60) {
        throw new Error('Render vacío para ' + src);
      }
      await page.setViewportSize({
        width: Math.max(1200, Math.ceil(box.width + 40)),
        height: Math.max(800, Math.ceil(box.height + 40)),
      });
      const pngBuffer = await host.screenshot({ type: 'png' });
      for (const outName of outs) {
        fs.writeFileSync(path.join(outDir, outName + '.svg'), svg, 'utf8');
        fs.writeFileSync(path.join(outDir, outName + '.png'), pngBuffer);
      }
      summary.push({
        src,
        outs,
        width: Math.round(box.width),
        height: Math.round(box.height),
        pngBytes: pngBuffer.length,
      });
    }
    console.log(JSON.stringify({ status: 'OK', rendered: summary }, null, 2));
  } finally {
    await browser.close();
  }
})().catch((err) => {
  console.error(err);
  process.exitCode = 1;
});
