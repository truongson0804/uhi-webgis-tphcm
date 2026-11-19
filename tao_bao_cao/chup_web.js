// Chụp ảnh giao diện WebGIS cho báo cáo (máy chủ phải đang chạy ở 127.0.0.1:8000)
const puppeteer = require('puppeteer-core');
const path = require('path');
const OUT = path.join(__dirname, 'img');
const wait = ms => new Promise(r => setTimeout(r, ms));
const B = 'http://127.0.0.1:8000';

async function page(b, w = 1440, h = 1000) {
  const p = await b.newPage();
  // tắt hiệu ứng Chart.js để ảnh chụp là trạng thái cuối
  await p.evaluateOnNewDocument(() => {
    let C;
    Object.defineProperty(window, 'Chart', { configurable: true,
      get() { return C; }, set(v) { C = v; if (v && v.defaults) v.defaults.animation = false; } });
    document.addEventListener('DOMContentLoaded', () => {
      const st = document.createElement('style'); st.textContent = 'html{scroll-behavior:auto!important} *{transition:none!important;animation:none!important}';
      document.head.appendChild(st);
    });
  });
  await p.setViewport({ width: w, height: h, deviceScaleFactor: 1.5 });
  p.errs = []; p.on('pageerror', e => p.errs.push(e.message));
  return p;
}
// chụp vùng của 1 hoặc nhiều phần tử (hộp bao), cuộn cho vùng nằm trong khung nhìn
async function shot(p, sels, name, pad = 12) {
  const r = await p.evaluate((sels, pad) => {
    const els = sels.map(s => document.querySelector(s));
    els[0].scrollIntoView({ block: 'start' }); window.scrollBy(0, -pad - 60);
    const rs = els.map(e => e.getBoundingClientRect());
    const x0 = Math.min(...rs.map(r => r.left)), y0 = Math.min(...rs.map(r => r.top));
    const x1 = Math.max(...rs.map(r => r.right)), y1 = Math.max(...rs.map(r => r.bottom));
    return { x: Math.max(0, x0 - pad) + window.scrollX, y: Math.max(0, y0 - pad) + window.scrollY, width: x1 - x0 + 2 * pad, height: y1 - y0 + 2 * pad };
  }, sels, pad);
  await wait(400);
  await p.screenshot({ path: path.join(OUT, name + '.png'), clip: r, captureBeyondViewport: false });
  console.log(name);
}

(async () => {
  const b = await puppeteer.launch({ executablePath: 'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe', headless: 'new' });
  // ---------- Trang tổng quan ----------
  let p = await page(b, 1440, 1100);
  await p.goto(B + '/', { waitUntil: 'networkidle0' }); await wait(2000);
  await p.screenshot({ path: path.join(OUT, 'w_tongquan.png') }); console.log('w_tongquan');
  await shot(p, ['#compare'], 'w_sosanh');
  await p.click('#lstLayer button[data-l=tvdi]'); await wait(1500);
  await p.evaluate(() => document.getElementById('map').scrollIntoView()); await wait(600);
  const box = await p.evaluate(() => { const r = document.getElementById('lstMap').getBoundingClientRect(); return [r.x, r.y, r.width, r.height]; });
  await p.mouse.move(box[0] + box[2] * 0.42, box[1] + box[3] * 0.40); await wait(700);
  await shot(p, ['#map', '#mapSummary'], 'w_tq_bando');
  await p.mouse.move(5, 5);
  await shot(p, ['#correlation'], 'w_tuongquan');
  await shot(p, ['#tvdi', '#tvdiYears'], 'w_tvdi');
  await shot(p, ['#markov', '#utfvi'], 'w_utfvi_markov');
  console.log(p.errs.join('\n') || 'tổng quan: không lỗi');
  await p.close();

  // ---------- Trang bản đồ ----------
  p = await page(b, 1440, 1000);
  await p.goto(B + '/ban-do/', { waitUntil: 'networkidle0' }); await wait(2500);
  await p.screenshot({ path: path.join(OUT, 'w_bando.png') }); console.log('w_bando');
  // tra cứu tại vị trí (Quận 1)
  await p.type('#mapSearchInput', '10.776, 106.700'); await p.keyboard.press('Enter'); await wait(2500);
  await shot(p, ['.map-box'], 'w_tracuu', 0);
  // so sánh 2026 với 2020, lớp UTFVI
  await p.goto(B + '/ban-do/', { waitUntil: 'networkidle0' }); await wait(1500);
  await p.select('#fCmp', '2020'); await wait(2500);
  await shot(p, ['.map-box', '.readout'], 'w_sosanh_bando', 0);
  // chọn quận/huyện Dĩ An + lớp TVDI
  await p.select('#fCmp', ''); await wait(800);
  await p.click('#layerBtns button[data-l=tvdi]'); await wait(1200);
  const dian = await p.evaluate(() => [...document.querySelectorAll('#fArea option')].find(o => o.textContent === 'Dĩ An').value);
  await p.select('#fArea', dian); await wait(2500);
  await shot(p, ['.controls', '.map-layout'], 'w_tvdi_dian', 0);
  await shot(p, ['.kpis'], 'w_kpi');
  await shot(p, ['.rank'], 'w_xephang');
  // các tab (toàn vùng, LST)
  await p.goto(B + '/ban-do/', { waitUntil: 'networkidle0' }); await wait(1500);
  await p.select('#fArea', 'province:Binh Duong'); await wait(1500);
  for (const [pane, name] of [['pHistory', 'w_tab_dienbien'], ['pForecast', 'w_tab_dubao'], ['pBacktest', 'w_tab_kiemdinh']]) {
    await p.click(`.tab[data-pane=${pane}]`); await wait(1500);
    await shot(p, [`#${pane}`], name);
    if (pane === 'pHistory') { await p.select('#fArea', 'all'); await wait(1500); }
  }
  console.log(p.errs.join('\n') || 'bản đồ: không lỗi');
  await p.close();

  // ---------- Điện thoại ----------
  p = await b.newPage();
  await p.setViewport({ width: 390, height: 844, deviceScaleFactor: 2, isMobile: true, hasTouch: true });
  await p.goto(B + '/ban-do/', { waitUntil: 'networkidle0' }); await wait(2000);
  await p.evaluate(() => window.scrollTo(0, 560)); await wait(500);
  await p.screenshot({ path: path.join(OUT, 'w_mobile_bando.png') });
  await p.goto(B + '/', { waitUntil: 'networkidle0' }); await wait(2000);
  await p.screenshot({ path: path.join(OUT, 'w_mobile_tongquan.png') }); console.log('mobile');
  await b.close();
})();
