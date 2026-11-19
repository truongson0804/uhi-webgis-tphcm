const puppeteer = require('puppeteer-core');
const path = require('path');
(async () => {
  const b = await puppeteer.launch({ executablePath: 'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe', headless: 'new' });
  const p = await b.newPage(); const errs = [];
  p.on('pageerror', e => errs.push(e.message));
  await p.setViewport({ width: 1300, height: 900, deviceScaleFactor: 2 });
  await p.goto('file:///' + path.join(__dirname, 'so_do.html').replace(/\\/g, '/'));
  await new Promise(r => setTimeout(r, 500));
  const only = process.argv[2];
  for (const el of await p.$$('.d')) {
    const id = await el.evaluate(e => e.id);
    if (only && id !== only) continue;
    await el.screenshot({ path: path.join(__dirname, 'img', id + '.png') });
    console.log(id);
  }
  console.log(errs.join('\n') || 'no errors');
  await b.close();
})();
