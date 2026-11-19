// Chụp thêm ảnh trang bản đồ tương tác cho Chương 3
const puppeteer = require('puppeteer-core');
const path = require('path');
const OUT = path.join(__dirname, 'img');
const wait = ms => new Promise(r => setTimeout(r, ms));
const B = 'http://127.0.0.1:8000/ban-do/';

async function page(b, w = 1440, h = 1000) {
  const p = await b.newPage();
  await p.evaluateOnNewDocument(() => {
    let C; Object.defineProperty(window, 'Chart', { configurable: true, get() { return C; }, set(v) { C = v; if (v && v.defaults) v.defaults.animation = false; } });
    document.addEventListener('DOMContentLoaded', () => { const s = document.createElement('style'); s.textContent = 'html{scroll-behavior:auto!important} *{transition:none!important;animation:none!important}'; document.head.appendChild(s); });
  });
  await p.setViewport({ width: w, height: h, deviceScaleFactor: 1.5 });
  p.errs = []; p.on('pageerror', e => p.errs.push(e.message));
  return p;
}
async function clipOf(p, sels, pad = 0) {
  return p.evaluate((sels, pad) => {
    const els = sels.map(s => document.querySelector(s));
    els[0].scrollIntoView({ block: 'start' }); window.scrollBy(0, -pad - 70);
    const rs = els.map(e => e.getBoundingClientRect());
    const x0 = Math.min(...rs.map(r => r.left)), y0 = Math.min(...rs.map(r => r.top)), x1 = Math.max(...rs.map(r => r.right)), y1 = Math.max(...rs.map(r => r.bottom));
    return { x: Math.max(0, x0 - pad) + scrollX, y: Math.max(0, y0 - pad) + scrollY, width: x1 - x0 + 2 * pad, height: y1 - y0 + 2 * pad };
  }, sels, pad);
}
const shot = async (p, sels, name, pad = 0) => { const c = await clipOf(p, sels, pad); await wait(500); await p.screenshot({ path: path.join(OUT, name + '.png'), clip: c }); console.log(name); };
const mapPoint = (p, fx, fy) => p.evaluate((fx, fy) => { const r = document.getElementById('map').getBoundingClientRect(); return [r.x + r.width * fx, r.y + r.height * fy]; }, fx, fy);

(async () => {
  const b = await puppeteer.launch({ executablePath: 'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe', headless: 'new' });
  let p = await page(b);
  await p.goto(B, { waitUntil: 'networkidle0' }); await wait(2000);

  // 1. Sáu lớp chỉ số: chụp khung bản đồ + chú giải của từng lớp
  for (const l of ['lst', 'utfvi', 'ndvi', 'ndbi', 'ndwi', 'tvdi']) {
    await p.click(`#layerBtns button[data-l=${l}]`); await wait(1800);
    await shot(p, ['.map-box'], `l_${l}`);
    await shot(p, ['#legend'], `lg_${l}`, 6);
  }
  // 2. Rê chuột lên một ô khi đã phóng to nội thành (nhãn tiếng Việt, viền ô, làm nổi quận)
  await p.click('#layerBtns button[data-l=lst]'); await wait(1200);
  await p.evaluate(() => map.setView([10.80, 106.66], 12)); await wait(2500);
  await clipOf(p, ['.map-box']);
  let [x, y] = await mapPoint(p, 0.45, 0.5); await p.mouse.move(x - 4, y - 4); await wait(150); await p.mouse.move(x, y); await wait(700);
  await shot(p, ['.map-box'], 'w_hover');
  // 3. Bảng Tuỳ chỉnh + điểm đo mẫu (nền vệ tinh)
  await p.evaluate(() => map.setView([10.80, 106.70], 11)); await wait(1200);
  await p.click('details.opts summary'); await wait(300);
  await p.click('#fPoints'); await wait(1500);
  await p.evaluate(() => document.querySelector('#fBasemap button[data-b=sat]').click()); await wait(2500);
  await p.mouse.move(5, 5);
  await shot(p, ['.controls', '.map-box'], 'w_tuychinh');
  await p.click('#fPoints'); await wait(800);
  // 4. Nền tối và vệ tinh (lớp NDVI toàn vùng)
  await p.click('details.opts summary'); await wait(200); await p.mouse.click(5, 5); await wait(200);
  await p.click('#layerBtns button[data-l=ndvi]'); await wait(1200);
  await p.evaluate(() => map.setView([10.80, 106.70], 10)); await wait(800);
  for (const k of ['dark', 'sat']) {
    await p.evaluate(k => document.querySelector(`#fBasemap button[data-b=${k}]`).click(), k); await wait(2800);
    await shot(p, ['.map-box'], `w_nen_${k}`);
  }
  await p.evaluate(() => document.querySelector('#fBasemap button[data-b=light]').click()); await wait(800);
  // 5. Ô thống kê + điểm đo mẫu
  await p.click('#layerBtns button[data-l=lst]'); await wait(1500);
  await shot(p, ['.kpis', '.samples'], 'w_kpi_diemmau', 6);
  // 6. Tab Cách đọc & hạn chế
  await p.click('#layerBtns button[data-l=tvdi]'); await wait(1500);
  await p.click('.tab[data-pane=pAbout]'); await wait(800);
  await shot(p, ['#aboutLayer'], 'w_tab_cachdoc', 6);
  console.log(p.errs.join('\n') || 'không lỗi');
  await p.close();

  // 7. Toàn màn hình (mô phỏng bằng khung nhìn cỡ màn hình, bật fullscreen của khung bản đồ)
  p = await page(b, 1600, 900);
  await p.goto(B + '?layer=utfvi', { waitUntil: 'networkidle0' }); await wait(2000);
  await p.evaluate(() => document.querySelector('.map-box').requestFullscreen()); await wait(2500);
  await p.screenshot({ path: path.join(OUT, 'w_fullscreen.png') }); console.log('w_fullscreen');
  await b.close();
})();
