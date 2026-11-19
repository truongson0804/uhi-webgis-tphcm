const puppeteer = require('puppeteer-core'), path = require('path');
const wait = ms => new Promise(r => setTimeout(r, ms));
(async () => {
  const b = await puppeteer.launch({ executablePath: 'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe', headless: 'new' });
  const p = await b.newPage(); await p.setViewport({ width: 1440, height: 1000, deviceScaleFactor: 1.5 });
  await p.goto('http://127.0.0.1:8000/ban-do/', { waitUntil: 'networkidle0' }); await wait(2000);
  await p.evaluate(() => { document.querySelector('.map-box').scrollIntoView({ block: 'center' }); map.setView([10.80, 106.66], 12); }); await wait(3000);
  const r = await p.evaluate(() => { const r = document.getElementById('map').getBoundingClientRect(); return [r.x, r.y, r.width, r.height]; });
  for (let i = 0; i < 6; i++) { await p.mouse.move(r[0] + r[2] * (0.40 + i * 0.01), r[1] + r[3] * (0.48 + i * 0.005)); await wait(120); }
  await wait(800);
  console.log(await p.evaluate(() => document.getElementById('hoverBox').innerText.split('\n')[0]));
  const c = await p.evaluate(() => { const r = document.querySelector('.map-box').getBoundingClientRect(); return { x: r.x + scrollX, y: r.y + scrollY, width: r.width, height: r.height }; });
  await p.screenshot({ path: path.join(__dirname, 'img', 'w_hover.png'), clip: c }); await b.close();
})();
