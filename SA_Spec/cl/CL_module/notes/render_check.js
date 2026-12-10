// Visual-check helper for step 9: render every CL_module SVG to PNG so the
// diagrams can actually be looked at (qlmanage does not exist on WSL).
// Playwright lives in e2e/node_modules, so it is required by absolute path.
// Usage:  node Spec/SA/cl/CL_module/notes/render_check.js [outDir] [name ...]
const { chromium } = require('/mnt/d/workspace/WorkspaceNHA/nha-frontend/e2e/node_modules/playwright');
const fs = require('fs'), path = require('path');
const SRC = path.resolve(__dirname, '..');
const OUT = process.argv[2] || '/tmp/cl_diagram_png';
(async () => {
  fs.mkdirSync(OUT, { recursive: true });
  const only = process.argv.slice(3);
  const files = fs.readdirSync(SRC).filter(f => f.endsWith('.svg'))
                  .filter(f => only.length === 0 || only.includes(f.replace('.svg', '')));
  const browser = await chromium.launch();
  const page = await browser.newPage({ deviceScaleFactor: 1 });
  for (const f of files) {
    const svg = fs.readFileSync(path.join(SRC, f), 'utf8');
    const m = svg.match(/width="(\d+)" height="(\d+)"/);
    await page.setViewportSize({ width: Math.min(+m[1], 2000), height: Math.min(+m[2], 2000) });
    await page.setContent(`<body style="margin:0">${svg}</body>`);
    await page.screenshot({ path: path.join(OUT, f.replace('.svg', '.png')), fullPage: true });
    console.log('rendered', f, m[1] + 'x' + m[2]);
  }
  await browser.close();
})();
